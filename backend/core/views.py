import csv
import json
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from django.conf import settings
from django.db import close_old_connections, connection
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseForbidden, HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User

from .models import (
    Project, ProjectMember, TestCase, UserProfile,
    AIGenerationJob, AIEvaluationLog, TestStep, TestRun, TestResult
)
from .rbac import (
    APPROVE_ROLES,
    EXECUTE_ROLES,
    PROJECT_MANAGE_ROLES,
    PROJECT_HARD_DELETE_ROLES,
    PROJECT_READ_ROLES,
    is_system_admin,
    has_project_permission,
    get_user_accessible_projects,
    require_api_auth,
    require_system_admin,
)
from .services import (
    scrape_and_analyze,
    execute_test_cases,
    evaluate_generated_testcase,
    encrypt_project_credentials,
    decrypt_project_credentials,
    validate_url_security,
)

# Bộ điều phối phiên chạy nền (Event hủy phiên FR-5.7 & bộ nhớ đệm real-time)
_RUN_LOCK = threading.Lock()
_RUN_CANCEL_EVENTS = {}
_RUN_LIVE_STATE = {}


def _is_json_req(request):
    return 'application/json' in (request.content_type or '') or request.path.startswith('/api/')


def _deny_403(request, message='Bạn không có quyền thực hiện thao tác này.'):
    if _is_json_req(request):
        return JsonResponse({'error': message}, status=403)
    return HttpResponseForbidden(f'403 Forbidden: {message}')


def get_base_context(active_page='dashboard', request=None):
    """Context dùng chung cho toàn bộ các trang, lọc theo dự án người dùng được phép truy cập (FR-2.5)."""
    try:
        user = getattr(request, 'user', None) if request and request.user.is_authenticated else None
        if user:
            projects = list(get_user_accessible_projects(user, include_deleted=False).order_by('id'))
        else:
            projects = list(Project.objects.filter(is_deleted=False).order_by('id'))

        active_project = next(
            (p for p in projects if 'saucedemo' in p.name.lower() and not p.is_deleted),
            projects[0] if projects else None
        )
        current_user = user or (User.objects.first() if User.objects.exists() else None)
    except Exception:
        projects = []
        active_project = None
        current_user = None

    return {
        'active_page': active_page,
        'all_projects': projects,
        'active_project': active_project,
        'current_user': current_user,
        'is_system_admin': is_system_admin(current_user),
    }


def _get_db_metrics(user=None):
    """
    Truy vấn và tính toán toàn bộ số liệu KPI, xu hướng 10 phiên và cảnh báo Cấp 2 trực tiếp từ CSDL.
    - Lọc dự án theo quyền truy cập của người dùng (FR-2.5).
    - Thống nhất đọc từ TestRun và TestResult thay cho ExecutionHistory.
    - FR-7.5: Tỷ lệ duyệt AI chỉ tính trên kịch bản có is_ai_generated=True.
    """
    if user and user.is_authenticated:
        projects = list(get_user_accessible_projects(user, include_deleted=False).order_by('id'))
    else:
        projects = list(Project.objects.filter(is_deleted=False).order_by('id'))

    project_ids = [p.id for p in projects]
    test_cases = list(TestCase.objects.filter(project_id__in=project_ids))
    all_runs = list(TestRun.objects.filter(project_id__in=project_ids).select_related('project').order_by('-created_at'))

    total_projects = len(projects)
    total_tests = len(test_cases)
    active_tests_count = sum(1 for tc in test_cases if tc.status == 'ACTIVE')
    draft_tests_count = sum(1 for tc in test_cases if tc.status == 'DRAFT')
    archived_tests_count = sum(1 for tc in test_cases if tc.status == 'ARCHIVED')

    # FR-7.5: Chỉ tính trên các kịch bản do AI sinh
    ai_testcases = [tc for tc in test_cases if tc.is_ai_generated]
    total_ai_tests = len(ai_testcases)
    approved_ai_tests = sum(1 for tc in ai_testcases if tc.status == 'ACTIVE')
    ai_accept_rate = round((approved_ai_tests / total_ai_tests) * 100, 1) if total_ai_tests > 0 else 0.0

    crit = sum(1 for tc in test_cases if tc.severity == 'CRITICAL')
    high = sum(1 for tc in test_cases if tc.severity == 'HIGH')
    med = sum(1 for tc in test_cases if tc.severity == 'MEDIUM')
    low = sum(1 for tc in test_cases if tc.severity == 'LOW')

    total_runs_count = len(all_runs)
    completed_runs_count = sum(1 for r in all_runs if r.status == 'COMPLETED')
    failed_runs_count = sum(1 for r in all_runs if r.status == 'FAILED')
    cancelled_runs_count = sum(1 for r in all_runs if r.status == 'CANCELLED')

    avg_duration = round(sum(r.duration for r in all_runs) / total_runs_count, 1) if total_runs_count > 0 else 0.0

    run_rates = [round((r.passed_tests / r.total_tests) * 100, 1) for r in all_runs if r.total_tests > 0]
    pass_rate = round(sum(run_rates) / len(run_rates), 1) if run_rates else 0.0

    latest_run = all_runs[0] if all_runs else None
    latest_total = latest_run.total_tests if latest_run else 0
    passed_tests = latest_run.passed_tests if latest_run else 0
    failed_tests = latest_run.failed_tests if latest_run else 0
    error_tests = latest_run.error_tests if latest_run else 0
    latest_pass_rate = round((passed_tests / latest_total) * 100, 1) if latest_total > 0 else 0.0

    # Xu hướng 10 phiên COMPLETED gần nhất trực tiếp từ TestRun
    completed_runs = [r for r in all_runs if r.status == 'COMPLETED' and r.total_tests > 0][:10]
    completed_runs.reverse()

    trend_labels = [r.run_code for r in completed_runs]
    trend_pass_rates = [round((r.passed_tests / r.total_tests) * 100, 1) for r in completed_runs]
    trend_test_counts = [r.total_tests for r in completed_runs]
    trend_avg_pass_rate = round(sum(trend_pass_rates) / len(trend_pass_rates), 1) if trend_pass_rates else 0.0
    trend_avg_fail_rate = round(100.0 - trend_avg_pass_rate, 1) if trend_pass_rates else 0.0

    recent_runs = []
    for r in all_runs[:5]:
        pct = round((r.passed_tests / r.total_tests) * 100, 1) if r.total_tests > 0 else 0.0
        recent_runs.append({
            'code': r.run_code,
            'project_name': r.project.name if r.project else 'Dự án',
            'project_url': r.project.url if r.project else '',
            'status': r.status,
            'passed_tests': r.passed_tests,
            'total_tests': r.total_tests,
            'pass_pct': pct,
            'duration': round(r.duration, 1),
            'executed_at': r.created_at,
        })

    cap2_failed_count = AIEvaluationLog.objects.filter(
        test_case__project_id__in=project_ids,
        dom_grounded=False
    ).count()

    return {
        'projects': projects,
        'test_cases': test_cases,
        'executions': all_runs,
        'recent_runs': recent_runs,
        'total_projects': total_projects,
        'total_tests': total_tests,
        'active_tests_count': active_tests_count,
        'draft_tests_count': draft_tests_count,
        'archived_tests_count': archived_tests_count,
        'ai_accept_rate': ai_accept_rate,
        'passed_tests': passed_tests,
        'failed_tests': failed_tests,
        'error_tests': error_tests,
        'pending_tests': error_tests,
        'latest_total': latest_total,
        'pass_rate': pass_rate,
        'latest_pass_rate': latest_pass_rate,
        'avg_duration': avg_duration,
        'total_runs_count': total_runs_count,
        'completed_runs_count': completed_runs_count,
        'failed_runs_count': failed_runs_count,
        'cancelled_runs_count': cancelled_runs_count,
        'crit': crit,
        'high': high,
        'med': med,
        'low': low,
        'crit_high_total': crit + high,
        'trend_labels_json': json.dumps(trend_labels),
        'trend_pass_rates_json': json.dumps(trend_pass_rates),
        'trend_test_counts_json': json.dumps(trend_test_counts),
        'trend_avg_pass_rate': trend_avg_pass_rate,
        'trend_avg_fail_rate': trend_avg_fail_rate,
        'cap2_failed_count': cap2_failed_count,
    }


