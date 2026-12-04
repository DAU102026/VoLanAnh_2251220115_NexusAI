import json
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from core.models import (
    UserProfile, Project, ProjectMember, TestCase as CoreTestCase,
    TestStep, TestRun, TestResult, AIGenerationJob, AIEvaluationLog
)
from core.services import (
    validate_url_security,
    encrypt_project_credentials,
    decrypt_project_credentials,
    evaluate_generated_testcase,
    TestStepSchema,
    _VALID_ASSERTIONS,
    scrape_and_analyze,
    _run_case_on_browser,
)
from core.rbac import get_user_accessible_projects


def _make_user(username, email, sys_role='user'):
    u = User.objects.create_user(username=username, email=email, password='TestPassword!123')
    UserProfile.objects.create(user=u, role=sys_role)
    return u


class SSRFValidationTests(TestCase):
    def test_blocks_private_loopback_metadata_and_bad_schemes(self):
        bad_urls = [
            'http://127.0.0.1:8000/admin',
            'http://localhost/api',
            'http://10.0.0.5/internal',
            'http://192.168.1.10/',
            'http://169.254.169.254/latest/meta-data/',
            'ftp://saucedemo.com/file',
        ]
        for url in bad_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_url_security(url)

    def test_allows_whitelisted_and_public_hosts(self):
        self.assertTrue(validate_url_security('http://web-demo-app.internal/login'))
        with patch('core.services.socket.getaddrinfo', return_value=[(2, 1, 0, '', ('104.18.25.10', 0))]):
            self.assertTrue(validate_url_security('https://www.saucedemo.com'))


class FernetEncryptionTests(TestCase):
    def test_encrypt_and_decrypt_credentials(self):
        token = encrypt_project_credentials('standard_user', 'secret_sauce')
        self.assertTrue(token)
        self.assertNotIn('secret_sauce', token)  # Không phải plaintext

        creds = decrypt_project_credentials(token)
        self.assertEqual(creds['username'], 'standard_user')
        self.assertEqual(creds['password'], 'secret_sauce')

    def test_empty_credentials_no_fake_fallback(self):
        empty_creds = decrypt_project_credentials('')
        self.assertEqual(empty_creds, {'username': '', 'password': ''})

    def test_runner_fails_cleanly_when_placeholder_creds_missing(self):
        """Dự án chưa cấu hình tài khoản test nhưng bước dùng {{username}}/{{password}} phải báo lỗi rõ ràng."""
        from core.services import _run_case_on_browser

        class DummyPage:
            def route(self, *a, **k): pass
        class DummyCtx:
            def new_page(self): return DummyPage()
            def close(self): pass
        class DummyBrowser:
            def new_context(self, **k): return DummyCtx()

        tc = {
            'id': 999,
            'name': 'Missing Creds Case',
            'steps': [{'step_order': 1, 'action_type': 'fill', 'target_selector': '#u', 'input_value': '{{username}}'}],
        }
        res = _run_case_on_browser(DummyBrowser(), 'https://www.saucedemo.com', tc, {'username': '', 'password': ''})
        self.assertEqual(res['status'], 'FAILED')
        self.assertIn('chưa cấu hình tài khoản test', res['error'])

    def test_attach_ssrf_route_blocks_internal_redirect(self):
        """Kiểm tra _attach_ssrf_route chặn request điều hướng tới 127.0.0.1 / metadata IP."""
        from core.services import _attach_ssrf_route
        captured = {}

        class DummyPage:
            def route(self, pattern, fn):
                captured['handler'] = fn

        _attach_ssrf_route(DummyPage())

        class DummyReq:
            def __init__(self, url):
                self.url = url
            def is_navigation_request(self):
                return True

        class DummyRoute:
            def __init__(self, url):
                self.request = DummyReq(url)
                self.aborted = False
                self.continued = False
            def abort(self, reason=None):
                self.aborted = True
            def continue_(self):
                self.continued = True

        r_bad = DummyRoute('http://127.0.0.1:8000/admin')
        captured['handler'](r_bad)
        self.assertTrue(r_bad.aborted)
        self.assertFalse(r_bad.continued)

        r_meta = DummyRoute('http://169.254.169.254/latest/meta-data/')
        captured['handler'](r_meta)
        self.assertTrue(r_meta.aborted)


REAL_SCANNED_ELEMENTS = [
    {
        "index": 1,
        "tag": "div",
        "type": "",
        "id": "",
        "name": "",
        "data_test": "login-container",
        "selector": '[data-test="login-container"]',
        "text": "Accepted usernames are:\nstandard_user...",
        "placeholder": ""
    },
    {
        "index": 2,
        "tag": "form",
        "type": "",
        "id": "",
        "name": "",
        "data_test": "",
        "selector": "form",
        "text": "",
        "placeholder": ""
    },
    {
        "index": 3,
        "tag": "input",
        "type": "text",
        "id": "user-name",
        "name": "user-name",
        "data_test": "username",
        "selector": '[data-test="username"]',
        "text": "Username",
        "placeholder": "Username"
    },
    {
        "index": 4,
        "tag": "input",
        "type": "password",
        "id": "password",
        "name": "password",
        "data_test": "password",
        "selector": '[data-test="password"]',
        "text": "Password",
        "placeholder": "Password"
    },
    {
        "index": 5,
        "tag": "input",
        "type": "submit",
        "id": "login-button",
        "name": "login-button",
        "data_test": "login-button",
        "selector": '[data-test="login-button"]',
        "text": "Login",
        "placeholder": ""
    },
    {
        "index": 6,
        "tag": "div",
        "type": "",
        "id": "",
        "name": "",
        "data_test": "login-credentials-container",
        "selector": '[data-test="login-credentials-container"]',
        "text": "Accepted usernames are...",
        "placeholder": ""
    },
    {
        "index": 7,
        "tag": "div",
        "type": "",
        "id": "login_credentials",
        "name": "",
        "data_test": "login-credentials",
        "selector": '[data-test="login-credentials"]',
        "text": "Accepted usernames are...",
        "placeholder": ""
    },
    {
        "index": 8,
        "tag": "div",
        "type": "",
        "id": "",
        "name": "",
        "data_test": "login-password",
        "selector": '[data-test="login-password"]',
        "text": "Password for all users: secret_sauce",
        "placeholder": ""
    }
]


class QualityScoreAnd5LevelEvaluationTests(TestCase):
    def setUp(self):
        self.scanned = REAL_SCANNED_ELEMENTS

    def test_tc023_fails_dom_grounding_with_hallucinated_selector(self):
        """TC-023: thẩm định với danh sách quét thật, có selector ảo giác #biometric-fingerprint-btn -> trượt Cấp 2, điểm 63.3."""
        steps = [
            {'step_order': 1, 'action_type': 'navigate', 'target_selector': 'https://www.saucedemo.com', 'assertion_type': 'assert_url_equals', 'expected_value': 'https://www.saucedemo.com/'},
            {'step_order': 2, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'input_value': 'standard_user', 'assertion_type': 'assert_visible'},
            {'step_order': 3, 'action_type': 'click', 'target_selector': '#biometric-fingerprint-btn', 'assertion_type': 'assert_visible'},
            {'step_order': 4, 'action_type': 'click', 'target_selector': '[data-test="login-button"]', 'assertion_type': 'assert_url_contains', 'expected_value': 'inventory'},
        ]
        res = evaluate_generated_testcase({'id': 173, 'name': 'TC-023', 'severity': 'HIGH'}, steps, scanned_elements=self.scanned, url='https://www.saucedemo.com')
        self.assertFalse(res['dom_grounded'])
        self.assertEqual(res['quality_score'], 63.3)
        self.assertIn('#biometric-fingerprint-btn', res['validation_details']['cap2_desc'])

    def test_tc024_passes_dom_grounding_with_subsequent_page_steps(self):
        """TC-024: thẩm định với danh sách quét thật: 3 selector trang login khớp, các bước sau đăng nhập ở trang sau -> đạt Cấp 2, điểm 85.0."""
        steps = [
            {'step_order': 1, 'action_type': 'navigate', 'target_selector': 'https://www.saucedemo.com', 'assertion_type': 'assert_url_equals', 'expected_value': 'https://www.saucedemo.com/'},
            {'step_order': 2, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'input_value': 'standard_user', 'assertion_type': 'assert_visible'},
            {'step_order': 3, 'action_type': 'fill', 'target_selector': '[data-test="password"]', 'input_value': 'secret_sauce', 'assertion_type': 'assert_visible'},
            {'step_order': 4, 'action_type': 'click', 'target_selector': '[data-test="login-button"]', 'assertion_type': 'assert_url_contains', 'expected_value': 'inventory'},
            {'step_order': 5, 'action_type': 'click', 'target_selector': '.shopping_cart_link', 'assertion_type': 'assert_url_contains', 'expected_value': 'cart'},
            {'step_order': 6, 'action_type': 'fill', 'target_selector': '#coupon-input', 'input_value': 'DISCOUNT', 'assertion_type': 'assert_visible'},
            {'step_order': 7, 'action_type': 'click', 'target_selector': '#apply-coupon-btn', 'assertion_type': 'assert_text_contains', 'expected_value': 'Success'},
        ]
        res = evaluate_generated_testcase({'id': 174, 'name': 'TC-024', 'severity': 'CRITICAL'}, steps, scanned_elements=self.scanned, url='https://www.saucedemo.com')
        self.assertTrue(res['dom_grounded'])
        self.assertEqual(res['quality_score'], 85.0)  # 25 + 35 + 25 + 0
        self.assertIn('3 bước ở trang sau', res['validation_details']['cap2_desc'])

    def test_empty_scanned_elements_fails_level2(self):
        """Khi danh sách quét rỗng, quy tắc Cấp 2 phải đánh trượt, không được tự ý cho qua."""
        steps = [
            {'step_order': 1, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'assertion_type': 'assert_visible'},
        ]
        res = evaluate_generated_testcase({'name': 'Test Empty'}, steps, scanned_elements=[])
        self.assertFalse(res['dom_grounded'])
        self.assertIn('Danh sách quét DOM rỗng', res['validation_details']['cap2_desc'])


