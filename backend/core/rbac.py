from functools import wraps
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import render
from .models import ProjectMember


APPROVE_ROLES = {'OWNER', 'QA_LEAD'}
EXECUTE_ROLES = {'OWNER', 'QA_LEAD', 'QA_ENGINEER'}
PROJECT_MANAGE_ROLES = {'OWNER', 'QA_LEAD'}
PROJECT_HARD_DELETE_ROLES = {'OWNER'}
PROJECT_READ_ROLES = {'OWNER', 'QA_LEAD', 'QA_ENGINEER', 'DEVELOPER', 'VIEWER'}


def is_system_admin(user):
    """Kiểm tra quyền Quản trị hệ thống tầng 1 (System RBAC: Admin hoặc Superuser)."""
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if getattr(user, 'is_superuser', False):
        return True
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.role == 'admin')


def get_user_accessible_projects(user, include_deleted=False):
    """
    FR-2.5: Lấy danh sách dự án mà người dùng có quyền xem/truy cập dữ liệu.
    - System Admin (Superuser hoặc profile.role == 'admin'): Xem toàn bộ dự án.
    - Người dùng thông thường: Chỉ xem các dự án mà mình là thành viên (ProjectMember.user == user).
    """
    from .models import Project
    if not user or not getattr(user, 'is_authenticated', False):
        return Project.objects.none()

    qs = Project.objects.all() if include_deleted else Project.objects.filter(is_deleted=False)
    if is_system_admin(user):
        return qs
    return qs.filter(members__user=user).distinct()


def get_project_role(user, project):
    """Lấy vai trò tầng 2 của người dùng trong dự án (ProjectMember.role)."""
    if not user or not getattr(user, 'is_authenticated', False):
        return None
    if is_system_admin(user):
        return 'OWNER'
    if not project:
        return None
    if getattr(project, 'owner_id', None) == user.id:
        return 'OWNER'
    member = ProjectMember.objects.filter(project=project, user=user).first()
    return member.role if member else None


def has_project_permission(user, project, allowed_roles):
    """Kiểm tra quyền kết hợp 2 tầng: System Admin hoặc ProjectMember nằm trong allowed_roles."""
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if is_system_admin(user):
        return True
    role = get_project_role(user, project)
    return bool(role and role in allowed_roles)


def require_api_auth(view_func):
    """Decorator bắt buộc đăng nhập cho API REST (trả JSON 401 thay vì redirect HTML)."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Chưa xác thực. Vui lòng đăng nhập.'}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped


def require_system_admin(is_api=False):
    """Decorator giới hạn truy cập cho vai trò System Admin."""
    def _decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                if is_api:
                    return JsonResponse({'error': 'Chưa xác thực.'}, status=401)
                from django.contrib.auth.views import redirect_to_login
                return redirect_to_login(request.get_full_path())
            if not is_system_admin(request.user):
                if is_api:
                    return JsonResponse({'error': 'Chỉ System Admin mới có quyền thực hiện thao tác này.'}, status=403)
                try:
                    return render(request, '403.html', {'active_page': 'error_403'}, status=403)
                except Exception:
                    return HttpResponseForbidden('403 Forbidden: Yêu cầu quyền Quản trị viên hệ thống (Admin).')
            return view_func(request, *args, **kwargs)
        return _wrapped
    return _decorator