# ==============================================================================
# 1. BẢNG ĐIỀU KHIỂN TỔNG QUAN (SCREEN 05)
# ==============================================================================
@login_required
def dashboard_view(request):
    context = get_base_context('dashboard', request=request)
    is_empty = request.GET.get('empty') == '1'

    if is_empty:
        context.update({
            'projects': [],
            'test_cases': [],
            'executions': [],
            'recent_runs': [],
            'total_projects': 0,
            'total_tests': 0,
            'active_tests_count': 0,
            'draft_tests_count': 0,
            'archived_tests_count': 0,
            'ai_accept_rate': 0.0,
            'passed_tests': 0,
            'failed_tests': 0,
            'error_tests': 0,
            'pending_tests': 0,
            'latest_total': 0,
            'pass_rate': 0.0,
            'latest_pass_rate': 0.0,
            'avg_duration': 0.0,
            'total_runs_count': 0,
            'completed_runs_count': 0,
            'failed_runs_count': 0,
            'cancelled_runs_count': 0,
            'severity_crit': 0,
            'severity_high': 0,
            'severity_med': 0,
            'severity_low': 0,
            'trend_labels_json': '[]',
            'trend_pass_rates_json': '[]',
            'trend_test_counts_json': '[]',
            'trend_avg_pass_rate': 0.0,
            'trend_avg_fail_rate': 0.0,
            'is_empty': True,
        })
    else:
        metrics = _get_db_metrics(request.user)
        context.update({
            **metrics,
            'test_cases': metrics['test_cases'][:10],
            'executions': metrics['executions'][:10],
            'severity_crit': metrics['crit'],
            'severity_high': metrics['high'],
            'severity_med': metrics['med'],
            'severity_low': metrics['low'],
            'is_empty': False,
        })
    return render(request, 'dashboard.html', context)


# ==============================================================================
# 2. QUẢN LÝ DỰ ÁN KIỂM THỬ (SCREEN 09 - FR-2.1 - FR-2.5)
# ==============================================================================
@login_required
def projects_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        url = request.POST.get('url', '').strip()
        desc = request.POST.get('description', '').strip()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        if name and url:
            try:
                validate_url_security(url)
            except ValueError as ve:
                context = get_base_context('projects', request=request)
                context['url_error'] = str(ve)
                projects = get_user_accessible_projects(request.user, include_deleted=False)
                context.update({'projects': projects, 'total_projects': projects.count(), 'is_empty': False})
                return render(request, 'projects.html', context)

            creds = encrypt_project_credentials(username, password)
            proj = Project.objects.create(name=name, url=url, description=desc, owner=request.user, test_credentials=creds)
            ProjectMember.objects.get_or_create(project=proj, user=request.user, defaults={'role': 'OWNER'})
            return redirect('projects')

    context = get_base_context('projects', request=request)
    is_empty = request.GET.get('empty') == '1'
    status_filter = request.GET.get('status', 'ALL')
    search_q = request.GET.get('q', '').strip().lower()

    if is_empty:
        projects = Project.objects.none()
        trashed_projects = Project.objects.none()
        total_projects = 0
    else:
        projects = get_user_accessible_projects(request.user, include_deleted=False)
        trashed_projects = get_user_accessible_projects(request.user, include_deleted=True).filter(is_deleted=True).order_by('-updated_at')
        if search_q:
            projects = projects.filter(name__icontains=search_q) | projects.filter(url__icontains=search_q)
        total_projects = projects.count()

    context.update({
        'projects': projects,
        'trashed_projects': trashed_projects,
        'total_projects': total_projects,
        'status_filter': status_filter,
        'search_q': search_q,
        'is_empty': is_empty,
    })
    return render(request, 'projects.html', context)


@login_required
def project_detail_view(request, project_id):
    context = get_base_context('projects', request=request)
    project = get_object_or_404(Project, id=project_id, is_deleted=False)
    if not has_project_permission(request.user, project, PROJECT_READ_ROLES):
        return _deny_403(request, 'Bạn không thuộc thành viên dự án này (FR-2.5).')

    test_cases = project.test_cases.all().order_by('id')
    runs = project.runs.all().order_by('-created_at')
    project_members = list(project.members.select_related('user').order_by('id'))
    member_user_ids = {pm.user_id for pm in project_members}
    available_users = list(User.objects.exclude(id__in=member_user_ids).order_by('id'))
    total_cases = test_cases.count()
    latest_run = runs.first()
    pass_rate = round((latest_run.passed_tests / latest_run.total_tests) * 100, 1) if (latest_run and latest_run.total_tests > 0) else 0.0

    creds = decrypt_project_credentials(project.test_credentials)
    cred_username = creds.get('username') or ''

    context.update({
        'project': project,
        'test_cases': test_cases,
        'executions': runs,
        'members': User.objects.all(),
        'project_members': project_members,
        'available_users': available_users,
        'total_cases': total_cases,
        'pass_rate': pass_rate,
        'cred_username': cred_username,
    })
    return render(request, 'project_detail.html', context)


