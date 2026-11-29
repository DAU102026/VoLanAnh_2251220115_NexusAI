from django.contrib import admin
from .models import (
    UserProfile, Project, ProjectMember, TestCase, TestStep,
    TestRun, TestResult, AIGenerationJob, AIEvaluationLog
)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'created_at')
    list_filter = ('role',)

@admin.register(ProjectMember)
class ProjectMemberAdmin(admin.ModelAdmin):
    list_display = ('project', 'user', 'role', 'joined_at')
    list_filter = ('role', 'project')

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'url', 'owner', 'created_at')
    search_fields = ('name', 'url')

@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ('name', 'project', 'status', 'severity', 'priority', 'is_ai_generated')
    list_filter = ('status', 'severity', 'priority', 'is_ai_generated', 'project')
    search_fields = ('name', 'description')

@admin.register(TestStep)
class TestStepAdmin(admin.ModelAdmin):
    list_display = ('test_case', 'step_order', 'action_type', 'target_selector', 'assertion_type')
    list_filter = ('action_type', 'assertion_type')

@admin.register(TestRun)
class TestRunAdmin(admin.ModelAdmin):
    list_display = ('run_code', 'project', 'status', 'total_tests', 'passed_tests', 'failed_tests', 'duration', 'created_at')
    list_filter = ('status', 'trigger_type', 'created_at')
    search_fields = ('run_code',)

@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ('test_run', 'test_case', 'status', 'duration', 'failed_step_number')
    list_filter = ('status',)

@admin.register(AIGenerationJob)
class AIGenerationJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'project', 'status', 'model_name', 'generated_count', 'approved_count', 'rejected_count', 'duration')
    list_filter = ('status', 'model_name')

@admin.register(AIEvaluationLog)
class AIEvaluationLogAdmin(admin.ModelAdmin):
    list_display = ('test_case', 'schema_valid', 'dom_grounded', 'assertion_valid', 'dry_run_status', 'quality_score', 'review_status')
    list_filter = ('review_status', 'dry_run_status')
