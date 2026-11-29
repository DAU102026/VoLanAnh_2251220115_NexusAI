import os
import time
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from django.conf import settings
from django.db import connections
from django.utils import timezone
from .models import TestRun, TestResult, TestCase, AIGenerationJob, AIEvaluationLog, Project, TestStep
from .services import (
    execute_test_cases,
    scrape_and_analyze,
    evaluate_generated_testcase,
    decrypt_project_credentials,
)

# Giới hạn số job chạy cùng lúc và Timeout từ settings/.env (ThreadPoolExecutor DB-Backed)
MAX_CONCURRENT_TEST_RUNS = int(getattr(settings, 'MAX_CONCURRENT_TEST_RUNS', os.getenv('MAX_CONCURRENT_TEST_RUNS', 4)))
MAX_CONCURRENT_AI_JOBS = int(getattr(settings, 'MAX_CONCURRENT_AI_JOBS', os.getenv('MAX_CONCURRENT_AI_JOBS', 2)))
TEST_RUN_TIMEOUT_SECONDS = int(getattr(settings, 'TEST_RUN_TIMEOUT_SECONDS', os.getenv('TEST_RUN_TIMEOUT_SECONDS', 300)))
AI_JOB_TIMEOUT_SECONDS = int(getattr(settings, 'AI_JOB_TIMEOUT_SECONDS', os.getenv('AI_JOB_TIMEOUT_SECONDS', 180)))

_TEST_RUN_EXECUTOR = ThreadPoolExecutor(
    max_workers=MAX_CONCURRENT_TEST_RUNS,
    thread_name_prefix='nexusai-testrun'
)
_AI_JOB_EXECUTOR = ThreadPoolExecutor(
    max_workers=MAX_CONCURRENT_AI_JOBS,
    thread_name_prefix='nexusai-aigen'
)
_DISPATCH_LOCK = threading.Lock()
_RECONCILED_ON_BOOT = False


def _safe_close_old_connections():
    """Đóng kết nối cũ ngoài atomic block để tránh ngắt transaction test trên MySQL/TiDB."""
    for conn in connections.all():
        if not conn.in_atomic_block:
            conn.close_if_unusable_or_obsolete()