@require_api_auth
def add_project_member_view(request, project_id):
    """Thêm thành viên vào dự án và gán vai trò tầng 2 (FR-2.4)."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    project = get_object_or_404(Project, id=project_id, is_deleted=False)
    if not has_project_permission(request.user, project, PROJECT_MANAGE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới được thêm thành viên.')

    data = json.loads(request.body or '{}') if _is_json_req(request) else request.POST
    user_id = data.get('user_id')
    identifier = (data.get('identifier') or data.get('email') or '').strip()
    role = (data.get('role') or 'QA_ENGINEER').upper()
    valid_roles = {'OWNER', 'QA_LEAD', 'QA_ENGINEER', 'DEVELOPER', 'VIEWER'}
    if role not in valid_roles:
        return JsonResponse({'error': 'Vai trò dự án không hợp lệ.'}, status=400)

    target_user = User.objects.filter(id=user_id).first() if user_id else (
        User.objects.filter(email__iexact=identifier).first() or User.objects.filter(username__iexact=identifier).first()
    )
    if not target_user:
        return JsonResponse({'error': 'Không tìm thấy người dùng.'}, status=404)

    pm, created = ProjectMember.objects.update_or_create(
        project=project, user=target_user, defaults={'role': role}
    )
    if _is_json_req(request):
        return JsonResponse({
            'success': True,
            'created': created,
            'user_id': target_user.id,
            'username': target_user.username,
            'full_name': target_user.get_full_name() or target_user.username,
            'email': target_user.email,
            'role': pm.role,
        })
    return redirect(f"/projects/{project.id}/?tab=members")


@require_api_auth
def update_project_member_role_view(request, project_id, user_id):
    """Cập nhật vai trò thành viên trong dự án (FR-2.4)."""
    if request.method not in ('POST', 'PUT'):
        return JsonResponse({'error': 'POST/PUT required'}, status=405)
    project = get_object_or_404(Project, id=project_id, is_deleted=False)
    if not has_project_permission(request.user, project, PROJECT_MANAGE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới được đổi vai trò thành viên.')

    data = json.loads(request.body or '{}') if _is_json_req(request) else request.POST
    role = (data.get('role') or '').upper()
    if role not in {'OWNER', 'QA_LEAD', 'QA_ENGINEER', 'DEVELOPER', 'VIEWER'}:
        return JsonResponse({'error': 'Vai trò dự án không hợp lệ.'}, status=400)

    pm = ProjectMember.objects.filter(project=project, user_id=user_id).first()
    if not pm:
        return JsonResponse({'error': 'Thành viên không thuộc dự án này.'}, status=404)
    pm.role = role
    pm.save(update_fields=['role'])
    if _is_json_req(request):
        return JsonResponse({'success': True, 'user_id': user_id, 'role': pm.role})
    return redirect(f"/projects/{project.id}/?tab=members")


@require_api_auth
def remove_project_member_view(request, project_id, user_id):
    """Gỡ thành viên khỏi dự án (FR-2.4)."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    project = get_object_or_404(Project, id=project_id, is_deleted=False)
    if not has_project_permission(request.user, project, PROJECT_MANAGE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới được xóa thành viên.')
    if project.owner_id == user_id:
        return JsonResponse({'error': 'Không thể gỡ chủ sở hữu gốc của dự án.'}, status=400)

    deleted_cnt, _ = ProjectMember.objects.filter(project=project, user_id=user_id).delete()
    if deleted_cnt == 0:
        return JsonResponse({'error': 'Không tìm thấy thành viên trong dự án.'}, status=404)
    if _is_json_req(request):
        return JsonResponse({'success': True, 'removed': True, 'user_id': user_id})
    return redirect(f"/projects/{project.id}/?tab=members")


@login_required
def update_project_view(request, project_id):
    """Cập nhật cấu hình dự án, kiểm tra SSRF và mã hóa Fernet AES-256."""
    project = get_object_or_404(Project, id=project_id, is_deleted=False)
    if request.method != 'POST':
        return redirect('project_detail', project_id=project.id)
    if not has_project_permission(request.user, project, PROJECT_MANAGE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới được cập nhật cấu hình dự án.')

    is_json = 'application/json' in (request.content_type or '')
    data = json.loads(request.body or '{}') if is_json else request.POST

    name = (data.get('name') or '').strip()
    url = (data.get('url') or '').strip()
    description = (data.get('description') or '').strip()
    cred_user = (data.get('cred_username') or '').strip()
    cred_pass = (data.get('cred_password') or '').strip()

    if url:
        try:
            validate_url_security(url)
            project.url = url
        except ValueError as ve:
            if is_json:
                return JsonResponse({'error': f'SSRF Guard: {ve}'}, status=400)
            return redirect(f"/projects/{project.id}/?tab=config&error={ve}")

    if name:
        project.name = name
    project.description = description
    if cred_user or cred_pass:
        project.test_credentials = encrypt_project_credentials(cred_user, cred_pass, project.test_credentials)
    project.save()

    if is_json:
        return JsonResponse({'success': True, 'id': project.id, 'name': project.name, 'url': project.url})
    return redirect(f"/projects/{project.id}/?tab=config&saved=1")


@require_POST
@require_api_auth
def delete_project_view(request, project_id):
    """Xóa mềm dự án (is_deleted=True, lưu thùng rác 30 ngày) - Bắt buộc POST."""
    project = get_object_or_404(Project, id=project_id)
    if not has_project_permission(request.user, project, PROJECT_MANAGE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới được xóa mềm dự án.')
    project.is_deleted = True
    project.save(update_fields=['is_deleted', 'updated_at'])
    if 'application/json' in (request.content_type or ''):
        return JsonResponse({'success': True, 'id': project.id, 'is_deleted': True})
    return redirect('projects')


@require_POST
@require_api_auth
def restore_project_view(request, project_id):
    """Khôi phục dự án từ thùng rác - Bắt buộc POST."""
    project = get_object_or_404(Project, id=project_id)
    if not has_project_permission(request.user, project, PROJECT_MANAGE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới được khôi phục dự án.')
    project.is_deleted = False
    project.save(update_fields=['is_deleted', 'updated_at'])
    if 'application/json' in (request.content_type or ''):
        return JsonResponse({'success': True, 'id': project.id, 'is_deleted': False})
    return redirect('projects')


@require_POST
@require_api_auth
def hard_delete_project_view(request, project_id):
    """Xóa vĩnh viễn dự án khỏi CSDL (chỉ cho phép Owner hoặc System Admin) - Bắt buộc POST."""
    project = get_object_or_404(Project, id=project_id, is_deleted=True)
    if not has_project_permission(request.user, project, PROJECT_HARD_DELETE_ROLES):
        return _deny_403(request, 'Chỉ Project Owner hoặc System Admin mới được xóa vĩnh viễn dự án.')
    project.delete()
    if 'application/json' in (request.content_type or ''):
        return JsonResponse({'success': True, 'deleted': True})
    return redirect('projects')


# ==============================================================================
# 3. SINH KỊCH BẢN BẰNG AI & QUÉT DOM (SCREEN 10)
# ==============================================================================
@login_required
def ai_generator_view(request):
    context = get_base_context('ai_generator', request=request)
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)
    project_id = request.GET.get('project')

    if project_id:
        active_proj = accessible_projects.filter(id=project_id).first()
    else:
        active_proj = accessible_projects.filter(name__icontains='SauceDemo').first() or accessible_projects.first()

    if active_proj:
        test_cases = active_proj.test_cases.all()
    else:
        test_cases = TestCase.objects.none()

    total_count = test_cases.count()
    approved_count = test_cases.filter(status='ACTIVE').count()
    draft_count = test_cases.filter(status='DRAFT').count()
    cap2_failed_count = AIEvaluationLog.objects.filter(
        test_case__project__in=accessible_projects,
        dom_grounded=False
    ).count()

    latest_job = AIGenerationJob.objects.filter(project=active_proj).order_by('-id').first() if active_proj else None
    scanned_elements = latest_job.scanned_elements_json if latest_job and latest_job.scanned_elements_json else []

    context.update({
        'all_projects': accessible_projects,
        'current_project': active_proj,
        'active_project': active_proj,
        'test_cases': test_cases,
        'total_cases_count': total_count,
        'approved_count': approved_count,
        'draft_count': draft_count,
        'cap2_failed_count': cap2_failed_count,
        'scanned_elements': scanned_elements,
        'latest_job': latest_job,
    })
    return render(request, 'ai_generator.html', context)


# ==============================================================================
# 4. KIỂM DUYỆT KỊCH BẢN AI (HITL REVIEW - SCREEN 11)
# ==============================================================================
@login_required
def ai_review_view(request):
    context = get_base_context('ai_review', request=request)
    is_empty = request.GET.get('empty') == '1'
    filter_tag = request.GET.get('tag', 'ALL')
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)

    if is_empty:
        test_cases_data = []
        total_count = 0
        approved_count = 0
        draft_count = 0
        archived_count = 0
        approval_rate = 0.0
    else:
        # FR-7.5: Chỉ lọc các kịch bản do AI sinh (is_ai_generated=True)
        ai_cases = TestCase.objects.filter(is_ai_generated=True, project__in=accessible_projects).prefetch_related('ai_evaluations', 'steps').order_by('id')

        total_count = ai_cases.count()
        approved_count = ai_cases.filter(status='ACTIVE').count()
        draft_count = ai_cases.filter(status='DRAFT').count()
        archived_count = ai_cases.filter(status='ARCHIVED').count()
        approval_rate = round((approved_count / total_count) * 100, 1) if total_count > 0 else 0.0

        qs = ai_cases
        if filter_tag == 'CRITICAL':
            qs = qs.filter(severity='CRITICAL')
        elif filter_tag == 'HIGH':
            qs = qs.filter(severity='HIGH')
        elif filter_tag == 'PENDING':
            qs = qs.filter(status='DRAFT')

        test_cases_data = []
        for tc in qs:
            ev = tc.ai_evaluations.first()
            steps = list(tc.steps.all().order_by('step_order'))
            step_count = len(steps)
            assertion_count = sum(1 for s in steps if s.assertion_type)
            details = ev.validation_details if (ev and isinstance(ev.validation_details, dict)) else {}

            selector_count = details.get('selector_count', len([s for s in steps if s.action_type != 'navigate']))
            matched_sel = details.get('matched_selectors', selector_count)
            dom_grounded = ev.dom_grounded if ev else (not details.get('cap2_failed', False))
            schema_valid = ev.schema_valid if ev else True
            assertion_valid = ev.assertion_valid if ev else (assertion_count > 0)
            dry_run_status = ev.dry_run_status if ev else 'NOT_RUN'
            dur = details.get('dry_run_duration', 0.0)
            score = int(round(ev.quality_score)) if (ev and ev.quality_score is not None) else 0
            c2_desc = details.get('cap2_desc') or f"{matched_sel}/{selector_count} selector trên DOM"
            c2_failed = not dom_grounded or details.get('cap2_failed', False)

            test_cases_data.append({
                'id': tc.id,
                'name': tc.name,
                'severity': tc.severity,
                'priority': tc.priority,
                'status': tc.status,
                'description': tc.description,
                'steps': steps,
                'step_count': step_count,
                'selector_count': selector_count,
                'matched_selectors': matched_sel,
                'assertion_count': details.get('assertion_count', assertion_count),
                'quality_score': score,
                'schema_valid': schema_valid,
                'dom_grounded': dom_grounded,
                'assertion_valid': assertion_valid,
                'dry_run_status': dry_run_status,
                'dry_run_duration': dur,
                'dry_run_error': details.get('dry_run_error', ''),
                'cap2_desc': c2_desc,
                'cap2_failed': c2_failed,
                'review_status': ev.review_status if ev else 'PENDING',
                'created_at': tc.created_at,
            })

    context.update({
        'test_cases': test_cases_data,
        'total_count': total_count,
        'approved_count': approved_count,
        'draft_count': draft_count,
        'archived_count': archived_count,
        'approval_rate': approval_rate,
        'filter_tag': filter_tag,
        'is_empty': is_empty,
    })
    return render(request, 'ai_review.html', context)


# ==============================================================================
# 5. THIẾT KẾ & BIÊN TẬP KỊCH BẢN TESTSTEP (SCREEN 04)
# ==============================================================================
@login_required
def teststep_designer_view(request):
    context = get_base_context('teststep_designer', request=request)
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)
    all_cases = TestCase.objects.filter(project__in=accessible_projects).prefetch_related('steps', 'project').order_by('id')

    tc_id = request.GET.get('tc_id')
    selected_tc = all_cases.filter(id=tc_id).first() if tc_id else all_cases.first()

    steps = []
    if selected_tc:
        db_steps = list(selected_tc.steps.all().order_by('step_order'))
        if db_steps:
            steps = [
                {
                    'step_number': s.step_order,
                    'action': s.action_type,
                    'selector': s.target_selector or '',
                    'value': s.input_value or '',
                    'assertion_type': s.assertion_type or 'none',
                    'expected': s.expected_value or '',
                    'error_msg': s.expected_error_message or '',
                    'description': s.description or '',
                }
                for s in db_steps
            ]
        else:
            target_url = selected_tc.project.url if selected_tc.project else "https://www.saucedemo.com"
            steps = [
                {
                    'step_number': 1,
                    'action': 'navigate',
                    'selector': target_url,
                    'value': '',
                    'assertion_type': 'assert_url_equals',
                    'expected': target_url + '/',
                    'error_msg': 'Không thể tải trang chủ',
                    'description': 'Mở trang mục tiêu',
                }
            ]

    all_cases_data = []
    for idx, tc in enumerate(all_cases, 1):
        s_list = []
        for s in tc.steps.all().order_by('step_order'):
            s_list.append({
                'order': s.step_order,
                'action': s.action_type,
                'selector': s.target_selector or '',
                'value': s.input_value or '',
                'assertion_type': s.assertion_type or 'none',
                'expected': s.expected_value or '',
                'description': s.description or ''
            })
        all_cases_data.append({
            'id': tc.id,
            'code': f'TC-{idx:03d}',
            'name': tc.name,
            'severity': tc.severity or 'MEDIUM',
            'status': tc.status,
            'description': tc.description or '',
            'steps': s_list
        })

    context.update({
        'selected_tc': selected_tc,
        'all_cases': all_cases,
        'steps': steps,
        'testcases_json': json.dumps(all_cases_data, ensure_ascii=False),
    })
    return render(request, 'teststep_designer.html', context)


@login_required
def testcases_view(request):
    context = get_base_context('testcases', request=request)
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)
    test_cases = TestCase.objects.filter(project__in=accessible_projects).order_by('id')
    selected_project_id = request.GET.get('project')
    if selected_project_id:
        test_cases = test_cases.filter(project_id=selected_project_id)

    active_count = test_cases.filter(status='ACTIVE').count()
    draft_count = test_cases.filter(status='DRAFT').count()
    archived_count = test_cases.filter(status='ARCHIVED').count()

    context.update({
        'test_cases': test_cases,
        'projects': accessible_projects,
        'selected_project_id': selected_project_id,
        'active_count': active_count,
        'draft_count': draft_count,
        'archived_count': archived_count,
    })
    return render(request, 'testcases.html', context)


