import json
from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth.models import User
from core.models import (
    UserProfile, Project, ProjectMember, TestCase as CoreTestCase,
    TestStep, TestRun, TestResult, ExecutionHistory, AIGenerationJob, AIEvaluationLog
)
from core.services import validate_url_security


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
        with patch('core.services.socket.gethostbyname', return_value='104.18.25.10'):
            self.assertTrue(validate_url_security('https://www.saucedemo.com'))


class RBACAndSecurityTests(TestCase):
    def setUp(self):
        self.admin = _make_user('sec_admin', 'sec_admin@example.com', sys_role='admin')
        self.owner = _make_user('sec_owner', 'sec_owner@example.com', sys_role='user')
        self.qa_lead = _make_user('sec_lead', 'sec_lead@example.com', sys_role='user')
        self.qa_eng = _make_user('sec_eng', 'sec_eng@example.com', sys_role='user')
        self.dev = _make_user('sec_dev', 'sec_dev@example.com', sys_role='user')
        self.viewer = _make_user('sec_view', 'sec_view@example.com', sys_role='user')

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

        self.job = AIGenerationJob.objects.create(project=self.project, target_url=self.project.url, status='COMPLETED', generated_count=1)
        self.tc_draft = CoreTestCase.objects.create(
            project=self.project, generation_job=self.job,
            name='Draft Case', status='DRAFT', severity='HIGH'
        )
        self.eval_log = AIEvaluationLog.objects.create(test_case=self.tc_draft, review_status='PENDING')

        self.tc_active = CoreTestCase.objects.create(
            project=self.project, name='Active Case', status='ACTIVE', severity='CRITICAL'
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

    def test_login_supports_email_and_rejects_bad_password(self):
        c = Client()
        bad = c.post('/auth/', {'email': 'sec_admin@example.com', 'password': 'WrongPassword'})
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, 'không chính xác')

        ok = c.post('/auth/', {'email': 'sec_admin@example.com', 'password': 'TestPassword!123'})
        self.assertEqual(ok.status_code, 302)

    def test_system_admin_rbac_for_iam_super_admin_and_settings(self):
        c = Client()
        c.force_login(self.qa_lead)
        for path in ['/iam/', '/super-admin/', '/settings/']:
            self.assertEqual(c.get(path).status_code, 403)
        self.assertEqual(c.post('/iam/', {'action': 'toggle_role', 'user_id': self.viewer.id}).status_code, 403)

        c.force_login(self.admin)
        for path in ['/iam/', '/super-admin/', '/settings/']:
            self.assertEqual(c.get(path).status_code, 200)
        resp_toggle = c.post('/iam/', {'action': 'toggle_role', 'user_id': self.viewer.id})
        self.assertEqual(resp_toggle.status_code, 302)
        self.viewer.profile.refresh_from_db()
        self.assertEqual(self.viewer.profile.role, 'admin')

    def test_project_rbac_approve_execute_and_delete(self):
        c = Client()
        # QA_ENGINEER, DEVELOPER, VIEWER cannot approve/reject
        for user in [self.qa_eng, self.dev, self.viewer]:
            c.force_login(user)
            r = c.post('/api/approve-case/', data=json.dumps({'testcase_id': self.tc_draft.id, 'action': 'approve'}), content_type='application/json')
            self.assertEqual(r.status_code, 403)

        # DEVELOPER & VIEWER cannot execute tests or save steps
        for user in [self.dev, self.viewer]:
            c.force_login(user)
            r_run = c.post('/api/run-tests/', data=json.dumps({'project_id': self.project.id, 'async': False}), content_type='application/json')
            self.assertEqual(r_run.status_code, 403)
            r_save = c.post(f'/api/testcases/{self.tc_active.id}/save/', data=json.dumps({'name': 'x', 'steps': [{'action': 'scroll'}]}), content_type='application/json')
            self.assertEqual(r_save.status_code, 403)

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

        # Hard delete restricted to OWNER / System Admin (QA_LEAD denied)
        c.post(f'/projects/{self.project.id}/delete/', content_type='application/json')
        self.project.refresh_from_db()
        self.assertTrue(self.project.is_deleted)
        r_hard_lead = c.post(f'/projects/{self.project.id}/hard-delete/', content_type='application/json')
        self.assertEqual(r_hard_lead.status_code, 403)

        c.force_login(self.owner)
        r_hard_owner = c.post(f'/projects/{self.project.id}/hard-delete/', content_type='application/json')
        self.assertEqual(r_hard_owner.status_code, 200)
        self.assertFalse(Project.objects.filter(id=self.project.id).exists())

    def test_testrun_lifecycle_and_cancellation(self):
        c = Client()
        c.force_login(self.qa_eng)
        empty_proj = Project.objects.create(name='Empty Project', url='https://example.com', owner=self.owner)
        ProjectMember.objects.create(project=empty_proj, user=self.qa_eng, role='QA_ENGINEER')

        r_empty = c.post('/api/run-tests/', data=json.dumps({'project_id': empty_proj.id, 'async': False}), content_type='application/json')
        self.assertEqual(r_empty.status_code, 400)

        fake_res = [{
            'id': self.tc_active.id, 'name': self.tc_active.name, 'status': 'PASSED',
            'duration': 0.3, 'error': '', 'failed_step_number': None, 'screenshot_path': '',
            'step_logs': [{'step_order': 1, 'action': 'navigate', 'target': self.project.url, 'status': 'PASSED', 'duration': 0.3}],
        }]
        with patch('core.views.execute_test_cases', return_value=fake_res):
            r_run = c.post('/api/run-tests/', data=json.dumps({'project_id': self.project.id, 'async': False}), content_type='application/json')
        self.assertEqual(r_run.status_code, 200)
        run_id = r_run.json()['run_id']
        self.assertEqual(r_run.json()['status'], 'COMPLETED')
        self.assertTrue(TestResult.objects.filter(test_run_id=run_id).exists())

        r_can = c.post(f'/api/test-runs/{run_id}/cancel/', content_type='application/json')
        self.assertEqual(r_can.status_code, 200)
        self.assertEqual(r_can.json()['status'], 'CANCELLED')

    def test_dry_run_member_crud_export_health_and_iam_create(self):
        c = Client()
        extra_user = _make_user('sec_extra', 'sec_extra@example.com', sys_role='user')

        # 1. Dry-run Cấp 4 API (DEVELOPER 403, QA_ENGINEER 200)
        c.force_login(self.dev)
        r_dry_403 = c.post(f'/api/testcases/{self.tc_draft.id}/dry-run/', content_type='application/json')
        self.assertEqual(r_dry_403.status_code, 403)

        c.force_login(self.qa_eng)
        with patch('core.views.execute_test_cases', return_value=[{'id': self.tc_draft.id, 'status': 'PASSED', 'duration': 0.5, 'error': ''}]):
            r_dry_ok = c.post(f'/api/testcases/{self.tc_draft.id}/dry-run/', content_type='application/json')
        self.assertEqual(r_dry_ok.status_code, 200)
        self.eval_log.refresh_from_db()
        self.assertEqual(self.eval_log.dry_run_status, 'PASSED')

        # 2. ProjectMember CRUD (QA_ENGINEER 403, QA_LEAD 200)
        r_mem_403 = c.post(f'/projects/{self.project.id}/members/add/', data=json.dumps({'user_id': extra_user.id, 'role': 'VIEWER'}), content_type='application/json')
        self.assertEqual(r_mem_403.status_code, 403)

        c.force_login(self.qa_lead)
        r_add = c.post(f'/projects/{self.project.id}/members/add/', data=json.dumps({'user_id': extra_user.id, 'role': 'VIEWER'}), content_type='application/json')
        self.assertEqual(r_add.status_code, 200)
        r_upd = c.post(f'/projects/{self.project.id}/members/{extra_user.id}/', data=json.dumps({'role': 'QA_ENGINEER'}), content_type='application/json')
        self.assertEqual(r_upd.status_code, 200)
        self.assertEqual(ProjectMember.objects.get(project=self.project, user=extra_user).role, 'QA_ENGINEER')
        r_rem = c.post(f'/projects/{self.project.id}/members/{extra_user.id}/remove/', content_type='application/json')
        self.assertEqual(r_rem.status_code, 200)
        self.assertFalse(ProjectMember.objects.filter(project=self.project, user=extra_user).exists())

        # 3. Export CSV report
        r_exp = c.get('/api/reports/export/')
        self.assertEqual(r_exp.status_code, 200)
        self.assertIn('text/csv', r_exp['Content-Type'])

        # 4. Health check & IAM create_user (non-admin 403, admin 200/302)
        self.assertEqual(c.get('/api/health/').status_code, 403)
        c.force_login(self.admin)
        r_h = c.get('/api/health/')
        self.assertEqual(r_h.status_code, 200)
        self.assertTrue(r_h.json()['database']['ok'])
        r_cu = c.post('/iam/', {'action': 'create_user', 'username': 'new_qa99', 'email': 'new_qa99@example.com', 'full_name': 'Test QA', 'password': 'Password!99', 'role': 'user'})
        self.assertEqual(r_cu.status_code, 302)
        self.assertTrue(User.objects.filter(username='new_qa99').exists())

        # 5. Template rendering smoke checks for all updated pages
        for page_url in ['/ai-review/', f'/projects/{self.project.id}/', '/iam/', '/reports/', '/settings/']:
            self.assertEqual(c.get(page_url).status_code, 200, msg=f'Failed GET {page_url}')