def _call_orm_safe(fn):
    """
    Chạy truy vấn Django ORM an toàn kể cả khi luồng hiện tại đang có asyncio event loop
    của Playwright sync_playwright() (tránh SynchronousOnlyOperation).
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return fn()

    def _worker():
        try:
            return fn()
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=1) as _pool:
        return _pool.submit(_worker).result()


def _append_run_log(run_id, text, level='info'):
    """Ghi trực tiếp nhật ký vào CSDL (TestRun.logs_json) để không mất khi restart."""
    entry = {'text': text, 'level': level, 'time': timezone.localtime().strftime('%H:%M:%S')}
    with _DISPATCH_LOCK:
        run_obj = TestRun.objects.filter(id=run_id).only('id', 'logs_json').first()
        if not run_obj:
            return
        logs = list(run_obj.logs_json or [])
        logs.append(entry)
        TestRun.objects.filter(id=run_id).update(logs_json=logs)


def _build_cases_payload_for_project(project):
    active_cases = list(TestCase.objects.filter(project=project, status='ACTIVE').prefetch_related('steps').order_by('id'))
    cases_payload = []
    for tc in active_cases:
        tc_steps = list(tc.steps.all().order_by('step_order').values(
            'step_order', 'action_type', 'target_selector', 'input_value',
            'assertion_type', 'expected_value', 'expected_error_message', 'description'
        ))
        cases_payload.append({
            'id': tc.id,
            'tc_code': tc.display_code,
            'name': tc.name,
            'steps': tc_steps,
        })
    return cases_payload


def submit_test_run(run_id, url, cases_payload, creds, project_id):
    """Đẩy phiên chạy TestRun vào ThreadPoolExecutor (tối đa 4 phiên khác dự án; bên trong chạy tuần tự theo FR-5.4)."""
    return _TEST_RUN_EXECUTOR.submit(
        execute_test_run_task, run_id, url, cases_payload, creds, project_id, parallel=False
    )


def submit_ai_generation_job(job_id, url, project_id, run_dry_run=False):
    """Đẩy tác vụ quét DOM & sinh AI vào ThreadPoolExecutor giới hạn luồng (trạng thái lưu hoàn toàn trong CSDL)."""
    return _AI_JOB_EXECUTOR.submit(
        execute_ai_generation_task, job_id, url, project_id, run_dry_run
    )


def submit_dry_run_case(testcase_id):
    """Đẩy tác vụ chạy thử Cấp 4 Dry-run bằng Playwright vào ThreadPoolExecutor (không block HTTP request)."""
    return _TEST_RUN_EXECUTOR.submit(execute_dry_run_case_task, testcase_id)


def execute_dry_run_case_task(testcase_id):
    """Worker ThreadPoolExecutor thực thi Dry-run Cấp 4 cho 1 kịch bản và cập nhật AIEvaluationLog."""
    _safe_close_old_connections()
    tc = TestCase.objects.filter(id=testcase_id).select_related('project').prefetch_related('steps').first()
    if not tc:
        return {'error': 'TestCase not found'}

    ev, _ = AIEvaluationLog.objects.get_or_create(test_case=tc)
    details = dict(ev.validation_details) if isinstance(ev.validation_details, dict) else {}
    details['dry_run_state'] = 'RUNNING'
    ev.validation_details = details
    ev.save(update_fields=['validation_details'])

    try:
        url = tc.project.url if tc.project else ''
        if not url:
            raise ValueError('Dự án chưa cấu hình URL mục tiêu để chạy thử Dry-run.')
        creds = decrypt_project_credentials(tc.project.test_credentials) if tc.project else None
        steps_list = list(tc.steps.all().order_by('step_order').values(
            'step_order', 'action_type', 'target_selector', 'input_value',
            'assertion_type', 'expected_value', 'expected_error_message', 'description'
        ))
        res_list = execute_test_cases(url, [{
            'id': tc.id,
            'name': tc.name,
            'steps': steps_list,
        }], credentials=creds)
        r0 = res_list[0] if res_list else {'status': 'FAILED', 'duration': 0.0, 'error': 'Không có kết quả Playwright'}
        dry_status = 'PASSED' if r0.get('status') == 'PASSED' else 'FAILED'
        dry_dur = round(float(r0.get('duration', 0.0)), 2)
        dry_err = r0.get('error') or ''

        details['dry_run_state'] = 'COMPLETED'
        details['dry_run_duration'] = dry_dur
        details['dry_run_error'] = dry_err
        ev.dry_run_status = dry_status
        ev.validation_details = details
        ev.save(update_fields=['dry_run_status', 'validation_details'])
        return {'id': tc.id, 'dry_run_status': dry_status, 'duration': dry_dur, 'error': dry_err}
    except Exception as ex:
        details['dry_run_state'] = 'FAILED'
        details['dry_run_error'] = str(ex)
        ev.dry_run_status = 'FAILED'
        ev.validation_details = details
        ev.save(update_fields=['dry_run_status', 'validation_details'])
        return {'id': tc.id, 'dry_run_status': 'FAILED', 'error': str(ex)}
    finally:
        _safe_close_old_connections()


def execute_test_run_task(run_id, url, cases_payload, creds, project_id, parallel=False):
    """
    Hàm worker ThreadPoolExecutor thực thi TestRun bất đồng bộ (FR-5.1 - FR-5.8):
    - Trạng thái, số lượng đang chạy (running_tests), logs_json và tín hiệu hủy (cancel_requested)
      được đọc/ghi hoàn toàn trong CSDL.
    - Giới hạn thời gian (TEST_RUN_TIMEOUT_SECONDS) để tránh treo luồng vô hạn.
    - Tự động điều phối phiên QUEUED tiếp theo cùng dự án theo thứ tự FIFO (FR-5.8).
    """
    _safe_close_old_connections()
    test_run = TestRun.objects.filter(id=run_id).first()
    if not test_run:
        return {'error': 'TestRun not found'}

    if test_run.cancel_requested or test_run.status == 'CANCELLED':
        return {'run_id': run_id, 'status': 'CANCELLED'}

    start_ts = time.time()
    deadline_ts = start_ts + TEST_RUN_TIMEOUT_SECONDS
    TestRun.objects.filter(id=run_id).update(
        status='RUNNING',
        started_at=timezone.now(),
        running_tests=0,
        current_step_text=f"Khởi chạy trên ThreadPoolExecutor (timeout {TEST_RUN_TIMEOUT_SECONDS}s)...",
    )
    _append_run_log(
        run_id,
        f"> [Thread Worker] Bắt đầu {test_run.run_code} (tối đa {MAX_CONCURRENT_TEST_RUNS} phiên song song, timeout {TEST_RUN_TIMEOUT_SECONDS}s).",
        'info'
    )

    passed_cnt = 0
    failed_cnt = 0
    error_cnt = 0
    running_cnt = 0
    collected_results = []
    state_lock = threading.Lock()

    def _is_cancelled():
        return _call_orm_safe(lambda: TestRun.objects.filter(id=run_id, cancel_requested=True).exists())

    def _run_one(item, worker_idx=1):
        nonlocal passed_cnt, failed_cnt, error_cnt, running_cnt
        if _is_cancelled():
            return None
        if time.time() > deadline_ts:
            raise TimeoutError(f"Vượt quá giới hạn thời gian {TEST_RUN_TIMEOUT_SECONDS}s cho phiên chạy.")

        tc_id = item['id']
        tc_code = item['tc_code']

        with state_lock:
            running_cnt += 1
            TestRun.objects.filter(id=run_id).update(
                running_tests=running_cnt,
                current_step_text=f"Đang chạy {tc_code}: {item['name']}"[:255],
            )
        _append_run_log(run_id, f"> [Thread #{worker_idx}] Bắt đầu {tc_code}: {item['name']}...", 'info')

        try:
            res_list = execute_test_cases(
                url,
                [item],
                credentials=creds,
                run_id=run_id,
                is_cancelled=_is_cancelled,
                deadline_ts=deadline_ts,
            )
            res = res_list[0] if res_list else {'status': 'FAILED', 'duration': 0.0, 'error': 'Playwright error'}
        finally:
            with state_lock:
                running_cnt = max(0, running_cnt - 1)

        status_val = res.get('status', 'FAILED')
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

        with state_lock:
            if status_val == 'PASSED':
                passed_cnt += 1
            elif status_val == 'FAILED':
                failed_cnt += 1
            else:
                error_cnt += 1
            collected_results.append(res)
            done_cnt = passed_cnt + failed_cnt + error_cnt
            pct = int(round((done_cnt / len(cases_payload)) * 100)) if cases_payload else 0
            TestRun.objects.filter(id=run_id).update(
                passed_tests=passed_cnt,
                failed_tests=failed_cnt,
                error_tests=error_cnt,
                running_tests=running_cnt,
                progress_percent=pct,
                duration=round(time.time() - start_ts, 2),
            )

        lvl = 'passed' if status_val == 'PASSED' else 'failed'
        _append_run_log(run_id, f"> [Thread #{worker_idx}] Xong {tc_code} -> [{status_val} {res.get('duration', 0.0)}s]", lvl)
        return res

    final_status = 'COMPLETED'
    timed_out = False
    try:
        # FR-5.4: Chạy tuần tự từng kịch bản trong một phiên TestRun (1 Chromium / phiên, không mở pool lồng nhau)
        for item in cases_payload:
            if _is_cancelled():
                break
            if time.time() > deadline_ts:
                timed_out = True
                _append_run_log(run_id, f"> [TIMEOUT] Quá thời gian tối đa {TEST_RUN_TIMEOUT_SECONDS}s.", 'failed')
                break
            _run_one(item, 1)

        was_cancelled = _is_cancelled()
        if was_cancelled:
            final_status = 'CANCELLED'
        elif timed_out or time.time() > deadline_ts:
            final_status = 'FAILED'
            timed_out = True
        else:
            final_status = 'COMPLETED'

        if was_cancelled or timed_out:
            reason = 'Chưa thực thi do phiên chạy bị hủy (FR-5.7).' if was_cancelled else f'Chưa thực thi do quá thời gian timeout ({TEST_RUN_TIMEOUT_SECONDS}s).'
            existing_tc_ids = set(TestResult.objects.filter(test_run_id=run_id).values_list('test_case_id', flat=True))
            for item in cases_payload:
                if item['id'] not in existing_tc_ids:
                    TestResult.objects.create(
                        test_run_id=run_id,
                        test_case_id=item['id'],
                        status='ERROR',
                        duration=0.0,
                        error_message=reason,
                        step_results_log={'steps': []},
                    )
                    existing_tc_ids.add(item['id'])

        # Tính lại số liệu đếm trực tiếp từ TestResult trong CSDL để bảo đảm khớp 100%
        passed_cnt = TestResult.objects.filter(test_run_id=run_id, status='PASSED').count()
        failed_cnt = TestResult.objects.filter(test_run_id=run_id, status='FAILED').count()
        error_cnt = TestResult.objects.filter(test_run_id=run_id, status='ERROR').count()

        total_dur = round(time.time() - start_ts, 2)
        step_msg = "Đã hủy bỏ" if was_cancelled else ("Quá thời gian timeout" if timed_out else "Đã hoàn tất")
        TestRun.objects.filter(id=run_id).update(
            status=final_status,
            passed_tests=passed_cnt,
            failed_tests=failed_cnt,
            error_tests=error_cnt,
            running_tests=0,
            progress_percent=100,
            duration=total_dur,
            completed_at=timezone.now(),
            current_step_text=step_msg,
        )
        _append_run_log(
            run_id,
            f"> [{final_status}] Hoàn tất phiên chạy ({passed_cnt}/{len(cases_payload)} đạt, {total_dur}s).",
            'passed' if final_status == 'COMPLETED' else 'failed'
        )
    except Exception as ex:
        final_status = 'FAILED'
        TestRun.objects.filter(id=run_id).update(
            status='FAILED',
            running_tests=0,
            duration=round(time.time() - start_ts, 2),
            completed_at=timezone.now(),
            current_step_text=f"Lỗi: {ex}"[:255],
        )
        _append_run_log(run_id, f"> [FAILED] Sự cố luồng thực thi: {ex}", 'failed')
    finally:
        # FR-5.8: Tự động kích hoạt phiên QUEUED tiếp theo của cùng dự án (FIFO) nếu có
        try:
            next_queued = (
                TestRun.objects.filter(project_id=project_id, status='QUEUED', cancel_requested=False)
                .select_related('project')
                .order_by('id')
                .first()
            )
            if next_queued and next_queued.project and not TestRun.objects.filter(project_id=project_id, status='RUNNING').exists():
                next_cases = _build_cases_payload_for_project(next_queued.project)
                next_creds = decrypt_project_credentials(next_queued.project.test_credentials)
                submit_test_run(next_queued.id, next_queued.project.url, next_cases, next_creds, project_id)
        except Exception:
            pass
        _safe_close_old_connections()

    return {'run_id': run_id, 'status': final_status}


def execute_ai_generation_task(job_id, url, project_id, run_dry_run=False):
    """
    Hàm worker ThreadPoolExecutor quét DOM và gọi Gemini AI sinh kịch bản test bất đồng bộ (FR-4.1 - FR-4.4):
    - Trạng thái (QUEUED -> CRAWLING -> GENERATING -> COMPLETED/FAILED/CANCELLED) và tín hiệu hủy lưu trong CSDL.
    - Ghi nhận chính xác mô hình thực tế đã sinh kết quả (kể cả khi chuyển sang mô hình dự phòng).
    - Giới hạn thời gian tổng thể AI_JOB_TIMEOUT_SECONDS.
    """
    _safe_close_old_connections()
    job = AIGenerationJob.objects.filter(id=job_id).first()
    if not job:
        return {'error': 'Job not found'}

    def _is_job_cancelled():
        return _call_orm_safe(lambda: AIGenerationJob.objects.filter(id=job_id, cancel_requested=True).exists())

    if _is_job_cancelled() or job.status == 'CANCELLED':
        return {'job_id': job_id, 'status': 'CANCELLED'}

    start_ts = time.time()
    deadline_ts = start_ts + AI_JOB_TIMEOUT_SECONDS
    AIGenerationJob.objects.filter(id=job_id).update(status='CRAWLING')

    def _update_phase(phase):
        _call_orm_safe(lambda: AIGenerationJob.objects.filter(id=job_id, cancel_requested=False).update(status=phase))

    try:
        generated_cases, extracted_elements, token_usage = scrape_and_analyze(
            url, is_cancelled=_is_job_cancelled, deadline_ts=deadline_ts, on_phase=_update_phase
        )

        if _is_job_cancelled():
            raise InterruptedError("Tác vụ sinh AI đã bị hủy theo yêu cầu người dùng.")

        used_model = token_usage.get('model') or job.model_name
        AIGenerationJob.objects.filter(id=job_id).update(
            scanned_elements_json=extracted_elements,
            model_name=used_model,
        )

        proj = Project.objects.filter(id=project_id).first()
        creds = decrypt_project_credentials(proj.test_credentials) if proj else {}

        saved_cases = []
        for item in generated_cases:
            if _is_job_cancelled():
                raise InterruptedError("Tác vụ sinh AI đã bị hủy theo yêu cầu người dùng.")
            steps_data = item.get('steps', [])
            tc = TestCase.objects.create(
                project=proj,
                generation_job_id=job_id,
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
        AIGenerationJob.objects.filter(id=job_id).update(
            status='COMPLETED',
            model_name=used_model,
            duration=dur,
            prompt_tokens=token_usage.get('prompt_tokens', 0),
            completion_tokens=token_usage.get('completion_tokens', 0),
            total_tokens=token_usage.get('total_tokens', 0),
            generated_count=len(saved_cases),
        )
        return {'job_id': job_id, 'status': 'COMPLETED'}
    except InterruptedError as ie:
        AIGenerationJob.objects.filter(id=job_id).update(
            status='CANCELLED',
            error_message=str(ie),
            duration=round(time.time() - start_ts, 2),
        )
        return {'job_id': job_id, 'status': 'CANCELLED'}
    except Exception as ex:
        AIGenerationJob.objects.filter(id=job_id).update(
            status='FAILED',
            error_message=str(ex),
            duration=round(time.time() - start_ts, 2),
        )
        return {'job_id': job_id, 'status': 'FAILED'}
    finally:
        _safe_close_old_connections()


def reconcile_interrupted_jobs():
    """
    Khôi phục an toàn các phiên chạy bị gián đoạn khi máy chủ khởi động lại:
    - Các TestRun ở trạng thái RUNNING -> FAILED (tránh treo RUNNING vĩnh viễn).
    - Các AIGenerationJob ở trạng thái CRAWLING/GENERATING -> FAILED.
    - Các TestRun và AIGenerationJob đang QUEUED (chưa bị hủy) -> tự động xếp lại vào ThreadPoolExecutor.
    """
    global _RECONCILED_ON_BOOT
    if _RECONCILED_ON_BOOT:
        return
    _RECONCILED_ON_BOOT = True

    now_dt = timezone.now()
    stale_runs = list(TestRun.objects.filter(status='RUNNING'))
    for run in stale_runs:
        logs = list(run.logs_json or [])
        logs.append({
            'text': "> [HỆ THỐNG] Phiên chạy bị gián đoạn do máy chủ khởi động lại (trạng thái được bảo toàn từ CSDL).",
            'level': 'failed',
            'time': timezone.localtime(now_dt).strftime('%H:%M:%S'),
        })
        TestRun.objects.filter(id=run.id).update(
            status='FAILED',
            running_tests=0,
            completed_at=now_dt,
            current_step_text='Gián đoạn do máy chủ khởi động lại',
            logs_json=logs,
        )

    AIGenerationJob.objects.filter(status__in=('CRAWLING', 'GENERATING')).update(
        status='FAILED',
        error_message='Tác vụ sinh kịch bản AI bị gián đoạn do máy chủ khởi động lại.',
    )
    AIGenerationJob.objects.filter(status='QUEUED', cancel_requested=True).update(
        status='CANCELLED',
        error_message='Đã hủy trước khi thực thi.',
    )

    queued_runs = list(
        TestRun.objects.filter(status='QUEUED', cancel_requested=False)
        .select_related('project')
        .order_by('id')
    )
    dispatched_projects = set()
    for q_run in queued_runs:
        if q_run.project_id in dispatched_projects or not q_run.project:
            continue
        dispatched_projects.add(q_run.project_id)
        cases = _build_cases_payload_for_project(q_run.project)
        creds = decrypt_project_credentials(q_run.project.test_credentials)
        submit_test_run(q_run.id, q_run.project.url, cases, creds, q_run.project_id)

    queued_ai_jobs = list(
        AIGenerationJob.objects.filter(status='QUEUED', cancel_requested=False)
        .select_related('project')
        .order_by('id')
    )
    for q_job in queued_ai_jobs:
        if q_job.project_id:
            submit_ai_generation_job(q_job.id, q_job.target_url, q_job.project_id)