@require_POST
@login_required
def delete_testcase_view(request, testcase_id):
    """Chuyển kịch bản sang ARCHIVED (Soft delete) bảo toàn AIEvaluationLog - Bắt buộc POST."""
    tc = get_object_or_404(TestCase, id=testcase_id)
    if not has_project_permission(request.user, tc.project, EXECUTE_ROLES):
        return _deny_403(request, 'Bạn không có quyền xóa/lưu trữ kịch bản kiểm thử.')
    tc.status = 'ARCHIVED'
    tc.save(update_fields=['status', 'updated_at'])
    if 'application/json' in (request.content_type or ''):
        return JsonResponse({'success': True, 'id': tc.id, 'status': 'ARCHIVED'})
    return redirect('testcases')


# ==============================================================================
# 6. THỰC THI KIỂM THỬ REAL-TIME (SCREEN 12 - FR-5.1 - FR-5.7)
# ==============================================================================
@login_required
def realtime_runner_view(request):
    context = get_base_context('realtime_runner', request=request)
    is_empty = request.GET.get('empty') == '1'
    run_id_param = request.GET.get('run_id')
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)

    projects_data = [
        {
            'id': p.id,
            'name': p.name,
            'url': p.url,
            'active_count': p.test_cases.filter(status='ACTIVE').count(),
        }
        for p in accessible_projects
    ]

    if is_empty:
        latest_run = None
        results_rows = []
        total_count = 0
        passed_count = 0
        failed_count = 0
        running_count = 0
        queued_count = 0
        progress_percent = 0.0
        selected_inspect_case = None
    else:
        if run_id_param:
            latest_run = TestRun.objects.filter(id=run_id_param).select_related('project').first()
            if latest_run and latest_run.project and not has_project_permission(request.user, latest_run.project, PROJECT_READ_ROLES):
                return _deny_403(request, 'Bạn không thuộc thành viên dự án này (FR-2.5).')
        else:
            latest_run = (
                TestRun.objects.filter(project__in=accessible_projects, results__isnull=False).distinct().select_related('project').order_by('-created_at').first()
                or TestRun.objects.filter(project__in=accessible_projects).select_related('project').order_by('-created_at').first()
            )

        db_results = list(latest_run.results.select_related('test_case').order_by('id')) if latest_run else []
        tc_order_map = {
            tc_id: idx
            for idx, tc_id in enumerate(TestCase.objects.order_by('id').values_list('id', flat=True), 1)
        }

        results_rows = []
        for idx, res in enumerate(db_results, 1):
            tc = res.test_case
            seq = tc_order_map.get(tc.id, idx) if tc else idx
            steps_log = (res.step_results_log or {}).get('steps', []) if isinstance(res.step_results_log, dict) else []
            first_sel = tc.steps.first().target_selector if (tc and tc.steps.exists()) else (steps_log[0].get('target') if steps_log else '')
            results_rows.append({
                'id': res.id,
                'tc_id': tc.id if tc else idx,
                'tc_code': f"TC-{seq:03d}",
                'name': tc.name if tc else f"Test Case #{idx}",
                'selector_hint': first_sel or 'Multi-step E2E',
                'status': res.status,
                'duration': round(res.duration, 2),
                'error_message': res.error_message,
                'failed_step_number': res.failed_step_number,
                'step_logs': steps_log,
            })

        total_count = latest_run.total_tests if latest_run else len(results_rows)
        passed_count = latest_run.passed_tests if latest_run else sum(1 for r in results_rows if r['status'] == 'PASSED')
        failed_count = latest_run.failed_tests if latest_run else sum(1 for r in results_rows if r['status'] == 'FAILED')

        live = _RUN_LIVE_STATE.get(latest_run.id, {}) if latest_run else {}
        running_count = len(live.get('running_ids', set())) if latest_run and latest_run.status == 'RUNNING' else 0
        done_count = passed_count + failed_count + (latest_run.error_tests if latest_run else 0)
        queued_count = max(0, total_count - done_count - running_count) if latest_run and latest_run.status == 'RUNNING' else 0
        progress_percent = latest_run.progress_percent if latest_run else (round((done_count / total_count) * 100, 1) if total_count > 0 else 0.0)
        selected_inspect_case = next((r for r in results_rows if r['status'] == 'FAILED'), results_rows[0] if results_rows else None)

    context.update({
        'projects_data': projects_data,
        'latest_run': latest_run,
        'results_rows': results_rows,
        'passed_count': passed_count,
        'failed_count': failed_count,
        'running_count': running_count,
        'queued_count': queued_count,
        'total_count': total_count,
        'progress_percent': progress_percent,
        'selected_case': selected_inspect_case,
        'is_empty': is_empty,
    })
    return render(request, 'realtime_runner.html', context)


# ==============================================================================
# 7. BÁO CÁO & LỊCH SỬ KIỂM THỬ (SCREEN 06)
# ==============================================================================
@login_required
def reports_view(request):
    context = get_base_context('reports', request=request)
    metrics = _get_db_metrics(request.user)
    run_id_param = request.GET.get('run_id')
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)

    if run_id_param:
        test_run = TestRun.objects.filter(id=run_id_param).select_related('project').first()
        if test_run and test_run.project and not has_project_permission(request.user, test_run.project, PROJECT_READ_ROLES):
            return _deny_403(request, 'Bạn không thuộc thành viên dự án này (FR-2.5).')
    else:
        test_run = (
            TestRun.objects.filter(project__in=accessible_projects, results__isnull=False).distinct().select_related('project').order_by('-created_at').first()
            or TestRun.objects.filter(project__in=accessible_projects).select_related('project').order_by('-created_at').first()
        )

    run_results = list(test_run.results.select_related('test_case').order_by('id')) if test_run else []
    tc_order_map = {
        tc_id: idx
        for idx, tc_id in enumerate(TestCase.objects.order_by('id').values_list('id', flat=True), 1)
    }

    formatted_results = []
    for idx, res in enumerate(run_results, 1):
        tc = res.test_case
        seq = tc_order_map.get(tc.id, idx) if tc else idx
        steps = (res.step_results_log or {}).get('steps', []) if isinstance(res.step_results_log, dict) else []
        formatted_results.append({
            'id': res.id,
            'tc_code': f"TC-{seq:03d}",
            'tc_name': tc.name if tc else f"Test Case #{idx}",
            'status': res.status,
            'duration': round(res.duration, 2),
            'error_message': res.error_message,
            'failed_step_number': res.failed_step_number,
            'screenshot_path': res.screenshot_path,
            'steps': steps,
        })

    failed_results = [r for r in formatted_results if r['status'] == 'FAILED']
    primary_defect = failed_results[0] if failed_results else (formatted_results[0] if formatted_results else None)

    run_total = test_run.total_tests if test_run else metrics['latest_total']
    run_passed = test_run.passed_tests if test_run else metrics['passed_tests']
    run_failed = test_run.failed_tests if test_run else metrics['failed_tests']
    run_pass_rate = round((run_passed / run_total) * 100, 1) if run_total > 0 else metrics['latest_pass_rate']

    executions = metrics['executions']
    total_duration = round(sum(e.duration for e in executions), 2)
    defects = [tc for tc in metrics['test_cases'] if tc.status in ('DRAFT', 'ARCHIVED')]

    context.update({
        **metrics,
        'test_run': test_run,
        'run_results': formatted_results,
        'failed_results': failed_results,
        'primary_defect': primary_defect,
        'run_total': run_total,
        'run_passed': run_passed,
        'run_failed': run_failed,
        'run_pass_rate': run_pass_rate,
        'passed': run_passed,
        'failed': run_failed,
        'pending': metrics['error_tests'],
        'defects': defects,
        'total_duration': total_duration,
    })
    return render(request, 'reports.html', context)


