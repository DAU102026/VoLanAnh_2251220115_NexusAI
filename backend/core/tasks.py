import time
import json
try:
    from celery import shared_task
except ImportError:
    def shared_task(*args, **kwargs):
        def decorator(func):
            func.delay = lambda *a, **k: func(*a, **k)
            return func
        return decorator

from django.utils import timezone
from .models import TestRun, TestResult, TestCase, AIGenerationJob, AIEvaluationLog
from .services import execute_test_cases, scrape_and_analyze, evaluate_generated_testcase, decrypt_project_credentials


@shared_task(bind=True)
def async_execute_test_run(self, run_id, url, cases_payload, creds, project_id):
    """
    Celery task thực thi TestRun bất đồng bộ (FR-5.1 - FR-5.3):
    - Kiểm tra cờ cancel_requested định kỳ từ CSDL (FR-5.7).
    - Cập nhật tiến độ progress_percent và logs_json vào TestRun real-time.
    """
    test_run = TestRun.objects.filter(id=run_id).first()
    if not test_run:
        return {'error': 'TestRun not found'}

    test_run.status = 'RUNNING'
    test_run.started_at = timezone.now()
    test_run.save(update_fields=['status', 'started_at'])

    start_ts = time.time()
    passed_cnt = 0
    failed_cnt = 0
    error_cnt = 0
    collected_results = []
    logs = list(test_run.logs_json or [])

    def append_log(text, level='info'):
        logs.append({'text': text, 'level': level, 'time': timezone.now().strftime('%H:%M:%S')})
        TestRun.objects.filter(id=run_id).update(logs_json=logs)

    append_log(f"> [Celery Worker] Đã nhận phiên {test_run.run_code} trên worker {self.request.id[:8]}", 'info')

    try:
        total_cases = len(cases_payload)
        for idx, item in enumerate(cases_payload, 1):
            # Kiểm tra tín hiệu hủy từ DB
            fresh_run = TestRun.objects.filter(id=run_id).values('cancel_requested').first()
            if fresh_run and fresh_run.get('cancel_requested'):
                append_log(f"> [Celery] Nhận tín hiệu hủy phiên {test_run.run_code} (FR-5.7).", 'failed')
                break

            tc_id = item.get('id')
            tc_code = item.get('tc_code', f"TC-{idx:03d}")
            append_log(f"> [Worker] Đang thực thi {tc_code}: {item.get('name')}...", 'info')

            TestRun.objects.filter(id=run_id).update(
                current_step_text=f"Đang chạy {tc_code} ({idx}/{total_cases})",
                progress_percent=int(round(((idx - 1) / total_cases) * 100))
            )

            res_list = execute_test_cases(url, [item], credentials=creds, run_id=run_id)
            res = res_list[0] if res_list else {'status': 'FAILED', 'duration': 0.0, 'error': 'Playwright error'}
            collected_results.append(res)

            status_val = res.get('status', 'FAILED')
            if status_val == 'PASSED':
                passed_cnt += 1
            elif status_val == 'FAILED':
                failed_cnt += 1
            else:
                error_cnt += 1

            err_msg = res.get('error', '')
            TestResult.objects.create(
                test_run_id=run_id,
                test_case_id=tc_id,
                status=status_val,
                duration=res.get('duration', 0.0),
                error_message=err_msg,
                failed_step_number=res.get('failed_step_number'),
                screenshot_path=res.get('screenshot_path', ''),
                step_results_log={'steps': res.get('step_logs', [])},
            )

            done_cnt = passed_cnt + failed_cnt + error_cnt
            pct = int(round((done_cnt / total_cases) * 100))
            TestRun.objects.filter(id=run_id).update(
                passed_tests=passed_cnt,
                failed_tests=failed_cnt,
                error_tests=error_cnt,
                progress_percent=pct,
                duration=round(time.time() - start_ts, 2),
            )
            lvl = 'passed' if status_val == 'PASSED' else 'failed'
            append_log(f"> [Worker] Hoàn tất {tc_code} -> [{status_val} {res.get('duration', 0.0)}s]", lvl)

        fresh_run = TestRun.objects.filter(id=run_id).values('cancel_requested').first()
        was_cancelled = fresh_run and fresh_run.get('cancel_requested')
        final_status = 'CANCELLED' if was_cancelled else 'COMPLETED'

        if was_cancelled:
            done_ids = {r.get('id') for r in collected_results if r}
            for item in cases_payload:
                if item['id'] not in done_ids:
                    TestResult.objects.create(
                        test_run_id=run_id,
                        test_case_id=item['id'],
                        status='ERROR',
                        duration=0.0,
                        error_message='Chưa thực thi do phiên chạy bị hủy (FR-5.7).',
                        step_results_log={'steps': []},
                    )
                    error_cnt += 1

        total_dur = round(time.time() - start_ts, 2)
        TestRun.objects.filter(id=run_id).update(
            status=final_status,
            passed_tests=passed_cnt,
            failed_tests=failed_cnt,
            error_tests=error_cnt,
            progress_percent=100,
            duration=total_dur,
            completed_at=timezone.now(),
            current_step_text="Đã hoàn tất" if not was_cancelled else "Đã hủy bỏ"
        )
        append_log(f"> [{final_status}] Hoàn tất phiên chạy ({passed_cnt}/{total_cases} đạt, {total_dur}s).", 'passed' if not was_cancelled else 'failed')
    except Exception as ex:
        TestRun.objects.filter(id=run_id).update(
            status='FAILED',
            duration=round(time.time() - start_ts, 2),
            completed_at=timezone.now(),
            current_step_text=f"Lỗi: {ex}"
        )
        append_log(f"> [FAILED] Sự cố hạ tầng worker Celery: {ex}", 'failed')

    return {'run_id': run_id, 'status': final_status}


