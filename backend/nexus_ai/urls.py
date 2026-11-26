from django.contrib import admin
from django.urls import path, re_path
from django.views.static import serve
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 1. Dashboard tổng quan (Screen 05)
    path('', views.dashboard_view, name='dashboard'),
    path('dashboard/', views.dashboard_view, name='dashboard_alias'),
    
    # 2. Danh sách dự án & Quét URL (Screen 09)
    path('projects/', views.projects_view, name='projects'),
    path('projects/<int:project_id>/', views.project_detail_view, name='project_detail'),
    path('projects/<int:project_id>/update/', views.update_project_view, name='update_project'),
    path('projects/<int:project_id>/delete/', views.delete_project_view, name='delete_project'),
    path('projects/<int:project_id>/restore/', views.restore_project_view, name='restore_project'),
    path('projects/<int:project_id>/hard-delete/', views.hard_delete_project_view, name='hard_delete_project'),
    path('projects/<int:project_id>/members/add/', views.add_project_member_view, name='add_project_member'),
    path('projects/<int:project_id>/members/<int:user_id>/', views.update_project_member_role_view, name='update_project_member_role'),
    path('projects/<int:project_id>/members/<int:user_id>/remove/', views.remove_project_member_view, name='remove_project_member'),
    
    # 3. Sinh TestCase bằng AI (Screen 10)
    path('ai-generator/', views.ai_generator_view, name='ai_generator'),
    
    # 4. Kiểm duyệt kịch bản AI (HITL Review) (Screen 11)
    path('ai-review/', views.ai_review_view, name='ai_review'),
    
    # 5. Chi tiết & Thiết kế kịch bản TestStep (Screen 04)
    path('teststep-designer/', views.teststep_designer_view, name='teststep_designer'),
    path('api/testcases/<int:testcase_id>/save/', views.api_save_testcase_steps, name='api_save_testcase_steps'),
    path('api/testcases/<int:testcase_id>/dry-run/', views.api_dry_run_case, name='api_dry_run_case'),
    path('api/testcases/<int:testcase_id>/dry-run/status/', views.api_dry_run_case_status, name='api_dry_run_case_status'),
    path('api/reports/export/', views.export_test_report, name='export_test_report'),
    path('api/health/', views.api_health_check, name='api_health_check'),
    path('testcases/', views.testcases_view, name='testcases'),
    path('testcases/<int:testcase_id>/delete/', views.delete_testcase_view, name='delete_testcase'),
    
    # 6. Thực thi kiểm thử Real-time (Screen 12)
    path('realtime-runner/', views.realtime_runner_view, name='realtime_runner'),
    
    # 7. Báo cáo kiểm thử toàn diện (Screen 06)
    path('reports/', views.reports_view, name='reports'),
    path('history/', views.history_view, name='history'),
    path('analytics/', views.analytics_view, name='analytics'),
    
    # 8. Quản lý tài khoản & phân quyền (IAM / RBAC) (Screen 01)
    path('iam/', views.iam_view, name='iam'),
    
    # 9. Quản trị hệ thống Super Admin & cụm hạ tầng (Screen 02)
    path('super-admin/', views.super_admin_view, name='super_admin'),
    
    # 10. Cài đặt hệ thống & Cấu hình AI/Workers (Screen 03)
    path('settings/', views.settings_view, name='settings'),
    
    # 11. Đăng nhập & Đăng ký (Screen 08)
    path('auth/', views.auth_view, name='auth'),
    path('logout/', views.logout_view, name='logout'),
    
    # RESTful AJAX Endpoints
    path('api/ai-generate/', views.api_ai_generate, name='api_ai_generate'),
    path('api/ai/scan-and-generate/', views.api_ai_generate, name='api_ai_scan_and_generate'),
    path('api/generation-jobs/<int:job_id>/status/', views.api_generation_job_status, name='api_generation_job_status'),
    path('api/generation-jobs/<int:job_id>/cancel/', views.api_cancel_ai_job, name='api_cancel_ai_job'),
    path('api/run-tests/', views.api_run_tests, name='api_run_tests'),
    path('api/test-runs/create/', views.api_run_tests, name='api_create_test_run'),
    path('api/test-runs/<int:run_id>/status/', views.api_test_run_status, name='api_test_run_status'),
    path('api/test-runs/<int:run_id>/cancel/', views.api_cancel_test_run, name='api_cancel_test_run'),
    path('api/approve-case/', views.api_approve_case, name='api_approve_case'),
    path('api/ai/cases/<int:testcase_id>/approve/', views.api_approve_case, name='api_approve_case_rest'),
    path('api/reports/<int:run_id>/export-csv/', views.export_test_report, name='export_test_report_csv'),
    path('api/quick-scan/', views.api_quick_scan, name='api_quick_scan'),
]

from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]