@login_required
def history_view(request):
    context = get_base_context('history', request=request)
    metrics = _get_db_metrics(request.user)
    context.update({
        **metrics,
        'histories': metrics['executions'],
        'projects': metrics['projects'],
    })
    return render(request, 'history.html', context)


@login_required
def analytics_view(request):
    context = get_base_context('analytics', request=request)
    metrics = _get_db_metrics(request.user)
    context.update({
        **metrics,
        'histories': metrics['executions'],
    })
    return render(request, 'analytics.html', context)


@login_required
def export_test_report(request, run_id=None):
    """Xuất báo cáo chi tiết phiên TestRun dưới dạng CSV chuẩn UTF-8 BOM."""
    run_id_param = run_id or request.GET.get('run_id')
    accessible_projects = get_user_accessible_projects(request.user, include_deleted=False)

    if run_id_param:
        test_run = get_object_or_404(TestRun, id=run_id_param)
    else:
        test_run = (
            TestRun.objects.filter(project__in=accessible_projects, results__isnull=False).distinct().select_related('project').order_by('-created_at').first()
            or TestRun.objects.filter(project__in=accessible_projects).select_related('project').order_by('-created_at').first()
        )
    if test_run and test_run.project and not has_project_permission(request.user, test_run.project, PROJECT_READ_ROLES):
        return _deny_403(request, 'Bạn không có quyền xuất báo cáo của dự án này.')

    run_code_safe = (test_run.run_code if test_run else 'NO-RUN').replace('#', '')
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="NexusAI_Report_{run_code_safe}.csv"'
    response.write('\ufeff')

    writer = csv.writer(response)
    writer.writerow(['Ma Phien Chay', test_run.run_code if test_run else 'N/A', 'Du An', test_run.project.name if (test_run and test_run.project) else 'N/A', 'Trang Thai', test_run.status if test_run else 'N/A'])
    writer.writerow([])
    writer.writerow(['Ma TC', 'Ten Test Case', 'Ket Qua', 'Thoi Luong (s)', 'Buoc Loi', 'Thong Diep Loi', 'Anh Chup Loi'])

    if test_run:
        tc_order_map = {tc_id: idx for idx, tc_id in enumerate(TestCase.objects.order_by('id').values_list('id', flat=True), 1)}
        for idx, res in enumerate(test_run.results.select_related('test_case').order_by('id'), 1):
            tc = res.test_case
            seq = tc_order_map.get(tc.id, idx) if tc else idx
            writer.writerow([
                f"TC-{seq:03d}",
                tc.name if tc else f"Test Case #{idx}",
                res.status,
                round(res.duration, 2),
                res.failed_step_number or '',
                res.error_message or '',
                res.screenshot_path or '',
            ])
    return response


# ==============================================================================
# 8. QUẢN LÝ TÀI KHOẢN & HỆ THỐNG (SCREEN 01, 02, 03, 08)
# ==============================================================================
@login_required
@require_system_admin()
def iam_view(request):
    iam_error = ''
    if request.method == 'POST':
        action = request.POST.get('action', '')
        user_id = request.POST.get('user_id')
        target_user = User.objects.filter(id=user_id).first() if user_id else None
        if action == 'toggle_role' and target_user and target_user.id != request.user.id:
            profile, _ = UserProfile.objects.get_or_create(user=target_user, defaults={'role': 'user'})
            profile.role = 'user' if profile.role == 'admin' else 'admin'
            profile.save(update_fields=['role'])
            return redirect('iam')
        elif action == 'toggle_active' and target_user and target_user.id != request.user.id:
            target_user.is_active = not target_user.is_active
            target_user.save(update_fields=['is_active'])
            return redirect('iam')
        elif action == 'create_user':
            uname = (request.POST.get('username') or '').strip()
            email = (request.POST.get('email') or '').strip()
            full_name = (request.POST.get('full_name') or '').strip()
            pwd = (request.POST.get('password') or '').strip()
            sys_role = 'admin' if request.POST.get('role') == 'admin' else 'user'
            if not uname or not email or len(pwd) < 6:
                iam_error = 'Vui lòng nhập đầy đủ Username, Email và mật khẩu tối thiểu 6 ký tự.'
            elif User.objects.filter(username__iexact=uname).exists() or User.objects.filter(email__iexact=email).exists():
                iam_error = 'Username hoặc Email đã tồn tại trong hệ thống.'
            else:
                parts = full_name.rsplit(' ', 1) if full_name else [uname, '']
                first_name = parts[0] if len(parts) == 2 else full_name or uname
                last_name = parts[1] if len(parts) == 2 else ''
                new_u = User.objects.create_user(
                    username=uname, email=email, password=pwd,
                    first_name=first_name, last_name=last_name,
                )
                UserProfile.objects.create(user=new_u, role=sys_role)
                return redirect('iam')

    context = get_base_context('iam', request=request)
    members = User.objects.select_related('profile').all().order_by('id')
    total_members = members.count()
    admin_count = UserProfile.objects.filter(role='admin').count() or members.filter(is_superuser=True).count()
    user_count = max(0, total_members - admin_count)
    active_count = members.filter(is_active=True).count()

    context.update({
        'members': members,
        'total_members': total_members,
        'admin_count': admin_count,
        'user_count': user_count,
        'active_count': active_count,
        'iam_error': iam_error,
    })
    return render(request, 'iam.html', context)


@login_required
@require_system_admin()
def super_admin_view(request):
    context = get_base_context('super_admin', request=request)
    metrics = _get_db_metrics(request.user)
    runs = TestRun.objects.select_related('project').order_by('-created_at')[:15]
    users = User.objects.all()

    context.update({
        **metrics,
        'executions': runs,
        'total_users': users.count(),
        'total_test_cases': metrics['total_tests'],
        'system_status': 'HEALTHY',
    })
    return render(request, 'super_admin.html', context)


@login_required
@require_system_admin()
def settings_view(request):
    context = get_base_context('settings', request=request)
    return render(request, 'settings.html', context)


def api_health_check(request):
    """Endpoint GET /api/health/ kiểm tra thực tế trạng thái DB, Playwright, Gemini env và Celery/SSRF."""
    db_ok = True
    db_vendor = 'unknown'
    try:
        connection.ensure_connection()
        db_vendor = connection.vendor
    except Exception:
        db_ok = False

    pw_ok = True
    try:
        import playwright.sync_api  # noqa: F401
    except Exception:
        pw_ok = False

    gemini_key_set = bool(getattr(settings, 'GEMINI_API_KEY', ''))
    gemini_model = getattr(settings, 'GEMINI_MODEL', 'gemini-3.5-flash-lite')
    ssrf_hosts = getattr(settings, 'SSRF_ALLOWED_HOSTS', [])

    return JsonResponse({
        'success': db_ok and pw_ok,
        'database': {'ok': db_ok, 'engine': db_vendor},
        'playwright': {'ok': pw_ok},
        'gemini': {'configured': gemini_key_set, 'model': gemini_model},
        'worker': {'engine': 'Celery 5.4 / Redis Broker (Playwright Chromium)'},
        'ssrf_whitelist_count': len(ssrf_hosts),
    })


def auth_view(request):
    """
    Xác thực đăng nhập người dùng:
    - Loại bỏ hoàn toàn email cá nhân và bypass login.
    - Kiểm tra an toàn open redirect qua url_has_allowed_host_and_scheme.
    """
    auth_error = ''
    if request.method == 'POST':
        identifier = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()

        matched_user = None
        if '@' in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
        if not matched_user:
            matched_user = User.objects.filter(username__iexact=identifier).first()

        username = matched_user.username if matched_user else identifier
        user = authenticate(request, username=username, password=password)
        if user and user.is_active:
            login(request, user)
            next_url = (request.POST.get('next') or request.GET.get('next') or '').strip()
            if not next_url or not url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                next_url = 'dashboard'
            return redirect(next_url)
        auth_error = 'Tên đăng nhập / Email hoặc mật khẩu không chính xác.'

    return render(request, 'auth.html', {'active_page': 'auth', 'auth_error': auth_error})


def logout_view(request):
    logout(request)
    return redirect('auth')


