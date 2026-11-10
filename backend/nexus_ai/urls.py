from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 1. Dashboard tổng quan (Screen 05)
    path('', views.dashboard_view, name='dashboard'),
    path('dashboard/', views.dashboard_view, name='dashboard_alias'),
    
    # 2. Danh sách dự án & Quét URL (Screen 09)
    path('projects/', views.projects_view, name='projects'),
    path('projects/<int:project_id>/', views.project_detail_view, name='project_detail'),
    path('projects/<int:project_id>/delete/', views.delete_project_view, name='delete_project'),
    
    # 3. Sinh TestCase bằng AI (Screen 10)
    path('ai-generator/', views.ai_generator_view, name='ai_generator'),
    
    # 4. Kiểm duyệt kịch bản AI (HITL Review) (Screen 11)
    path('ai-review/', views.ai_review_view, name='ai_review'),
    
    # 5. Chi tiết & Thiết kế kịch bản TestStep (Screen 04)
    path('teststep-designer/', views.teststep_designer_view, name='teststep_designer'),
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
    path('api/run-tests/', views.api_run_tests, name='api_run_tests'),
    path('api/cancel-run/', views.api_cancel_run, name='api_cancel_run'),
    path('api/test-runs/<int:run_id>/cancel/', views.api_cancel_test_run, name='api_cancel_test_run'),
    path('api/approve-case/', views.api_approve_case, name='api_approve_case'),
    path('api/quick-scan/', views.api_quick_scan, name='api_quick_scan'),
]

from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