class RBACAndSecurityTests(TestCase):
    def setUp(self):
        self.admin = _make_user('sec_admin', 'sec_admin@example.com', sys_role='admin')
        self.owner = _make_user('sec_owner', 'sec_owner@example.com', sys_role='user')
        self.qa_lead = _make_user('sec_lead', 'sec_lead@example.com', sys_role='user')
        self.qa_eng = _make_user('sec_eng', 'sec_eng@example.com', sys_role='user')
        self.dev = _make_user('sec_dev', 'sec_dev@example.com', sys_role='user')
        self.viewer = _make_user('sec_view', 'sec_view@example.com', sys_role='user')
        self.outsider = _make_user('sec_outsider', 'sec_outsider@example.com', sys_role='user')

        self.project = Project.objects.create(
            name='RBAC Test Project',
            url='https://www.saucedemo.com',
            owner=self.owner,
        )
        ProjectMember.objects.create(project=self.project, user=self.owner, role='OWNER')
        ProjectMember.objects.create(project=self.project, user=self.qa_lead, role='QA_LEAD')
        ProjectMember.objects.create(project=self.project, user=self.qa_eng, role='QA_ENGINEER')
        ProjectMember.objects.create(project=self.project, user=self.dev, role='DEVELOPER')
        ProjectMember.objects.create(project=self.project, user=self.viewer, role='VIEWER')

        self.job = AIGenerationJob.objects.create(
            project=self.project, target_url=self.project.url,
            status='COMPLETED', generated_count=1, model_name='gemini-3.5-flash-lite'
        )
        self.tc_draft = CoreTestCase.objects.create(
            project=self.project, generation_job=self.job,
            name='Draft Case', status='DRAFT', severity='HIGH', is_ai_generated=True
        )
        self.eval_log = AIEvaluationLog.objects.create(test_case=self.tc_draft, review_status='PENDING')

        self.tc_active = CoreTestCase.objects.create(
            project=self.project, name='Active Case', status='ACTIVE', severity='CRITICAL', is_ai_generated=True
        )
        TestStep.objects.create(
            test_case=self.tc_active, step_order=1, action_type='navigate',
            target_selector='https://www.saucedemo.com', assertion_type='assert_url_equals',
            expected_value='https://www.saucedemo.com/'
        )

    def test_unauthenticated_views_redirect_and_apis_return_401(self):
        client = Client()
        for path in ['/', '/projects/', '/ai-review/', '/realtime-runner/', '/reports/', '/iam/', '/super-admin/', '/settings/']:
            resp = client.get(path)
            self.assertEqual(resp.status_code, 302, f"{path} should redirect when logged out")
            self.assertIn('/auth/', resp['Location'])

        for api in ['/api/run-tests/', '/api/approve-case/', '/api/ai-generate/']:
            resp = client.post(api, data=json.dumps({}), content_type='application/json')
            self.assertEqual(resp.status_code, 401, f"{api} should return 401 when logged out")

    def test_fr25_outsider_cannot_access_project_data(self):
        """FR-2.5: Người dùng không thuộc dự án bị từ chối truy cập 403."""
        c = Client()
        c.force_login(self.outsider)

        accessible = get_user_accessible_projects(self.outsider)
        self.assertNotIn(self.project, accessible)

        # Truy cập chi tiết dự án
        r_det = c.get(f'/projects/{self.project.id}/')
        self.assertEqual(r_det.status_code, 403)

        # Kiểm tra danh sách & các màn tổng hợp chỉ lọc dữ liệu theo dự án thành viên (FR-2.5)
        for view_url in ('/projects/', '/testcases/', '/ai-review/', '/reports/', '/history/', '/analytics/'):
            rv = c.get(view_url)
            self.assertEqual(rv.status_code, 200)
            self.assertNotContains(rv, 'RBAC Test Project')

        test_run = TestRun.objects.create(
            project=self.project, run_code='#RUN-FR25-CHECK',
            status='COMPLETED', total_tests=1, passed_tests=1
        )
        self.assertEqual(c.get(f'/realtime-runner/?run_id={test_run.id}').status_code, 403)
        self.assertEqual(c.get(f'/api/reports/export/?run_id={test_run.id}').status_code, 403)

        # Chạy test trên dự án
        r_run = c.post('/api/run-tests/', data=json.dumps({'project_id': self.project.id}), content_type='application/json')
        self.assertEqual(r_run.status_code, 403)

    def test_ssrf_guard_in_api_run_tests_and_projects(self):
        """Kiểm tra SSRF Guard chặn IP nội bộ, loopback, metadata khi chạy test và quét DOM."""
        c = Client()
        c.force_login(self.qa_eng)

        malicious_urls = [
            'http://127.0.0.1:8000',
            'http://localhost:8000',
            'http://169.254.169.254/latest/meta-data',
            'http://10.0.0.1/admin',
            'file:///etc/passwd',
        ]
        for bad_url in malicious_urls:
            # Thử qua /api/run-tests/
            r_run = c.post(
                '/api/run-tests/',
                data=json.dumps({'project_id': self.project.id, 'url': bad_url}),
                content_type='application/json'
            )
            self.assertEqual(r_run.status_code, 400)
            self.assertIn('SSRF Guard', r_run.json().get('error', ''))

            # Thử qua alias chuẩn /api/test-runs/create/
            r_run_alias = c.post(
                '/api/test-runs/create/',
                data=json.dumps({'project_id': self.project.id, 'url': bad_url}),
                content_type='application/json'
            )
            self.assertEqual(r_run_alias.status_code, 400)
            self.assertIn('SSRF Guard', r_run_alias.json().get('error', ''))

        # Thử quick scan vào metadata IP
        r_scan = c.post(
            '/api/quick-scan/',
            data=json.dumps({'url': 'http://169.254.169.254/latest'}),
            content_type='application/json'
        )
        self.assertEqual(r_scan.status_code, 400)

    def test_cancel_completed_run_returns_409_conflict(self):
        """Hủy phiên đã kết thúc trả 409; QUEUED hủy ngay sang CANCELLED; RUNNING chỉ đặt cancel_requested để worker hoàn tất."""
        import core.tasks as tasks_mod

        c = Client()
        c.force_login(self.qa_eng)

        for status in ('COMPLETED', 'FAILED', 'CANCELLED'):
            run = TestRun.objects.create(
                project=self.project, run_code=f'#RUN-TEST-{status}',
                status=status, total_tests=5, passed_tests=5
            )
            r_cancel = c.post(f'/api/test-runs/{run.id}/cancel/', content_type='application/json')
            self.assertEqual(r_cancel.status_code, 409)
            self.assertIn('Không thể hủy phiên chạy đã kết thúc', r_cancel.json().get('error', ''))

        # 1) Phiên còn QUEUED: API hủy ngay sang CANCELLED + ghi TestResult ERROR + cập nhật error_tests
        queued_run = TestRun.objects.create(
            project=self.project, run_code='#RUN-TEST-QUEUED',
            status='QUEUED', total_tests=1
        )
        r_q = c.post(f'/api/test-runs/{queued_run.id}/cancel/', content_type='application/json')
        self.assertEqual(r_q.status_code, 200)
        queued_run.refresh_from_db()
        self.assertEqual(queued_run.status, 'CANCELLED')
        self.assertTrue(queued_run.cancel_requested)
        self.assertEqual(queued_run.error_tests, 1)
        self.assertEqual(TestResult.objects.filter(test_run=queued_run, status='ERROR').count(), 1)

        # 2) Phiên đang RUNNING: API chỉ đặt cancel_requested=True (không tự tạo TestResult, không chuyển CANCELLED trước worker)
        running_run = TestRun.objects.create(
            project=self.project, run_code='#RUN-TEST-RUNNING',
            status='RUNNING', total_tests=2
        )
        r_ok = c.post(f'/api/test-runs/{running_run.id}/cancel/', content_type='application/json')
        self.assertEqual(r_ok.status_code, 200)
        running_run.refresh_from_db()
        self.assertEqual(running_run.status, 'RUNNING')
        self.assertTrue(running_run.cancel_requested)
        self.assertEqual(TestResult.objects.filter(test_run=running_run).count(), 0)
        self.assertEqual(running_run.error_tests, 0)

        # 3) Worker hoàn tất: ca đang chạy dở xong -> không bị đúp TestResult, ca còn lại ERROR, error_tests khớp DB
        tc2 = CoreTestCase.objects.create(project=self.project, name='TC Active 2', status='ACTIVE', is_ai_generated=False)
        active_run = TestRun.objects.create(
            project=self.project, run_code='#RUN-TEST-WORKER-CANCEL',
            status='QUEUED', total_tests=2
        )
        cases_payload = [
            {'id': self.tc_active.id, 'tc_code': 'TC-001', 'name': self.tc_active.name, 'steps': []},
            {'id': tc2.id, 'tc_code': 'TC-002', 'name': tc2.name, 'steps': []},
        ]

        def fake_execute(url, items, **kwargs):
            # Giả lập người dùng bấm Cancel qua API trong lúc TC-001 đang chạy dở
            resp = c.post(f'/api/test-runs/{active_run.id}/cancel/', content_type='application/json')
            self.assertEqual(resp.status_code, 200)
            active_run.refresh_from_db()
            self.assertEqual(active_run.status, 'RUNNING')
            self.assertEqual(TestResult.objects.filter(test_run=active_run).count(), 0)
            return [{'id': items[0]['id'], 'status': 'PASSED', 'duration': 0.2, 'step_logs': []}]

        with patch('core.tasks.execute_test_cases', side_effect=fake_execute):
            tasks_mod.execute_test_run_task(active_run.id, self.project.url, cases_payload, {}, self.project.id, parallel=False)

        active_run.refresh_from_db()
        self.assertEqual(active_run.status, 'CANCELLED')
        self.assertEqual(TestResult.objects.filter(test_run=active_run).count(), 2)
        self.assertEqual(TestResult.objects.filter(test_run=active_run, test_case=self.tc_active).count(), 1)
        self.assertEqual(TestResult.objects.filter(test_run=active_run, test_case=tc2, status='ERROR').count(), 1)
        self.assertEqual(active_run.passed_tests, 1)
        self.assertEqual(active_run.error_tests, 1)

    def test_destructive_views_require_post(self):
        """Các endpoint xóa mềm/khôi phục/xóa cứng từ chối GET và yêu cầu POST."""
        c = Client()
        c.force_login(self.owner)

        r_get_del = c.get(f'/projects/{self.project.id}/delete/')
        self.assertEqual(r_get_del.status_code, 405)

        r_get_tc_del = c.get(f'/testcases/{self.tc_active.id}/delete/')
        self.assertEqual(r_get_tc_del.status_code, 405)

    def test_delete_testcase_is_soft_delete_to_archived(self):
        """Xóa kịch bản kiểm thử chuyển sang ARCHIVED và không xóa cứng."""
        c = Client()
        c.force_login(self.qa_eng)

        r_del = c.post(f'/testcases/{self.tc_active.id}/delete/', content_type='application/json')
        self.assertEqual(r_del.status_code, 200)
        self.tc_active.refresh_from_db()
        self.assertEqual(self.tc_active.status, 'ARCHIVED')

    def test_csrf_enforced_on_api_post(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.qa_lead)
        resp_no_csrf = csrf_client.post(
            '/api/approve-case/',
            data=json.dumps({'testcase_id': self.tc_draft.id, 'action': 'approve'}),
            content_type='application/json',
        )
        self.assertEqual(resp_no_csrf.status_code, 403)

        page_resp = csrf_client.get('/ai-review/')
        token = page_resp.cookies['csrftoken'].value
        resp_with_csrf = csrf_client.post(
            '/api/approve-case/',
            data=json.dumps({'testcase_id': self.tc_draft.id, 'action': 'approve'}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(resp_with_csrf.status_code, 200)

    def test_system_admin_rbac_for_iam_super_admin_and_settings(self):
        c = Client()
        c.force_login(self.qa_lead)
        for path in ['/iam/', '/super-admin/', '/settings/']:
            self.assertEqual(c.get(path).status_code, 403)

        c.force_login(self.admin)
        for path in ['/iam/', '/super-admin/', '/settings/']:
            self.assertEqual(c.get(path).status_code, 200)

    def test_project_rbac_approve_execute_and_delete(self):
        c = Client()
        # QA_ENGINEER, DEVELOPER, VIEWER cannot approve/reject
        for user in [self.qa_eng, self.dev, self.viewer]:
            c.force_login(user)
            r = c.post('/api/approve-case/', data=json.dumps({'testcase_id': self.tc_draft.id, 'action': 'approve'}), content_type='application/json')
            self.assertEqual(r.status_code, 403)

        # QA_LEAD can reject DRAFT -> ARCHIVED without deleting AIEvaluationLog
        c.force_login(self.qa_lead)
        r_rej = c.post('/api/approve-case/', data=json.dumps({'testcase_id': self.tc_draft.id, 'action': 'reject'}), content_type='application/json')
        self.assertEqual(r_rej.status_code, 200)
        self.tc_draft.refresh_from_db()
        self.eval_log.refresh_from_db()
        self.job.refresh_from_db()
        self.assertEqual(self.tc_draft.status, 'ARCHIVED')
        self.assertEqual(self.eval_log.review_status, 'REJECTED')
        self.assertEqual(self.job.rejected_count, 1)

    def test_mock_gemini_ai_generate_and_job_status(self):
        """Kiểm thử /api/ai-generate/ luôn chạy bất đồng bộ qua ThreadPoolExecutor (202) và worker lưu kết quả."""
        import core.tasks as tasks_mod

        c = Client()
        c.force_login(self.qa_eng)

        mock_cases = [
            {
                'name': 'TC-Mock E2E Login',
                'severity': 'HIGH',
                'priority': 'P1',
                'description': 'Mock flow',
                'steps': [
                    {'step_order': 1, 'action_type': 'navigate', 'target_selector': 'https://www.saucedemo.com', 'assertion_type': 'assert_url_equals', 'expected_value': 'https://www.saucedemo.com/'},
                    {'step_order': 2, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'input_value': 'standard_user', 'assertion_type': 'assert_visible'},
                    {'step_order': 3, 'action_type': 'click', 'target_selector': '[data-test="login-button"]', 'assertion_type': 'assert_url_contains', 'expected_value': 'inventory'},
                ]
            }
        ]
        mock_dom = [
            {'selector': '[data-test="username"]', 'data_test': 'username'},
            {'selector': '[data-test="login-button"]', 'data_test': 'login-button'},
        ]
        mock_usage = {'prompt_tokens': 120, 'completion_tokens': 80, 'total_tokens': 200, 'model': 'gemini-3.5-flash-lite'}

        # Không gửi async cũng luôn đẩy vào ThreadPoolExecutor và trả HTTP 202
        with patch('core.views.submit_ai_generation_job') as mock_submit:
            with patch('core.views.validate_url_security', return_value=True):
                r_gen = c.post(
                    '/api/ai-generate/',
                    data=json.dumps({'project_id': self.project.id, 'url': 'https://www.saucedemo.com'}),
                    content_type='application/json'
                )

        self.assertEqual(r_gen.status_code, 202)
        job_id = r_gen.json()['job_id']
        self.assertEqual(r_gen.json()['status'], 'QUEUED')
        mock_submit.assert_called_once()

        with patch('core.tasks.scrape_and_analyze', return_value=(mock_cases, mock_dom, mock_usage)):
            res = tasks_mod.execute_ai_generation_task(job_id, 'https://www.saucedemo.com', self.project.id, False)
        self.assertEqual(res['status'], 'COMPLETED')

        # Kiểm tra endpoint GET /api/generation-jobs/<id>/status/
        r_status = c.get(f'/api/generation-jobs/{job_id}/status/')
        self.assertEqual(r_status.status_code, 200)
        self.assertEqual(r_status.json()['status'], 'COMPLETED')
        self.assertEqual(r_status.json()['generated_count'], 1)
        self.assertEqual(r_status.json()['model_name'], 'gemini-3.5-flash-lite')

    def test_auth_view_open_redirect_protection(self):
        """Kiểm tra auth_view ngăn chặn Open Redirect, chỉ chuyển hướng URL an toàn (dashboard)."""
        c = Client()
        u = _make_user('redir_user', 'redir@example.com', sys_role='user')

        malicious_urls = ['//evil.com', 'https://malicious.org/phishing', 'javascript:alert(1)', 'http://attacker.com/steal']
        for evil in malicious_urls:
            r = c.post('/auth/', data={'email': 'redir_user', 'password': 'TestPassword!123', 'next': evil})
            self.assertEqual(r.status_code, 302)
            self.assertNotIn('evil.com', r.url)
            self.assertNotIn('malicious.org', r.url)
            self.assertNotIn('attacker.com', r.url)
            self.assertIn(r.url, ('/', '/dashboard/'))

    def test_settings_security_and_whitenoise(self):
        """Kiểm tra cấu hình bảo mật settings: DEBUG không gõ cứng True, ALLOWED_HOSTS không có *, có WhiteNoise."""
        from django.conf import settings
        self.assertIsInstance(settings.DEBUG, bool)
        self.assertNotIn('*', settings.ALLOWED_HOSTS)
        self.assertIn('whitenoise.middleware.WhiteNoiseMiddleware', settings.MIDDLEWARE)
        storage_backend = str(settings.STORAGES.get('staticfiles', {}).get('BACKEND', '')).lower()
        self.assertIn('whitenoise', storage_backend)

    def test_five_level_evaluation_framework(self):
        """Kiểm định đầy đủ 5 cấp chất lượng theo SRS/HLD (Schema, DOM Grounding, Assertion, Dry-run, HITL)."""
        scanned_elements = [
            {'selector': '[data-test="username"]', 'data_test': 'username'},
            {'selector': '[data-test="login-button"]', 'data_test': 'login-button'},
        ]

        # Ca 1: Đầy đủ tiêu chuẩn Cấp 1, 2, 3 -> Đạt 85 điểm (chưa dry-run)
        valid_tc = {'id': 1, 'name': 'TC-Valid 5-Levels', 'severity': 'HIGH'}
        valid_steps = [
            {'step_order': 1, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'assertion_type': ''},
            {'step_order': 2, 'action_type': 'click', 'target_selector': '[data-test="login-button"]', 'assertion_type': 'assert_visible'},
        ]
        res1 = evaluate_generated_testcase(valid_tc, valid_steps, scanned_elements=scanned_elements, url='https://www.saucedemo.com')
        self.assertTrue(res1['schema_valid'])     # Cấp 1: 25đ
        self.assertTrue(res1['dom_grounded'])     # Cấp 2: 35đ
        self.assertTrue(res1['assertion_valid'])  # Cấp 3: 25đ
        self.assertEqual(res1['dry_run_status'], 'NOT_RUN')
        self.assertEqual(res1['quality_score'], 85)

        # Ca 2: Sai Cấp 1 (tên rỗng) -> schema_valid = False
        invalid_schema = {'id': 2, 'name': '', 'severity': 'HIGH'}
        res2 = evaluate_generated_testcase(invalid_schema, valid_steps, scanned_elements=scanned_elements, url='https://www.saucedemo.com')
        self.assertFalse(res2['schema_valid'])

        # Ca 3: Trượt Cấp 2 (selector ảo giác không có trong DOM) -> dom_grounded = False
        hallucinated_steps = [
            {'step_order': 1, 'action_type': 'click', 'target_selector': '#hallucinated-btn', 'assertion_type': 'assert_visible'},
        ]
        res3 = evaluate_generated_testcase(valid_tc, hallucinated_steps, scanned_elements=scanned_elements, url='https://www.saucedemo.com')
        self.assertFalse(res3['dom_grounded'])

        # Ca 4: Trượt Cấp 3 (không có bất kỳ bước assertion nào) -> assertion_valid = False
        no_assert_steps = [
            {'step_order': 1, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'assertion_type': ''},
            {'step_order': 2, 'action_type': 'click', 'target_selector': '[data-test="login-button"]', 'assertion_type': ''},
        ]
        res4 = evaluate_generated_testcase(valid_tc, no_assert_steps, scanned_elements=scanned_elements, url='https://www.saucedemo.com')
        self.assertFalse(res4['assertion_valid'])

        # Ca 5: Cấp 4 (Dry-run giả lập PASSED) -> Đạt trọn vẹn 100 điểm
        with patch('core.services.execute_test_cases', return_value=[{'status': 'PASSED', 'duration': 0.8}]):
            res5 = evaluate_generated_testcase(valid_tc, valid_steps, scanned_elements=scanned_elements, url='https://www.saucedemo.com', run_dry_run=True)
            self.assertEqual(res5['dry_run_status'], 'PASSED')
            self.assertEqual(res5['quality_score'], 100)

    @override_settings(GEMINI_API_KEY='mock-test-key-12345')
    def test_gemini_retry_on_invalid_json(self):
        """Kiểm tra Gemini tự động Retry tối đa 2 lần kèm feedback lỗi khi trả về JSON hỏng ở lần 1."""
        from core.services import scrape_and_analyze
        call_count = 0

        def mock_generate_content(prompt, request_options=None):
            nonlocal call_count
            call_count += 1
            class MockResponse:
                usage_metadata = None
                @property
                def text(self):
                    if call_count == 1:
                        # Lần 1: Trả về chuỗi hỏng (không phải JSON array)
                        return "Xin lỗi, đây là văn bản tự do không chứa JSON array."
                    # Lần 2: Tự sửa sau khi nhận feedback lỗi
                    return json.dumps([
                        {
                            'name': 'TC-Auto Recovered',
                            'severity': 'MEDIUM',
                            'priority': 'P2',
                            'description': 'Recovered after retry feedback',
                            'steps': [
                                {'step_order': 1, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'assertion_type': 'assert_visible'}
                            ]
                        }
                    ])
            return MockResponse()

        class MockPlaywrightPage:
            url = 'https://www.saucedemo.com'
            def goto(self, *a, **k): pass
            def wait_for_load_state(self, *a, **k): pass
            def wait_for_timeout(self, *a, **k): pass
            def route(self, *a, **k): pass
            def evaluate(self, *a, **k):
                return [{'selector': '[data-test="username"]', 'data_test': 'username'}]

        class MockPlaywrightContextObj:
            def new_page(self): return MockPlaywrightPage()

        class MockPlaywrightBrowser:
            def new_context(self, **k): return MockPlaywrightContextObj()
            def close(self): pass

        class MockPlaywrightChromium:
            def launch(self, **k): return MockPlaywrightBrowser()

        class MockPlaywrightSync:
            chromium = MockPlaywrightChromium()
            def __enter__(self): return self
            def __exit__(self, *a): pass

        with patch('core.services.sync_playwright', return_value=MockPlaywrightSync()):
            with patch('google.generativeai.GenerativeModel.generate_content', side_effect=mock_generate_content):
                with patch('core.services.validate_url_security', return_value=True):
                    with patch('core.services.time.sleep', return_value=None):
                        cases, elements, usage = scrape_and_analyze('https://www.saucedemo.com')
                        self.assertEqual(call_count, 2)
                        self.assertEqual(len(cases), 1)
                        self.assertEqual(cases[0]['name'], 'TC-Auto Recovered')

    def test_gemini_rate_limit_429_fails_gracefully(self):
        """Kiểm tra khi Gemini API trả về lỗi 429 Quota Exceeded trong worker, job được đánh dấu FAILED."""
        import core.tasks as tasks_mod

        c = Client()
        c.force_login(self.qa_eng)

        with patch('core.views.submit_ai_generation_job'):
            with patch('core.views.validate_url_security', return_value=True):
                r_gen = c.post(
                    '/api/ai-generate/',
                    data=json.dumps({'project_id': self.project.id, 'url': 'https://www.saucedemo.com'}),
                    content_type='application/json'
                )

        self.assertEqual(r_gen.status_code, 202)
        job_id = r_gen.json()['job_id']

        with patch('core.tasks.scrape_and_analyze', side_effect=ValueError("Không thể sinh kịch bản kiểm thử AI sau các lần thử: 429 ResourceExhausted: Quota exceeded")):
            tasks_mod.execute_ai_generation_task(job_id, 'https://www.saucedemo.com', self.project.id, False)

        failed_job = AIGenerationJob.objects.get(id=job_id)
        self.assertEqual(failed_job.status, 'FAILED')
        self.assertIn('429', failed_job.error_message)

    @override_settings(GEMINI_API_KEY='mock-test-key-12345')
    def test_gemini_ordered_fallback_models_and_records_used_model(self):
        """Kiểm tra thứ tự chuyển mô hình dự phòng khi gặp lỗi 429/404 và lưu đúng model_name thực tế."""
        from core.services import scrape_and_analyze
        tried_models = []

        class MockGenerativeModel:
            def __init__(self, model_name):
                self.model_name = model_name

            def generate_content(self, prompt, request_options=None):
                tried_models.append(self.model_name)
                if self.model_name == 'gemini-3.5-flash-lite':
                    raise RuntimeError("429 ResourceExhausted: Quota exceeded")
                if self.model_name == 'gemini-flash-lite-latest':
                    raise RuntimeError("404 Model not found")
                class MockResp:
                    usage_metadata = None
                    text = json.dumps([
                        {
                            'name': 'TC-Fallback Model Success',
                            'severity': 'HIGH',
                            'priority': 'P1',
                            'description': 'Generated via fallback',
                            'steps': [
                                {'step_order': 1, 'action_type': 'fill', 'target_selector': '[data-test="username"]', 'assertion_type': 'assert_visible'}
                            ]
                        }
                    ])
                return MockResp()

        class MockPlaywrightPage:
            url = 'https://www.saucedemo.com'
            def goto(self, *a, **k): pass
            def wait_for_load_state(self, *a, **k): pass
            def wait_for_timeout(self, *a, **k): pass
            def route(self, *a, **k): pass
            def evaluate(self, *a, **k):
                return [{'selector': '[data-test="username"]', 'data_test': 'username'}]

        class MockPlaywrightContextObj:
            def new_page(self): return MockPlaywrightPage()

        class MockPlaywrightBrowser:
            def new_context(self, **k): return MockPlaywrightContextObj()
            def close(self): pass

        class MockPlaywrightChromium:
            def launch(self, **k): return MockPlaywrightBrowser()

        class MockPlaywrightSync:
            chromium = MockPlaywrightChromium()
            def __enter__(self): return self
            def __exit__(self, *a): pass

        with patch('core.services.sync_playwright', return_value=MockPlaywrightSync()):
            with patch('google.generativeai.GenerativeModel', side_effect=MockGenerativeModel):
                with patch('core.services.validate_url_security', return_value=True):
                    with patch('core.services.time.sleep', return_value=None):
                        cases, _, usage = scrape_and_analyze('https://www.saucedemo.com')

        self.assertEqual(tried_models, ['gemini-3.5-flash-lite', 'gemini-flash-lite-latest', 'gemini-3.8-flash'])
        self.assertEqual(usage['model'], 'gemini-3.8-flash')
        self.assertEqual(cases[0]['name'], 'TC-Fallback Model Success')

    def test_async_ai_generate_and_cancel_db_state(self):
        """Kiểm tra ThreadPoolExecutor AI Job trả 202, hủy job lưu CSDL và trả 409 nếu đã kết thúc."""
        c = Client()
        c.force_login(self.qa_eng)

        with patch('core.views.submit_ai_generation_job') as mock_submit:
            with patch('core.views.validate_url_security', return_value=True):
                r_async = c.post(
                    '/api/ai-generate/',
                    data=json.dumps({'project_id': self.project.id, 'url': 'https://www.saucedemo.com', 'async': True}),
                    content_type='application/json'
                )
        self.assertEqual(r_async.status_code, 202)
        job_id = r_async.json()['job_id']
        self.assertEqual(r_async.json()['status'], 'QUEUED')
        mock_submit.assert_called_once()

        # Hủy job đang QUEUED -> 200 OK và ghi cancel_requested=True trong CSDL
        r_cancel = c.post(f'/api/generation-jobs/{job_id}/cancel/', content_type='application/json')
        self.assertEqual(r_cancel.status_code, 200)
        job = AIGenerationJob.objects.get(id=job_id)
        self.assertTrue(job.cancel_requested)
        self.assertEqual(job.status, 'CANCELLED')

        # Hủy lại job đã CANCELLED -> 409 Conflict
        r_cancel2 = c.post(f'/api/generation-jobs/{job_id}/cancel/', content_type='application/json')
        self.assertEqual(r_cancel2.status_code, 409)

    def test_reconcile_interrupted_jobs_on_restart(self):
        """Kiểm tra khởi động lại: RUNNING/GENERATING -> FAILED; QUEUED TestRun & AI Job -> tái xếp hàng."""
        import core.tasks as tasks_mod

        stale_run = TestRun.objects.create(
            project=self.project, run_code='#RUN-STALE-001',
            status='RUNNING', total_tests=3, running_tests=2
        )
        stale_ai = AIGenerationJob.objects.create(
            project=self.project, target_url='https://www.saucedemo.com',
            status='GENERATING', model_name='gemini-3.5-flash-lite'
        )
        queued_ai = AIGenerationJob.objects.create(
            project=self.project, target_url='https://www.saucedemo.com',
            status='QUEUED', cancel_requested=False, model_name='gemini-3.5-flash-lite'
        )
        tasks_mod._RECONCILED_ON_BOOT = False
        with patch('core.tasks.submit_ai_generation_job') as mock_sub_ai:
            tasks_mod.reconcile_interrupted_jobs()

        stale_run.refresh_from_db()
        stale_ai.refresh_from_db()
        self.assertEqual(stale_run.status, 'FAILED')
        self.assertEqual(stale_run.running_tests, 0)
        self.assertEqual(stale_ai.status, 'FAILED')
        mock_sub_ai.assert_called_once_with(queued_ai.id, 'https://www.saucedemo.com', self.project.id)

    def test_dry_run_dispatched_to_threadpool_and_status_endpoint(self):
        """Kiểm tra POST /api/testcases/<id>/dry-run/ đẩy vào ThreadPoolExecutor (202) và GET /dry-run/status/."""
        import core.tasks as tasks_mod

        c = Client()
        c.force_login(self.qa_eng)

        with patch('core.views.submit_dry_run_case') as mock_dry_sub:
            with patch('core.views.validate_url_security', return_value=True):
                r_post = c.post(f'/api/testcases/{self.tc_draft.id}/dry-run/', content_type='application/json')

        self.assertEqual(r_post.status_code, 202)
        self.assertEqual(r_post.json()['dry_run_state'], 'QUEUED')
        mock_dry_sub.assert_called_once_with(self.tc_draft.id)

        with patch('core.tasks.execute_test_cases', return_value=[{'status': 'PASSED', 'duration': 0.7}]):
            res = tasks_mod.execute_dry_run_case_task(self.tc_draft.id)
        self.assertEqual(res['dry_run_status'], 'PASSED')

        r_st = c.get(f'/api/testcases/{self.tc_draft.id}/dry-run/status/')
        self.assertEqual(r_st.status_code, 200)
        self.assertEqual(r_st.json()['dry_run_state'], 'COMPLETED')
        self.assertEqual(r_st.json()['dry_run_status'], 'PASSED')

    def test_test_run_timeout_marks_failed(self):
        """Kiểm tra TestRun vượt timeout tự động đánh dấu FAILED và đánh ERROR cho ca chưa chạy."""
        import core.tasks as tasks_mod

        run = TestRun.objects.create(
            project=self.project, run_code='#RUN-TIMEOUT-001',
            status='QUEUED', total_tests=1
        )
        cases_payload = [{'id': self.tc_active.id, 'tc_code': 'TC-001', 'name': self.tc_active.name, 'steps': []}]
        with patch.object(tasks_mod, 'TEST_RUN_TIMEOUT_SECONDS', -1):
            tasks_mod.execute_test_run_task(run.id, self.project.url, cases_payload, {}, self.project.id, parallel=False)

        run.refresh_from_db()
        self.assertEqual(run.status, 'FAILED')
        self.assertEqual(run.error_tests, 1)
        self.assertEqual(run.running_tests, 0)

    def test_health_check_and_tidb_only_config(self):
        """Kiểm tra /api/health/ phản ánh ThreadPoolExecutor + Fallback models và settings chỉ dùng TiDB / MySQL."""
        from pathlib import Path
        settings_src = (Path(__file__).resolve().parents[1] / 'nexus_ai' / 'settings.py').read_text(encoding='utf-8')
        self.assertNotIn('_check_db_server_available', settings_src)
        self.assertNotIn('sqlite', settings_src.lower())
        self.assertNotIn('postgresql', settings_src.lower())
        self.assertIn('django.db.backends.mysql', settings_src)

        c = Client()
        r = c.get('/api/health/')
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn('ThreadPoolExecutor', data['worker']['engine'])
        self.assertNotIn('Celery', data['worker']['engine'])
        self.assertNotIn('Redis', data['worker']['engine'])
        self.assertIn('gemini-flash-lite-latest', data['gemini']['fallback_models'])

    def test_tidb_cloud_ssl_options_auto_configured(self):
        """Kiểm tra cấu hình TLS VERIFY_IDENTITY + CA bundle tự động cho TiDB Cloud Starter."""
        from nexus_ai.settings import _build_mysql_options

        tidb_opts = _build_mysql_options('gateway01.ap-southeast-1.prod.aws.tidbcloud.com')
        self.assertEqual(tidb_opts.get('ssl_mode'), 'VERIFY_IDENTITY')
        self.assertTrue(tidb_opts.get('ssl', {}).get('ca'))

        local_opts = _build_mysql_options('127.0.0.1')
        self.assertNotIn('ssl_mode', local_opts)
        self.assertNotIn('ssl', local_opts)

    def test_single_test_run_executes_cases_sequentially_fr54(self):
        """FR-5.4: Trong 1 phiên TestRun, các TestCase chạy tuần tự (không mở pool Chromium lồng nhau)."""
        import core.tasks as tasks_mod

        tc2 = CoreTestCase.objects.create(project=self.project, name='TC Seq 2', status='ACTIVE', is_ai_generated=False)
        seq_run = TestRun.objects.create(
            project=self.project, run_code='#RUN-SEQ-001',
            status='QUEUED', total_tests=2
        )
        cases_payload = [
            {'id': self.tc_active.id, 'tc_code': 'TC-001', 'name': self.tc_active.name, 'steps': []},
            {'id': tc2.id, 'tc_code': 'TC-002', 'name': tc2.name, 'steps': []},
        ]
        order_seen = []

        def fake_exec(url, items, **kwargs):
            self.assertEqual(len(items), 1)
            order_seen.append(items[0]['id'])
            return [{'id': items[0]['id'], 'status': 'PASSED', 'duration': 0.1, 'step_logs': []}]

        with patch('core.tasks.ThreadPoolExecutor', side_effect=AssertionError("Không được mở ThreadPool lồng nhau trong 1 TestRun")):
            with patch('core.tasks.execute_test_cases', side_effect=fake_exec):
                res = tasks_mod.execute_test_run_task(seq_run.id, self.project.url, cases_payload, {}, self.project.id)

        self.assertEqual(res['status'], 'COMPLETED')
        self.assertEqual(order_seen, [self.tc_active.id, tc2.id])
        seq_run.refresh_from_db()
        self.assertEqual(seq_run.passed_tests, 2)

    def test_missing_secret_key_raises_when_debug_false_and_separate_fernet_key(self):
        """Kiểm tra báo lỗi khi thiếu/mặc định SECRET_KEY lúc DEBUG=False và hỗ trợ FERNET_KEY riêng."""
        from django.core.exceptions import ImproperlyConfigured
        from cryptography.fernet import Fernet
        from nexus_ai.settings import validate_production_secrets

        with self.assertRaises(ImproperlyConfigured):
            validate_production_secrets(False, '')
        with self.assertRaises(ImproperlyConfigured):
            validate_production_secrets(False, 'django-insecure-nexusai-development-key-2026')
        validate_production_secrets(False, 'strong-production-secret-key-xyz-2026')

        custom_fkey = Fernet.generate_key().decode('utf-8')
        with override_settings(FERNET_KEY=custom_fkey, SECRET_KEY='completely-different-secret'):
            tok = encrypt_project_credentials('qa_u', 'qa_p')
            self.assertEqual(decrypt_project_credentials(tok), {'username': 'qa_u', 'password': 'qa_p'})

    def test_protected_media_requires_auth_and_project_permission(self):
        """Kiểm tra /media/ chặn người chưa đăng nhập (302), chặn outsider (403) và cho phép thành viên dự án (200)."""
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            shots_dir = Path(tmpdir) / 'screenshots'
            shots_dir.mkdir(parents=True, exist_ok=True)
            rel_path = 'screenshots/defect_run1_tc1_step1_abc123def456.png'
            (Path(tmpdir) / rel_path).write_bytes(b'\x89PNG\r\n\x1a\n')

            run = TestRun.objects.create(project=self.project, run_code='#RUN-MEDIA-01', status='COMPLETED')
            TestResult.objects.create(
                test_run=run, test_case=self.tc_active, status='FAILED', screenshot_path=rel_path
            )

            with override_settings(MEDIA_ROOT=tmpdir):
                c_anon = Client()
                r_anon = c_anon.get(f'/media/{rel_path}')
                self.assertEqual(r_anon.status_code, 302)
                self.assertIn('/auth/', r_anon['Location'])

                c_out = Client()
                c_out.force_login(self.outsider)
                r_out = c_out.get(f'/media/{rel_path}')
                self.assertEqual(r_out.status_code, 403)

                c_mem = Client()
                c_mem.force_login(self.qa_eng)
                r_mem = c_mem.get(f'/media/{rel_path}')
                self.assertEqual(r_mem.status_code, 200)
                from django.db import connection
                with patch.object(connection, 'close_if_unusable_or_obsolete'):
                    r_mem.close()

    def test_qa_lead_cannot_assign_update_or_remove_owner_role(self):
        """FR-2.3: QA Lead bị chặn 403 khi gán/đổi/xóa vai trò OWNER; chỉ Project Owner mới được thao tác OWNER."""
        c_lead = Client()
        c_lead.force_login(self.qa_lead)

        # QA Lead không thể thêm người mới với vai trò OWNER
        r_add = c_lead.post(
            f'/projects/{self.project.id}/members/add/',
            data=json.dumps({'user_id': self.outsider.id, 'role': 'OWNER'}),
            content_type='application/json',
        )
        self.assertEqual(r_add.status_code, 403)
        self.assertFalse(ProjectMember.objects.filter(project=self.project, user=self.outsider).exists())

        # QA Lead không thể nâng qa_eng thành OWNER
        r_prom = c_lead.post(
            f'/projects/{self.project.id}/members/{self.qa_eng.id}/',
            data=json.dumps({'role': 'OWNER'}),
            content_type='application/json',
        )
        self.assertEqual(r_prom.status_code, 403)
        self.assertEqual(ProjectMember.objects.get(project=self.project, user=self.qa_eng).role, 'QA_ENGINEER')

        # QA Lead không thể hạ quyền chủ sở hữu
        r_owner_edit = c_lead.post(
            f'/projects/{self.project.id}/members/{self.owner.id}/',
            data=json.dumps({'role': 'QA_LEAD'}),
            content_type='application/json',
        )
        self.assertEqual(r_owner_edit.status_code, 403)

        # Owner thực thụ nâng qa_eng lên đồng sở hữu OWNER thành công
        c_owner = Client()
        c_owner.force_login(self.owner)
        r_ok = c_owner.post(
            f'/projects/{self.project.id}/members/{self.qa_eng.id}/',
            data=json.dumps({'role': 'OWNER'}),
            content_type='application/json',
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(ProjectMember.objects.get(project=self.project, user=self.qa_eng).role, 'OWNER')

        # QA Lead không thể gỡ thành viên đang giữ vai trò OWNER
        r_rm = c_lead.post(
            f'/projects/{self.project.id}/members/{self.qa_eng.id}/remove/',
            data='{}',
            content_type='application/json',
        )
        self.assertEqual(r_rm.status_code, 403)
        self.assertTrue(ProjectMember.objects.filter(project=self.project, user=self.qa_eng).exists())

    def test_project_detail_hides_system_user_list_and_emails_from_non_managers(self):
        """RBAC: project_detail_view không gửi User.objects.all() hay email toàn hệ thống cho thành viên thường."""
        c_eng = Client()
        c_eng.force_login(self.qa_eng)
        resp_eng = c_eng.get(f'/projects/{self.project.id}/')
        self.assertEqual(resp_eng.status_code, 200)
        self.assertNotIn('members', resp_eng.context)
        self.assertEqual(resp_eng.context['available_users'], [])
        self.assertFalse(resp_eng.context['can_manage_members'])
        self.assertNotIn(self.outsider.email.encode(), resp_eng.content)

        c_lead = Client()
        c_lead.force_login(self.qa_lead)
        resp_lead = c_lead.get(f'/projects/{self.project.id}/')
        self.assertEqual(resp_lead.status_code, 200)
        self.assertTrue(resp_lead.context['can_manage_members'])
        self.assertFalse(resp_lead.context['is_project_owner'])
        self.assertNotIn(self.outsider.email.encode(), resp_lead.content)


class AISchemaAndExecutionPolicyTests(TestCase):
    """Kiểm thử Pydantic 8+8 Literal, số lần retry AI, Cấp 2 tổng quát và timeout 45s NFR-4."""

    def test_pydantic_schema_and_valid_assertions_strict_8_plus_8(self):
        from pydantic import ValidationError

        self.assertEqual(len(_VALID_ASSERTIONS), 8)
        self.assertNotIn('assert_element_visible', _VALID_ASSERTIONS)

        # Hợp lệ với 8 action + 8 assertion và chuỗi rỗng
        step_ok = TestStepSchema(
            step_order=1,
            action_type='click',
            target_selector='#submit-btn',
            assertion_type='assert_visible',
        )
        self.assertEqual(step_ok.action_type, 'click')
        self.assertEqual(step_ok.assertion_type, 'assert_visible')

        step_none_assert = TestStepSchema(
            step_order=2,
            action_type='scroll',
            assertion_type=None,
        )
        self.assertEqual(step_none_assert.assertion_type, '')

        # Phải từ chối assertion ngoài 8 chuẩn SRS hoặc action không hợp lệ
        with self.assertRaises(ValidationError):
            TestStepSchema(step_order=3, action_type='click', assertion_type='assert_element_visible')
        with self.assertRaises(ValidationError):
            TestStepSchema(step_order=4, action_type='double_click', assertion_type='')

    @override_settings(
        GEMINI_API_KEY='fake-test-key',
        GEMINI_MODEL='gemini-3.5-flash-lite',
        GEMINI_FALLBACK_MODELS=['gemini-3.5-flash-lite'],
        SSRF_ALLOWED_HOSTS=['portal.acme.example'],
    )
    def test_scrape_and_analyze_retries_twice_on_invalid_output(self):
        """Mỗi model được thử 1 lần chính + tối đa 2 lần retry (tổng 3 lần gọi generate_content)."""
        from unittest.mock import MagicMock

        fake_dom = [{'selector': '#email', 'tag': 'input', 'type': 'text'}]
        fake_page = MagicMock()
        fake_page.url = 'http://portal.acme.example/login'
        fake_page.evaluate.return_value = fake_dom
        fake_browser = MagicMock()
        fake_browser.new_context.return_value.new_page.return_value = fake_page
        fake_pw_cm = MagicMock()
        fake_pw_cm.__enter__.return_value.chromium.launch.return_value = fake_browser

        valid_payload = json.dumps([{
            'name': 'TC-001: Đăng nhập chuẩn',
            'severity': 'CRITICAL',
            'priority': 'P1',
            'description': 'Luồng đăng nhập',
            'steps': [{
                'step_order': 1,
                'action_type': 'fill',
                'target_selector': '#email',
                'input_value': '{{username}}',
                'assertion_type': 'assert_visible',
                'expected_value': '',
            }],
        }])

        r_bad1 = MagicMock(text='not-json')
        r_bad2 = MagicMock(text='{"wrong": true}')
        r_ok = MagicMock(text=valid_payload)
        fake_model = MagicMock()
        fake_model.generate_content.side_effect = [r_bad1, r_bad2, r_ok]

        with patch('core.services.validate_url_security', return_value=True), \
             patch('core.services.sync_playwright', return_value=fake_pw_cm), \
             patch('core.services.genai.configure'), \
             patch('core.services.genai.GenerativeModel', return_value=fake_model), \
             patch('core.services.time.sleep'):
            cases, elements, usage = scrape_and_analyze('http://portal.acme.example/login')

        self.assertEqual(fake_model.generate_content.call_count, 3)
        self.assertEqual(len(cases), 1)
        self.assertEqual(len(elements), 1)
        self.assertEqual(usage['model'], 'gemini-3.5-flash-lite')

    def test_level2_detects_next_page_from_generic_url_change_not_saucedemo(self):
        """Cấp 2 nhận diện chuyển trang tổng quát qua assertion thay đổi URL sau bước click."""
        scanned = [
            {'selector': '#user-email', 'tag': 'input', 'id': 'user-email'},
            {'selector': '#continue-btn', 'tag': 'button', 'id': 'continue-btn'},
        ]
        # Domain bất kỳ, KHÔNG dùng tên SauceDemo nào
        steps_nav = [
            {'step_order': 1, 'action_type': 'fill', 'target_selector': '#user-email', 'input_value': '{{username}}'},
            {
                'step_order': 2,
                'action_type': 'click',
                'target_selector': '#continue-btn',
                'assertion_type': 'assert_url_contains',
                'expected_value': '/workspace',
            },
            # Selector của trang đích /workspace không có trong DOM trang đầu
            {'step_order': 3, 'action_type': 'click', 'target_selector': '.workspace-menu'},
        ]
        ev_pass = evaluate_generated_testcase(
            {'name': 'TC-GENERIC-01', 'severity': 'CRITICAL'},
            steps_nav,
            scanned_elements=scanned,
            url='https://portal.acme.example/signin',
        )
        self.assertTrue(ev_pass['dom_grounded'])
        self.assertGreaterEqual(ev_pass['validation_details']['next_page_steps'], 1)

        # Nếu assertion URL vẫn khớp URL cũ -> chưa chuyển trang -> selector trang sau phải trượt Cấp 2
        steps_same_page = [
            {'step_order': 1, 'action_type': 'fill', 'target_selector': '#user-email', 'input_value': '{{username}}'},
            {
                'step_order': 2,
                'action_type': 'click',
                'target_selector': '#continue-btn',
                'assertion_type': 'assert_url_contains',
                'expected_value': '/signin',
            },
            {'step_order': 3, 'action_type': 'click', 'target_selector': '.workspace-menu'},
        ]
        ev_fail = evaluate_generated_testcase(
            {'name': 'TC-GENERIC-02', 'severity': 'CRITICAL'},
            steps_same_page,
            scanned_elements=scanned,
            url='https://portal.acme.example/signin',
        )
        self.assertFalse(ev_fail['dom_grounded'])
        self.assertIn('.workspace-menu', ev_fail['validation_details']['failed_selectors'])

    @override_settings(TEST_CASE_TIMEOUT_SECONDS=1)
    def test_run_case_on_browser_enforces_case_timeout_nfr4(self):
        """NFR-4: Mỗi kịch bản kiểm thử tự dừng với trạng thái ERROR khi vượt TEST_CASE_TIMEOUT_SECONDS."""
        from unittest.mock import MagicMock

        fake_page = MagicMock()
        fake_context = MagicMock()
        fake_context.new_page.return_value = fake_page
        fake_browser = MagicMock()
        fake_browser.new_context.return_value = fake_context

        tc_payload = {
            'id': 99,
            'name': 'TC-TIMEOUT-01',
            'steps': [
                {'step_order': 1, 'action_type': 'click', 'target_selector': '#btn', 'description': 'Nhấn nút'},
            ],
        }
        ticks = iter([1000.0, 1005.0, 1005.1, 1005.2, 1005.3])
        with patch('core.services.time.time', side_effect=lambda: next(ticks, 1006.0)):
            res = _run_case_on_browser(
                fake_browser,
                'https://portal.acme.example/',
                tc_payload,
                creds={},
            )

        self.assertEqual(res['status'], 'ERROR')
        self.assertIn('NFR-4', res['error'])
        self.assertIn('1s', res['error'])
        fake_page.click.assert_not_called()



class FixedTestCaseCodeAndDemoAccountTests(TestCase):
    """Mã TC-xxx cố định theo từng dự án và lệnh đổi mật khẩu tài khoản demo sau buổi chấm."""

    def setUp(self):
        self.owner = _make_user('code_owner', 'code_owner@example.com')
        self.p1 = Project.objects.create(name='Dự án A', url='https://a.example.com', owner=self.owner)
        self.p2 = Project.objects.create(name='Dự án B', url='https://b.example.com', owner=self.owner)

    def _tc(self, project, name):
        return CoreTestCase.objects.create(project=project, name=name, status='ACTIVE')

    def test_codes_are_numbered_per_project_and_stable_across_projects(self):
        a1 = self._tc(self.p1, 'A1')
        b1 = self._tc(self.p2, 'B1')
        a2 = self._tc(self.p1, 'A2')
        b2 = self._tc(self.p2, 'B2')

        self.assertEqual((a1.code, a2.code), ('TC-001', 'TC-002'))
        self.assertEqual((b1.code, b2.code), ('TC-001', 'TC-002'))

        # Dự án B xóa kịch bản và thêm kịch bản mới -> mã của dự án A không đổi
        b1.delete()
        b3 = self._tc(self.p2, 'B3')
        a1.refresh_from_db()
        a2.refresh_from_db()
        b2.refresh_from_db()
        self.assertEqual((a1.code, a2.code), ('TC-001', 'TC-002'))
        self.assertEqual(b2.code, 'TC-002')
        # Số đã cấp không bị dùng lại, kể cả khi xóa kịch bản có số lớn nhất
        self.assertEqual(b3.code, 'TC-003')
        b3.delete()
        b4 = self._tc(self.p2, 'B4')
        self.assertEqual(b4.code, 'TC-004')

        # Lưu lại (sửa tên) không làm đổi mã
        a2.name = 'A2 đã sửa'
        a2.save()
        a2.refresh_from_db()
        self.assertEqual(a2.code, 'TC-002')
        self.assertEqual(a2.display_code, 'TC-002')

    def test_run_payload_and_reports_use_stored_project_code(self):
        from core.tasks import _build_cases_payload_for_project

        # Tạo xen kẽ để id toàn hệ thống khác với số thứ tự trong dự án
        self._tc(self.p1, 'A1')
        b1 = self._tc(self.p2, 'B1')
        self._tc(self.p1, 'A2')
        b2 = self._tc(self.p2, 'B2')

        payload = _build_cases_payload_for_project(self.p2)
        self.assertEqual([c['tc_code'] for c in payload], ['TC-001', 'TC-002'])
        self.assertEqual([c['id'] for c in payload], [b1.id, b2.id])

        run = TestRun.objects.create(project=self.p2, run_code='#RUN-CODE-01', status='COMPLETED', total_tests=2)
        TestResult.objects.create(test_run=run, test_case=b2, status='PASSED')
        ProjectMember.objects.create(project=self.p2, user=self.owner, role='OWNER')
        c = Client()
        c.force_login(self.owner)
        resp = c.get(f'/reports/?run_id={run.id}')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'TC-002')

    def test_migration_backfill_assigns_codes_per_project_in_id_order(self):
        import importlib
        from django.apps import apps as django_apps

        mig = importlib.import_module('core.migrations.0004_project_tc_seq_counter_testcase_code')
        a1 = self._tc(self.p1, 'A1')
        b1 = self._tc(self.p2, 'B1')
        a2 = self._tc(self.p1, 'A2')
        # Mô phỏng dữ liệu cũ chưa có mã (dùng số tạm khác nhau để không vi phạm ràng buộc unique)
        CoreTestCase.objects.filter(pk=a1.pk).update(project_seq=901, code='')
        CoreTestCase.objects.filter(pk=a2.pk).update(project_seq=902, code='')
        CoreTestCase.objects.filter(pk=b1.pk).update(project_seq=903, code='')
        Project.objects.filter(pk__in=[self.p1.pk, self.p2.pk]).update(tc_seq_counter=0)

        mig.backfill_project_tc_codes(django_apps, None)

        a1.refresh_from_db()
        a2.refresh_from_db()
        b1.refresh_from_db()
        self.assertEqual((a1.code, a2.code, b1.code), ('TC-001', 'TC-002', 'TC-001'))
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.tc_seq_counter, 2)

    def test_rotate_demo_passwords_changes_passwords_and_kills_sessions(self):
        from io import StringIO
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from django.contrib.sessions.models import Session

        demo = User.objects.create_user(username='viewer', email='viewer@example.com', password='password123')
        c = Client()
        c.force_login(demo)
        self.assertTrue(Session.objects.exists())

        out = StringIO()
        call_command('rotate_demo_passwords', '--users', 'viewer', stdout=out)
        demo.refresh_from_db()
        self.assertFalse(demo.check_password('password123'))
        self.assertIn('viewer', out.getvalue())
        self.assertFalse(Session.objects.exists())

        # Phiên cũ không còn truy cập được trang cần đăng nhập
        resp = c.get('/dashboard/')
        self.assertEqual(resp.status_code, 302)

        with self.assertRaises(CommandError):
            call_command('rotate_demo_passwords', '--users', 'viewer', '--password', 'short', stdout=StringIO())

    def test_baseline_seed_has_no_fabricated_ai_jobs_or_test_runs(self):
        """Hướng 1: demo_seed.json chỉ giữ dữ liệu nền (user, dự án, kịch bản viết tay); không dựng job AI hay TestRun."""
        from pathlib import Path

        seed_file = Path(__file__).resolve().parent / 'fixtures' / 'demo_seed.json'
        items = json.loads(seed_file.read_text(encoding='utf-8'))
        models = {x['model'] for x in items}
        self.assertNotIn('core.aigenerationjob', models)
        self.assertNotIn('core.aievaluationlog', models)
        self.assertNotIn('core.testrun', models)
        self.assertNotIn('core.testresult', models)

        tcs = [x for x in items if x['model'] == 'core.testcase']
        self.assertGreaterEqual(len(tcs), 1)
        projects = [x for x in items if x['model'] == 'core.project']
        min_proj_created = min(p['fields']['created_at'] for p in projects)
        for u in [x for x in items if x['model'] == 'auth.user']:
            self.assertIsNone(u['fields'].get('last_login'))
        for tc in tcs:
            self.assertFalse(tc['fields'].get('is_ai_generated'))
            self.assertIsNone(tc['fields'].get('generation_job'))
            self.assertGreaterEqual(tc['fields']['created_at'], min_proj_created)

    def test_apis_require_explicit_project_id_and_runner_empty_state_has_no_mock_data(self):
        """Không tự fallback sang 'SauceDemo' khi thiếu project_id; các màn rỗng không hiện mock và escape HTML đúng."""
        from pathlib import Path
        c = Client()
        c.force_login(self.owner)
        ProjectMember.objects.get_or_create(project=self.p1, user=self.owner, defaults={'role': 'OWNER'})

        r_ai = c.post('/api/ai-generate/', data=json.dumps({'url': 'https://a.example.com'}), content_type='application/json')
        self.assertEqual(r_ai.status_code, 400)

        r_run = c.post('/api/run-tests/', data=json.dumps({'url': 'https://a.example.com'}), content_type='application/json')
        self.assertEqual(r_run.status_code, 400)

        resp = c.get('/realtime-runner/?empty=1')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertNotIn('#RUN-20261104-001', html)
        self.assertNotIn('14:20:15', html)
        self.assertIn('escapeHtml', html)

        tpl_dir = Path(__file__).resolve().parents[2] / 'frontend' / 'templates'
        iam_tpl = (tpl_dir / 'iam.html').read_text(encoding='utf-8')
        self.assertNotIn('anh@example.com', iam_tpl)
        self.assertNotIn('20/10/2026 08:30', iam_tpl)
        runner_tpl = (tpl_dir / 'realtime_runner.html').read_text(encoding='utf-8')
        self.assertNotIn('<option value="1" data-active="0">', runner_tpl)
        self.assertIn('escapeHtml', (tpl_dir / 'projects.html').read_text(encoding='utf-8'))
        self.assertIn('escapeHtml', (tpl_dir / 'ai_review.html').read_text(encoding='utf-8'))
        self.assertNotIn('Phiên #001', (tpl_dir / 'dashboard.html').read_text(encoding='utf-8'))
        designer_tpl = (tpl_dir / 'teststep_designer.html').read_text(encoding='utf-8')
        self.assertNotIn('TC-001: Đăng nhập', designer_tpl)
        self.assertNotIn('|safe', designer_tpl)
        self.assertIn("JSON.parse('{{ testcases_json|escapejs }}'", designer_tpl)

        # ai_review khi 0 ca AI thật không được hiển thị 3 thẻ mock TC-019..021
        rev_empty = c.get('/ai-review/')
        self.assertEqual(rev_empty.status_code, 200)
        rev_empty_html = rev_empty.content.decode('utf-8')
        for fake_marker in ('TC-019', 'TC-020', 'TC-021', 'PASSED (0.42s)', '95/100'):
            self.assertNotIn(fake_marker, rev_empty_html)

        # ai_review hiển thị đúng model_name từ generation_job (kể cả khi dùng model dự phòng)
        fb_job = AIGenerationJob.objects.create(
            project=self.p1, target_url='https://a.example.com', status='COMPLETED', model_name='gemini-flash-lite-latest'
        )
        CoreTestCase.objects.create(
            project=self.p1, name='AI fallback test', is_ai_generated=True, generation_job=fb_job, status='DRAFT'
        )
        rev_real = c.get('/ai-review/')
        self.assertEqual(rev_real.status_code, 200)
        rev_real_html = rev_real.content.decode('utf-8')
        self.assertIn('Mô hình: gemini-flash-lite-latest', rev_real_html)
        self.assertNotIn('Dữ liệu (25)', rev_real_html)
        self.assertIn('Dữ liệu (1)', rev_real_html)

    def test_launch_chromium_auto_installs_when_executable_missing(self):
        """Render fallback: _launch_chromium tự chạy playwright install chromium nếu file thực thi chưa có."""
        from unittest.mock import MagicMock
        from core.services import _launch_chromium

        fake_pw = MagicMock()
        fake_pw.chromium.executable_path = '/missing/chrome-headless-shell'
        fake_browser = MagicMock()
        fake_pw.chromium.launch.return_value = fake_browser

        installed = {'done': False}

        def fake_exists(path):
            if str(path) == '/missing/chrome-headless-shell':
                return installed['done']
            return False

        def fake_run(*args, **kwargs):
            installed['done'] = True
            return MagicMock(returncode=0)

        with patch('core.services.os.path.exists', side_effect=fake_exists), \
             patch('core.services.subprocess.run', side_effect=fake_run) as mock_run:
            b = _launch_chromium(fake_pw)

        self.assertIs(b, fake_browser)
        mock_run.assert_called_once()
        cmd = mock_run.call_args[0][0]
        self.assertIn('playwright', cmd)
        self.assertIn('chromium', cmd)
        fake_pw.chromium.launch.assert_called_once()

    def test_call_orm_safe_runs_cleanly_inside_active_asyncio_loop(self):
        """Tránh SynchronousOnlyOperation khi _is_cancelled gọi Django ORM trong luồng có asyncio loop của Playwright."""
        import asyncio
        from core.tasks import _call_orm_safe

        async def _probe():
            return _call_orm_safe(lambda: TestRun.objects.filter(id=-1).exists())

        res = asyncio.run(_probe())
        self.assertFalse(res)

    def test_daily_run_code_starts_at_000_and_resets_by_vn_day(self):
        """Mã phiên TestRun có dạng #RUN-YYYYMMDD-STT theo giờ Việt Nam (UTC+7), STT bắt đầu từ 000 và reset mỗi ngày."""
        from datetime import datetime, timedelta, timezone as dt_timezone
        from django.utils import timezone
        from core.views import _next_daily_run_code

        utc_morning = datetime(2025, 5, 10, 8, 0, 0, tzinfo=dt_timezone.utc)  # 15:00 VN 10/05/2025
        self.assertEqual(_next_daily_run_code(utc_morning), '#RUN-20250510-000')

        TestRun.objects.create(project=self.p1, run_code='#RUN-20250510-000', status='COMPLETED')
        self.assertEqual(_next_daily_run_code(utc_morning), '#RUN-20250510-001')

        TestRun.objects.create(project=self.p1, run_code='#RUN-20250510-001', status='COMPLETED')
        self.assertEqual(_next_daily_run_code(utc_morning), '#RUN-20250510-002')

        # 17:30 UTC ngày 10/05 = 00:30 UTC+7 ngày 11/05 -> reset về 000
        vn_next_day = datetime(2025, 5, 10, 17, 30, 0, tzinfo=dt_timezone.utc)
        self.assertEqual(_next_daily_run_code(vn_next_day), '#RUN-20250511-000')

        self._tc(self.p1, 'Active case')
        c = Client()
        c.force_login(self.owner)
        expected_today = timezone.now().astimezone(dt_timezone(timedelta(hours=7))).strftime('%Y%m%d')
        with patch('core.views.validate_url_security', return_value=True), \
             patch('core.views.submit_test_run'):
            r1 = c.post('/api/run-tests/', data=json.dumps({'project_id': self.p1.id, 'async': True}), content_type='application/json')
            r2 = c.post('/api/run-tests/', data=json.dumps({'project_id': self.p1.id, 'async': True}), content_type='application/json')
        self.assertEqual(r1.status_code, 202)
        self.assertEqual(r2.status_code, 202)
        self.assertEqual(r1.json()['run_code'], f'#RUN-{expected_today}-000')
        self.assertEqual(r2.json()['run_code'], f'#RUN-{expected_today}-001')
        self.assertNotIn('##RUN-', r2.json().get('message', ''))

        # Kiểm tra TIME_ZONE='Asia/Ho_Chi_Minh' hiển thị đúng giờ VN (+7) trên Dashboard
        from django.conf import settings as dj_settings
        self.assertEqual(dj_settings.TIME_ZONE, 'Asia/Ho_Chi_Minh')
        ProjectMember.objects.get_or_create(project=self.p1, user=self.owner, defaults={'role': 'OWNER'})
        run_utc = TestRun.objects.get(id=r1.json()['run_id'])
        TestRun.objects.filter(id=run_utc.id).update(created_at=utc_morning)
        dash_resp = c.get('/')
        self.assertEqual(dash_resp.status_code, 200)
        self.assertIn('15:00 10/05', dash_resp.content.decode('utf-8'))