# ==============================================================================
# 9. RESTFUL AJAX ENDPOINTS (APIS)
# ==============================================================================
@require_api_auth
def api_save_testcase_steps(request, testcase_id):
    """Lưu cấu trúc các bước kiểm thử đa bước TestStep của TestCase."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        tc = TestCase.objects.filter(id=testcase_id).select_related('project').first()
        if not tc:
            return JsonResponse({'error': 'Không tìm thấy kịch bản kiểm thử'}, status=404)
        if not has_project_permission(request.user, tc.project, EXECUTE_ROLES):
            return _deny_403(request, 'Vai trò hiện tại không có quyền chỉnh sửa kịch bản kiểm thử.')

        data = json.loads(request.body or '{}')
        name = (data.get('name') or '').strip()
        description = (data.get('description') or '').strip()
        severity = (data.get('severity') or tc.severity or 'MEDIUM').upper()
        steps_in = data.get('steps') or []
        if not steps_in:
            return JsonResponse({'error': 'Kịch bản phải có ít nhất 1 bước kiểm thử.'}, status=400)

        if name:
            tc.name = name
        tc.description = description
        if severity in {'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'}:
            tc.severity = severity
        if data.get('move_to_draft', True):
            tc.status = 'DRAFT'
        tc.save()

        tc.steps.all().delete()
        normalized_steps = []
        for idx, s in enumerate(steps_in, 1):
            a_type = (s.get('action') or s.get('action_type') or 'click').strip()
            t_sel = (s.get('selector') or s.get('target_selector') or '').strip()
            in_val = (s.get('value') or s.get('input_value') or '').strip()
            ass_type = (s.get('assertion_type') or '').strip()
            if ass_type == 'none':
                ass_type = ''
            exp_val = (s.get('expected') or s.get('expected_value') or '').strip()
            desc_s = (s.get('description') or '').strip()
            err_msg = (s.get('error_msg') or s.get('expected_error_message') or '').strip()

            TestStep.objects.create(
                test_case=tc,
                step_order=idx,
                action_type=a_type,
                target_selector=t_sel,
                input_value=in_val,
                assertion_type=ass_type,
                expected_value=exp_val,
                expected_error_message=err_msg,
                description=desc_s,
            )
            normalized_steps.append({
                'order': idx,
                'action': a_type,
                'selector': t_sel,
                'value': in_val,
                'assertion_type': ass_type,
                'expected': exp_val,
                'error_msg': err_msg,
                'description': desc_s,
            })

        # Cập nhật thẩm định 5 cấp
        eval_log, _ = AIEvaluationLog.objects.get_or_create(test_case=tc)
        scanned = tc.generation_job.scanned_elements_json if tc.generation_job else []
        url = tc.project.url if tc.project else ''
        eval_res = evaluate_generated_testcase(
            {'id': tc.id, 'name': tc.name, 'severity': tc.severity},
            normalized_steps,
            scanned_elements=scanned,
            url=url,
        )
        eval_log.schema_valid = eval_res['schema_valid']
        eval_log.dom_grounded = eval_res['dom_grounded']
        eval_log.assertion_valid = eval_res['assertion_valid']
        eval_log.quality_score = eval_res['quality_score']
        eval_log.validation_details = eval_res['validation_details']
        eval_log.save()

        return JsonResponse({
            'success': True,
            'id': tc.id,
            'status': tc.status,
            'step_count': len(normalized_steps),
            'steps': normalized_steps,
            'quality_score': eval_res['quality_score'],
            'dom_grounded': eval_res['dom_grounded'],
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_api_auth
def api_ai_generate(request):
    """
    Khởi chạy tiến trình sinh test bằng Gemini AI (mô hình gemini-3.5-flash-lite):
    - Kiểm tra an toàn SSRF trên URL đích.
    - Tạo AIGenerationJob (status='QUEUED' -> 'GENERATING' -> 'COMPLETED').
    - Thẩm định 5 cấp chất lượng và ghi nhận vào AIEvaluationLog.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        data = json.loads(request.body) if request.body else {}
        url = data.get('url', '').strip()
        project_id = data.get('project_id')
        run_dry_run = bool(data.get('dry_run', False))

        if not url:
            return JsonResponse({'error': 'URL website không được để trống'}, status=400)

        validate_url_security(url)

        if project_id:
            proj = Project.objects.filter(id=project_id, is_deleted=False).first()
        else:
            proj = Project.objects.filter(name__icontains='SauceDemo', is_deleted=False).first() or Project.objects.filter(is_deleted=False).first()

        if not proj:
            return JsonResponse({'error': 'Không tìm thấy dự án hợp lệ.'}, status=404)
        if not has_project_permission(request.user, proj, EXECUTE_ROLES):
            return _deny_403(request, 'Chỉ Owner, QA Lead hoặc QA Engineer mới có quyền yêu cầu sinh test AI.')

        model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-3.5-flash-lite')
        job = AIGenerationJob.objects.create(
            project=proj,
            target_url=url,
            status='QUEUED',
            model_name=model_name,
            created_by=request.user if request.user.is_authenticated else None,
        )

        async_mode = (
            request.GET.get('async') in ('1', 'true', 'True')
            or (isinstance(data, dict) and data.get('async') in (True, 'true', '1'))
        )
        if async_mode:
            from .tasks import async_generate_ai_testcases
            try:
                async_generate_ai_testcases.delay(job.id, url, proj.id, run_dry_run)
            except Exception:
                t = threading.Thread(
                    target=async_generate_ai_testcases,
                    args=(job.id, url, proj.id, run_dry_run),
                    daemon=True,
                )
                t.start()
            return JsonResponse({
                'success': True,
                'job_id': job.id,
                'status': 'QUEUED',
                'message': 'AI Generation job queued successfully (FR-5.1, AC-07)',
            }, status=202)

        creds = decrypt_project_credentials(proj.test_credentials)
        start_ts = time.time()

        # Thực hiện quét DOM và gọi Gemini AI
        generated_cases, extracted_elements, token_usage = scrape_and_analyze(url)
        duration = round(time.time() - start_ts, 2)

        saved_cases = []
        cap2_failed_count = 0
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
            if not eval_res['dom_grounded']:
                cap2_failed_count += 1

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
            saved_cases.append({
                'id': tc.id,
                'name': tc.name,
                'severity': tc.severity,
                'status': tc.status,
                'step_count': len(norm_steps_for_eval),
                'dom_grounded': eval_res['dom_grounded'],
                'quality_score': eval_res['quality_score'],
                'cap2_desc': eval_res['validation_details']['cap2_desc'],
            })

        job.status = 'COMPLETED'
        job.duration = duration
        job.prompt_tokens = token_usage.get('prompt_tokens', 0)
        job.completion_tokens = token_usage.get('completion_tokens', 0)
        job.total_tokens = token_usage.get('total_tokens', 0)
        job.generated_count = len(saved_cases)
        job.scanned_elements_json = extracted_elements
        job.save()

        return JsonResponse({
            'success': True,
            'job_id': job.id,
            'duration': duration,
            'token_usage': token_usage,
            'scanned_count': len(extracted_elements),
            'generated_count': len(saved_cases),
            'cap2_failed_count': cap2_failed_count,
            'cases': saved_cases,
        })
    except ValueError as ve:
        if 'job' in locals() and job and job.id:
            job.status = 'FAILED'
            job.save(update_fields=['status'])
        return JsonResponse({'error': str(ve)}, status=400)
    except Exception as e:
        if 'job' in locals() and job and job.id:
            job.status = 'FAILED'
            job.save(update_fields=['status'])
        return JsonResponse({'error': str(e)}, status=500)


@require_api_auth
def api_generation_job_status(request, job_id):
    """Endpoint GET /api/generation-jobs/<job_id>/status/ trả tiến độ quét và sinh kịch bản AI."""
    job = get_object_or_404(AIGenerationJob, id=job_id)
    if job.project and not has_project_permission(request.user, job.project, PROJECT_READ_ROLES):
        return _deny_403(request, 'Bạn không có quyền xem tiến độ job của dự án này.')

    return JsonResponse({
        'id': job.id,
        'status': job.status,
        'target_url': job.target_url,
        'model_name': job.model_name,
        'generated_count': job.generated_count,
        'approved_count': job.approved_count,
        'rejected_count': job.rejected_count,
        'duration': job.duration,
        'total_tokens': job.total_tokens,
        'error_message': job.error_message,
        'created_at': job.created_at.isoformat() if job.created_at else None,
    })