@shared_task(bind=True)
def async_generate_ai_testcases(self, job_id, url, project_id, run_dry_run=False):
    """
    Celery task quét DOM và gọi Gemini AI sinh kịch bản test bất đồng bộ (FR-4.1 - FR-4.4):
    - Cập nhật trạng thái CRAWLING -> GENERATING -> COMPLETED.
    - Lưu AIGenerationJob, TestCase, TestStep và AIEvaluationLog vào CSDL.
    """
    job = AIGenerationJob.objects.filter(id=job_id).first()
    if not job:
        return {'error': 'Job not found'}

    job.status = 'CRAWLING'
    job.save(update_fields=['status'])

    start_ts = time.time()
    try:
        # 1. Cào DOM & Gọi Gemini
        job.status = 'GENERATING'
        job.save(update_fields=['status'])

        generated_cases, extracted_elements, token_usage = scrape_and_analyze(url)

        job.scanned_elements_json = extracted_elements
        job.save(update_fields=['scanned_elements_json'])

        from .models import Project, TestStep
        proj = Project.objects.filter(id=project_id).first()
        creds = decrypt_project_credentials(proj.test_credentials) if proj else {}

        saved_cases = []
        for item in generated_cases:
            steps_data = item.get('steps', [])
            tc = TestCase.objects.create(
                project=proj,
                generation_job=job,
                name=item.get('name', 'Tự động kiểm thử E2E'),
                description=item.get('description', ''),
                severity=item.get('severity', 'MEDIUM'),
                priority=item.get('priority', 'P2'),
                is_ai_generated=True,
                status='DRAFT'
            )

            norm_steps_for_eval = []
            for s_idx, s in enumerate(steps_data, 1):
                s_order = s.get('step_order', s_idx)
                a_type = s.get('action_type', 'click')
                t_sel = s.get('target_selector', '')
                in_val = s.get('input_value', '')
                ass_type = s.get('assertion_type', '')
                exp_val = s.get('expected_value', '')
                err_msg = s.get('expected_error_message', '')
                desc_s = s.get('description', '')
                TestStep.objects.create(
                    test_case=tc,
                    step_order=s_order,
                    action_type=a_type,
                    target_selector=t_sel,
                    input_value=in_val,
                    assertion_type=ass_type,
                    expected_value=exp_val,
                    expected_error_message=err_msg,
                    description=desc_s,
                )
                norm_steps_for_eval.append({
                    'step_order': s_order,
                    'action_type': a_type,
                    'target_selector': t_sel,
                    'input_value': in_val,
                    'assertion_type': ass_type,
                    'expected_value': exp_val,
                    'description': desc_s,
                })

            eval_res = evaluate_generated_testcase(
                {'id': tc.id, 'name': tc.name, 'severity': tc.severity},
                norm_steps_for_eval,
                scanned_elements=extracted_elements,
                url=url,
                run_dry_run=run_dry_run,
                credentials=creds,
            )

            AIEvaluationLog.objects.create(
                test_case=tc,
                schema_valid=eval_res['schema_valid'],
                dom_grounded=eval_res['dom_grounded'],
                assertion_valid=eval_res['assertion_valid'],
                dry_run_status=eval_res['dry_run_status'],
                quality_score=eval_res['quality_score'],
                validation_details=eval_res['validation_details'],
                review_status='PENDING'
            )
            saved_cases.append(tc.id)

        dur = round(time.time() - start_ts, 2)
        job.status = 'COMPLETED'
        job.duration = dur
        job.prompt_tokens = token_usage.get('prompt_tokens', 0)
        job.completion_tokens = token_usage.get('completion_tokens', 0)
        job.total_tokens = token_usage.get('total_tokens', 0)
        job.generated_count = len(saved_cases)
        job.save()
    except Exception as ex:
        job.status = 'FAILED'
        job.error_message = str(ex)
        job.duration = round(time.time() - start_ts, 2)
        job.save()

    return {'job_id': job_id, 'status': job.status}