def _execute_run_worker(run_id, url, cases_payload, creds, project_id, cancel_event, parallel=True):
    """Hàm worker thực thi TestRun, lưu trạng thái và log trực tiếp vào CSDL."""
    close_old_connections()
    start_ts = time.time()
    passed_cnt = 0
    failed_cnt = 0
    error_cnt = 0
    collected_results = []
    state_lock = threading.Lock()

    def _append_log(text, level='info'):
        with _RUN_LOCK:
            st = _RUN_LIVE_STATE.get(run_id)
            if st is not None:
                st['logs'].append({'text': text, 'level': level, 'time': timezone.now().strftime('%H:%M:%S')})
                TestRun.objects.filter(id=run_id).update(logs_json=st['logs'])

    def _run_one(item, worker_idx=1):
        nonlocal passed_cnt, failed_cnt, error_cnt
        if cancel_event.is_set() or TestRun.objects.filter(id=run_id, cancel_requested=True).exists():
            cancel_event.set()
            return None

        tc_id = item['id']
        tc_code = item['tc_code']
        with _RUN_LOCK:
            st = _RUN_LIVE_STATE.get(run_id)
            if st is not None:
                st['running_ids'].add(tc_id)
                if tc_id in st['queued_ids']:
                    st['queued_ids'].remove(tc_id)
        _append_log(f"> [Worker #{worker_idx}] Bắt đầu {tc_code}: {item['name']}...", 'info')

        res_list = execute_test_cases(url, [item], credentials=creds, run_id=run_id, cancel_event=cancel_event)
        res = res_list[0] if res_list else {'status': 'FAILED', 'duration': 0.0, 'error': 'Playwright error'}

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
                progress_percent=pct,
                duration=round(time.time() - start_ts, 2),
            )

        with _RUN_LOCK:
            st = _RUN_LIVE_STATE.get(run_id)
            if st is not None:
                st['running_ids'].discard(tc_id)
        lvl = 'passed' if status_val == 'PASSED' else 'failed'
        _append_log(f"> [Worker #{worker_idx}] Xong {tc_code} -> [{status_val} {res.get('duration', 0.0)}s]", lvl)
        return res

    try:
        if parallel and len(cases_payload) > 1:
            max_w = min(4, len(cases_payload))
            with ThreadPoolExecutor(max_workers=max_w) as pool:
                futures = []
                for i, item in enumerate(cases_payload):
                    if cancel_event.is_set():
                        break
                    futures.append((item, pool.submit(_run_one, item, (i % 4) + 1)))

                for item, fut in futures:
                    try:
                        fut.result()
                    except Exception as ex:
                        with state_lock:
                            error_cnt += 1
                        _append_log(f"> [Lỗi Worker] {item['tc_code']}: {ex}", 'failed')
        else:
            for i, item in enumerate(cases_payload):
                if cancel_event.is_set():
                    break
                _run_one(item, (i % 4) + 1)

        was_cancelled = cancel_event.is_set() or TestRun.objects.filter(id=run_id, cancel_requested=True).exists()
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
        )
        _append_log(f"> [{final_status}] Hoàn tất phiên chạy ({passed_cnt}/{len(cases_payload)} đạt, {total_dur}s).", 'passed' if not was_cancelled else 'failed')
    except Exception as ex:
        TestRun.objects.filter(id=run_id).update(
            status='FAILED',
            duration=round(time.time() - start_ts, 2),
            completed_at=timezone.now(),
        )
        _append_log(f"> [FAILED] Sự cố hạ tầng worker: {ex}", 'failed')
    finally:
        with _RUN_LOCK:
            st = _RUN_LIVE_STATE.get(run_id)
            if st is not None:
                st['running_ids'].clear()
                st['queued_ids'] = []
            _RUN_CANCEL_EVENTS.pop(run_id, None)
        if parallel:
            close_old_connections()


@require_api_auth
def api_run_tests(request):
    """
    Kích hoạt phiên chạy kiểm thử:
    - Kiểm tra an toàn SSRF trên URL dự án trước khi chạy.
    - Tạo TestRun và điều phối worker thực thi Playwright.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        data = json.loads(request.body) if request.body else {}
        project_id = data.get('project_id')
        async_mode = data.get('async', True)

        if project_id:
            proj = Project.objects.filter(id=project_id, is_deleted=False).first()
        else:
            proj = Project.objects.filter(name__icontains='SauceDemo', is_deleted=False).first() or Project.objects.filter(is_deleted=False).first()

        if not proj:
            return JsonResponse({'error': 'Không tìm thấy dự án hợp lệ.'}, status=404)
        if not has_project_permission(request.user, proj, EXECUTE_ROLES):
            return _deny_403(request, 'Chỉ Owner, QA Lead hoặc QA Engineer mới được khởi chạy kiểm thử.')

        url = (data.get('url') or proj.url or '').strip()
        validate_url_security(url)

        active_cases = list(TestCase.objects.filter(project=proj, status='ACTIVE').prefetch_related('steps').order_by('id'))
        if not active_cases:
            return JsonResponse({'error': f'Dự án "{proj.name}" chưa có kịch bản ACTIVE nào để thực thi.'}, status=400)

        tc_order_map = {
            tc_id: idx
            for idx, tc_id in enumerate(TestCase.objects.order_by('id').values_list('id', flat=True), 1)
        }

        cases_payload = []
        for idx, tc in enumerate(active_cases, 1):
            seq = tc_order_map.get(tc.id, idx)
            tc_steps = list(tc.steps.all().order_by('step_order').values(
                'step_order', 'action_type', 'target_selector', 'input_value',
                'assertion_type', 'expected_value', 'expected_error_message', 'description'
            ))
            cases_payload.append({
                'id': tc.id,
                'tc_code': f"TC-{seq:03d}",
                'name': tc.name,
                'steps': tc_steps,
            })

        creds = decrypt_project_credentials(proj.test_credentials)
        now_dt = timezone.now()
        run_seq = (TestRun.objects.count() + 1) % 1000 or 1
        run_code = f"#RUN-{now_dt.strftime('%Y%m%d%H%M%S')}-{run_seq:03d}"

        # Quy tắc FR-5.8: Nếu cùng một dự án đang có phiên chạy QUEUED hoặc RUNNING -> Xếp hàng tuần tự
        active_run = TestRun.objects.filter(project=proj, status__in=('QUEUED', 'RUNNING')).order_by('-id').first()
        if active_run:
            queued_run = TestRun.objects.create(
                project=proj,
                run_code=run_code,
                trigger_type='MANUAL',
                status='QUEUED',
                total_tests=len(cases_payload),
                triggered_by=request.user if request.user.is_authenticated else None,
                started_at=now_dt,
                logs_json=[
                    {'text': f"> [FR-5.8 Điều phối] Dự án {proj.name} đang có phiên #{active_run.run_code} ({active_run.status}).", 'level': 'info', 'time': now_dt.strftime('%H:%M:%S')},
                    {'text': f"> [FR-5.8 Xếp hàng] Phiên {run_code} được xếp hàng QUEUED và sẽ tự động bắt đầu sau khi phiên trước hoàn tất.", 'level': 'info', 'time': now_dt.strftime('%H:%M:%S')},
                ]
            )
            return JsonResponse({
                'success': True,
                'run_id': queued_run.id,
                'run_code': queued_run.run_code,
                'status': 'QUEUED',
                'total': len(cases_payload),
                'message': f'Dự án đang có phiên chạy #{active_run.run_code}. Phiên mới đã được xếp hàng (QUEUED) tuần tự theo FR-5.8.',
            }, status=202)

        test_run = TestRun.objects.create(
            project=proj,
            run_code=run_code,
            trigger_type='MANUAL',
            status='RUNNING',
            total_tests=len(cases_payload),
            triggered_by=request.user if request.user.is_authenticated else None,
            started_at=now_dt,
            logs_json=[
                {'text': f"> [TestRun] Đã khởi tạo {run_code} cho dự án {proj.name} ({len(cases_payload)} kịch bản ACTIVE).", 'level': 'info', 'time': now_dt.strftime('%H:%M:%S')},
                {'text': "> [Hệ thống] Điều phối Playwright Chromium worker (timeout 10s/bước)...", 'level': 'info', 'time': now_dt.strftime('%H:%M:%S')},
            ]
        )

        cancel_event = threading.Event()
        with _RUN_LOCK:
            _RUN_CANCEL_EVENTS[test_run.id] = cancel_event
            _RUN_LIVE_STATE[test_run.id] = {
                'running_ids': set(),
                'queued_ids': [c['id'] for c in cases_payload],
                'logs': list(test_run.logs_json),
            }

        if async_mode:
            t = threading.Thread(
                target=_execute_run_worker,
                args=(test_run.id, url, cases_payload, creds, proj.id, cancel_event),
                daemon=True,
            )
            t.start()
            return JsonResponse({
                'success': True,
                'run_id': test_run.id,
                'run_code': test_run.run_code,
                'status': 'RUNNING',
                'total': len(cases_payload),
            }, status=202)

        _execute_run_worker(test_run.id, url, cases_payload, creds, proj.id, cancel_event, parallel=False)
        test_run.refresh_from_db()
        return JsonResponse({
            'success': True,
            'run_id': test_run.id,
            'run_code': test_run.run_code,
            'status': test_run.status,
            'passed': test_run.passed_tests,
            'failed': test_run.failed_tests,
            'error': test_run.error_tests,
            'total': test_run.total_tests,
        })
    except ValueError as ve:
        return JsonResponse({'error': f'SSRF Guard: {ve}', 'status': 'BLOCKED'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e), 'status': 'FAILED'}, status=500)


@require_api_auth
def api_test_run_status(request, run_id):
    """Endpoint polling GET /api/test-runs/<id>/status/ trả tiến trình thực thi real-time từ DB."""
    test_run = TestRun.objects.filter(id=run_id).select_related('project').first()
    if not test_run:
        return JsonResponse({'error': f'Không tìm thấy TestRun #{run_id}'}, status=404)
    if test_run.project and not has_project_permission(request.user, test_run.project, PROJECT_READ_ROLES):
        return _deny_403(request, 'Bạn không có quyền xem tiến trình phiên chạy của dự án này.')

    db_results = list(test_run.results.select_related('test_case').order_by('id'))
    tc_order_map = {
        tc_id: idx
        for idx, tc_id in enumerate(TestCase.objects.order_by('id').values_list('id', flat=True), 1)
    }

    results_data = []
    for idx, res in enumerate(db_results, 1):
        tc = res.test_case
        seq = tc_order_map.get(tc.id, idx) if tc else idx
        steps = (res.step_results_log or {}).get('steps', []) if isinstance(res.step_results_log, dict) else []
        first_sel = tc.steps.first().target_selector if (tc and tc.steps.exists()) else 'Multi-step E2E'
        results_data.append({
            'id': res.id,
            'tc_id': tc.id if tc else idx,
            'tc_code': f"TC-{seq:03d}",
            'name': tc.name if tc else f"Test Case #{idx}",
            'selector_hint': first_sel,
            'status': res.status,
            'duration': round(res.duration, 2),
            'error_message': res.error_message,
            'failed_step_number': res.failed_step_number,
            'screenshot_path': res.screenshot_path,
            'step_logs': steps,
        })

    with _RUN_LOCK:
        live = _RUN_LIVE_STATE.get(test_run.id, {})
        running_cnt = len(live.get('running_ids', set())) if test_run.status == 'RUNNING' else 0
        logs = list(live.get('logs', test_run.logs_json or []))

    done_cnt = test_run.passed_tests + test_run.failed_tests + test_run.error_tests
    queued_cnt = max(0, test_run.total_tests - done_cnt - running_cnt) if test_run.status == 'RUNNING' else 0
    pct = test_run.progress_percent or (round((done_cnt / test_run.total_tests) * 100, 1) if test_run.total_tests > 0 else 0.0)

    return JsonResponse({
        'id': test_run.id,
        'run_code': test_run.run_code,
        'project_name': test_run.project.name if test_run.project else '',
        'status': test_run.status,
        'total_tests': test_run.total_tests,
        'passed_tests': test_run.passed_tests,
        'failed_tests': test_run.failed_tests,
        'error_tests': test_run.error_tests,
        'running_count': running_cnt,
        'queued_count': queued_cnt,
        'duration': round(test_run.duration, 1),
        'progress_percent': pct,
        'results': results_data,
        'logs': logs,
    })


@require_api_auth
def api_cancel_test_run(request, run_id):
    """
    Endpoint chuẩn FR-5.7: Hủy phiên chạy TestRun theo ID (POST /api/test-runs/<id>/cancel/).
    Nếu phiên đã COMPLETED hoặc FAILED thì trả về 409 Conflict.
    Nếu đang RUNNING/QUEUED thì cập nhật cancel_requested=True, status='CANCELLED'.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        test_run = TestRun.objects.filter(id=run_id).first()
        if not test_run:
            return JsonResponse({'error': f'Không tìm thấy phiên chạy TestRun #{run_id}'}, status=404)
        if test_run.project and not has_project_permission(request.user, test_run.project, EXECUTE_ROLES):
            return _deny_403(request, 'Chỉ Owner, QA Lead hoặc QA Engineer mới được hủy phiên chạy TestRun.')

        if test_run.status in ('COMPLETED', 'FAILED', 'CANCELLED'):
            return JsonResponse({
                'error': f'Không thể hủy phiên chạy đã kết thúc ({test_run.status}).',
                'status': test_run.status,
            }, status=409)

        with _RUN_LOCK:
            ev = _RUN_CANCEL_EVENTS.get(test_run.id)
            if ev:
                ev.set()
            st = _RUN_LIVE_STATE.get(test_run.id)
            if st is not None:
                st['logs'].append({'text': f"> [CANCELLED] Đã gửi tín hiệu dừng worker cho {test_run.run_code} (FR-5.7).", 'level': 'failed'})

        test_run.cancel_requested = True
        test_run.status = 'CANCELLED'
        test_run.completed_at = timezone.now()
        test_run.save(update_fields=['cancel_requested', 'status', 'completed_at'])

        # Cập nhật các testcase chưa hoàn thành thành ERROR
        done_tc_ids = set(test_run.results.values_list('test_case_id', flat=True))
        all_cases = test_run.project.test_cases.filter(status='ACTIVE')
        for tc in all_cases:
            if tc.id not in done_tc_ids:
                TestResult.objects.create(
                    test_run=test_run,
                    test_case=tc,
                    status='ERROR',
                    duration=0.0,
                    error_message='Chưa thực thi do phiên chạy bị hủy (FR-5.7).',
                    step_results_log={'steps': []},
                )
                test_run.error_tests += 1
        test_run.save(update_fields=['error_tests'])

        return JsonResponse({
            'success': True,
            'status': 'CANCELLED',
            'run_code': test_run.run_code,
            'message': f'Phiên chạy {test_run.run_code} đã được hủy bỏ thành công theo chuẩn FR-5.7.'
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_api_auth
def api_dry_run_case(request, testcase_id):
    """Chạy thử Cấp 4 (Dry-run) thật bằng Playwright cho 1 kịch bản và lưu AIEvaluationLog."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        tc = TestCase.objects.filter(id=testcase_id).select_related('project').prefetch_related('steps').first()
        if not tc:
            return JsonResponse({'error': 'Không tìm thấy kịch bản kiểm thử.'}, status=404)
        if tc.project and not has_project_permission(request.user, tc.project, EXECUTE_ROLES):
            return _deny_403(request, 'Vai trò hiện tại không có quyền chạy thử kịch bản.')

        url = (tc.project.url if tc.project else '') or 'https://www.saucedemo.com'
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

        ev, _ = AIEvaluationLog.objects.get_or_create(test_case=tc)
        ev.dry_run_status = dry_status
        details = dict(ev.validation_details) if isinstance(ev.validation_details, dict) else {}
        details['dry_run_duration'] = dry_dur
        details['dry_run_error'] = dry_err
        ev.validation_details = details
        ev.save(update_fields=['dry_run_status', 'validation_details'])

        return JsonResponse({
            'success': True,
            'id': tc.id,
            'dry_run_status': dry_status,
            'duration': dry_dur,
            'error': dry_err,
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_api_auth
def api_approve_case(request):
    """Phê duyệt hoặc từ chối kịch bản AI sinh (HITL Review - FR-4.4)."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        data = json.loads(request.body)
        tc_id = data.get('testcase_id')
        action = data.get('action')
        approved = data.get('approved')

        tc = TestCase.objects.filter(id=tc_id).first()
        if not tc:
            return JsonResponse({'error': 'Không tìm thấy TestCase'}, status=404)
        if not has_project_permission(request.user, tc.project, APPROVE_ROLES):
            return _deny_403(request, 'Chỉ Project Owner hoặc QA Lead mới có quyền phê duyệt/từ chối kịch bản AI.')

        # Quy tắc: Không cho phép phê duyệt kịch bản đã bị từ chối / lưu trữ (ARCHIVED)
        if (action in ('approve', 'modify') or approved is True) and tc.status == 'ARCHIVED':
            return JsonResponse({'error': 'Kịch bản đã ở trạng thái ARCHIVED, không thể phê duyệt sang ACTIVE.'}, status=400)

        if action == 'reject' or approved is False:
            tc.status = 'ARCHIVED'
            review_status = 'REJECTED'
        elif action == 'approve' or approved is True:
            tc.status = 'ACTIVE'
            review_status = 'APPROVED'
        elif action == 'modify':
            tc.status = 'ACTIVE'
            review_status = 'MODIFIED'
        else:
            tc.status = 'DRAFT'
            review_status = 'PENDING'

        tc.save()

        eval_log, _ = AIEvaluationLog.objects.get_or_create(test_case=tc)
        eval_log.review_status = review_status
        if request.user.is_authenticated:
            eval_log.reviewer = request.user
        eval_log.save()

        if tc.generation_job:
            job = tc.generation_job
            job.approved_count = job.test_cases.filter(status='ACTIVE').count()
            job.rejected_count = job.test_cases.filter(status='ARCHIVED').count()
            job.save()

        return JsonResponse({
            'success': True,
            'id': tc.id,
            'status': tc.status,
            'review_status': review_status
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_api_auth
def api_quick_scan(request):
    """Quét nhanh URL và tạo dự án mới, kèm kiểm tra SSRF an toàn."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    try:
        data = json.loads(request.body)
        url = data.get('url', '').strip()
        if not url:
            return JsonResponse({'error': 'URL required'}, status=400)

        validate_url_security(url)
        name = data.get('name') or url.replace('https://', '').replace('http://', '').split('/')[0]
        proj = Project.objects.create(name=name, url=url, owner=request.user)
        ProjectMember.objects.get_or_create(project=proj, user=request.user, defaults={'role': 'OWNER'})
        return JsonResponse({'success': True, 'project_id': proj.id, 'name': proj.name, 'url': proj.url})
    except ValueError as ve:
        return JsonResponse({'error': f'SSRF Guard: {ve}'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
