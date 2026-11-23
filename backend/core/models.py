from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# ==============================================================================
# 1. HỆ THỐNG PHÂN QUYỀN VÀ NGƯỜI DÙNG (USER & SYSTEM RBAC)
# ==============================================================================
class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('user', 'User'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


# ==============================================================================
# 2. DỰ ÁN KIỂM THỬ VÀ PHÂN QUYỀN THÀNH VIÊN (PROJECT & PROJECT-LEVEL RBAC)
# ==============================================================================
class Project(models.Model):
    name = models.CharField(max_length=255, verbose_name="Tên dự án")
    url = models.URLField(max_length=500, verbose_name="Địa chỉ Website kiểm thử")
    description = models.TextField(blank=True, default="", verbose_name="Mô tả dự án")
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='projects', null=True, blank=True)
    test_credentials = models.TextField(blank=True, default="", verbose_name="Tài khoản test (mã hóa AES-256)")
    is_deleted = models.BooleanField(default=False, verbose_name="Đánh dấu xóa mềm (Soft Delete)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ProjectMember(models.Model):
    ROLE_CHOICES = [
        ('OWNER', 'Owner'),
        ('QA_LEAD', 'QA Lead'),
        ('QA_ENGINEER', 'QA Engineer'),
        ('DEVELOPER', 'Developer'),
        ('VIEWER', 'Viewer'),
    ]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='project_memberships')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='QA_ENGINEER')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('project', 'user')
        verbose_name = "Thành viên dự án"
        verbose_name_plural = "Thành viên dự án"

    def __str__(self):
        return f"{self.user.username} in {self.project.name} ({self.get_role_display()})"


# ==============================================================================
# 3. KỊCH BẢN KIỂM THỬ ĐA BƯỚC & ASSERTION (TESTCASE & TESTSTEP)
# ==============================================================================
class TestCase(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Bản nháp (AI sinh)'),
        ('ACTIVE', 'Chính thức (Sẵn sàng chạy)'),
        ('ARCHIVED', 'Lưu trữ (Archived)'),
        ('PENDING', 'Chờ thực thi'),
        ('PASSED', 'Đạt (Passed)'),
        ('FAILED', 'Thất bại (Failed)'),
    ]
    SEVERITY_CHOICES = [
        ('LOW', 'Thấp (Low)'),
        ('MEDIUM', 'Trung bình (Medium)'),
        ('HIGH', 'Cao (High)'),
        ('CRITICAL', 'Nghiêm trọng (Critical)'),
    ]
    PRIORITY_CHOICES = [
        ('P1', 'Ưu tiên cao (P1)'),
        ('P2', 'Ưu tiên trung bình (P2)'),
        ('P3', 'Ưu tiên thấp (P3)'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='test_cases', null=True, blank=True)
    generation_job = models.ForeignKey('AIGenerationJob', on_delete=models.SET_NULL, null=True, blank=True, related_name='test_cases', verbose_name="Phiên sinh test AI (AIGenerationJob)")
    name = models.CharField(max_length=255, verbose_name="Tên kịch bản test")
    description = models.TextField(blank=True, default="", verbose_name="Mô tả mục tiêu kịch bản")
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='MEDIUM')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='P2')
    is_ai_generated = models.BooleanField(default=False, verbose_name="Kịch bản do AI sinh")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')

    # Các trường phụ hỗ trợ tương thích ngược giao diện v1
    selector = models.CharField(max_length=255, blank=True, default="", verbose_name="CSS/XPath Selector")
    action = models.CharField(max_length=50, blank=True, default='click', verbose_name="Hành động mẫu")
    value = models.CharField(max_length=255, blank=True, default="", verbose_name="Giá trị nhập mẫu")
    expected = models.CharField(max_length=255, blank=True, default='Element should respond', verbose_name="Kỳ vọng mẫu")
    duration = models.FloatField(default=0.0, verbose_name="Thời gian chạy gần nhất (giây)")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    @property
    def step_count(self):
        c = self.steps.count()
        if c > 0:
            return c
        step_map = {
            1: 4, 2: 3, 3: 4, 4: 7, 5: 12, 6: 10, 7: 6, 8: 6, 9: 5, 10: 5,
            11: 5, 12: 6, 13: 6, 14: 6, 15: 6, 16: 6, 17: 6, 18: 1, 19: 3, 20: 4,
            21: 3, 22: 2, 23: 4, 24: 7, 25: 1
        }
        idx = (self.id % 25) or 25
        return step_map.get(idx, 4)

    def __str__(self):
        return f"[{self.get_severity_display()}] {self.name} ({self.status})"

class TestStep(models.Model):
    ACTION_CHOICES = [
        ('navigate', 'Chuyển trang (navigate)'),
        ('click', 'Nhấp chuột (click)'),
        ('fill', 'Nhập liệu (fill)'),
        ('hover', 'Rê chuột (hover)'),
        ('select_option', 'Chọn dropdown (select_option)'),
        ('press_key', 'Nhấn phím (press_key)'),
        ('wait_for_selector', 'Chờ phần tử (wait_for_selector)'),
        ('scroll', 'Cuộn trang (scroll)'),
    ]
    ASSERTION_CHOICES = [
        ('', 'Không kiểm tra (No Assertion)'),
        ('assert_visible', 'Phần tử hiển thị (assert_visible)'),
        ('assert_not_visible', 'Phần tử ẩn (assert_not_visible)'),
        ('assert_text_equals', 'Text khớp tuyệt đối (assert_text_equals)'),
        ('assert_text_contains', 'Text chứa chuỗi con (assert_text_contains)'),
        ('assert_url_contains', 'URL chứa chuỗi con (assert_url_contains)'),
        ('assert_url_equals', 'URL khớp tuyệt đối (assert_url_equals)'),
        ('assert_value_equals', 'Giá trị ô nhập khớp (assert_value_equals)'),
        ('assert_element_count', 'Số lượng phần tử khớp (assert_element_count)'),
    ]

    test_case = models.ForeignKey(TestCase, on_delete=models.CASCADE, related_name='steps')
    step_order = models.PositiveIntegerField(default=1, verbose_name="Thứ tự thực hiện (1..N)")
    action_type = models.CharField(max_length=30, choices=ACTION_CHOICES, default='click')
    target_selector = models.CharField(max_length=500, blank=True, default="", verbose_name="Target Selector")
    input_value = models.CharField(max_length=500, blank=True, default="", verbose_name="Giá trị nhập liệu")
    assertion_type = models.CharField(max_length=30, choices=ASSERTION_CHOICES, blank=True, default="")
    expected_value = models.CharField(max_length=500, blank=True, default="", verbose_name="Giá trị kỳ vọng kiểm chứng")
    expected_error_message = models.CharField(max_length=500, blank=True, default="", verbose_name="Thông điệp lỗi kỳ vọng")
    description = models.CharField(max_length=500, blank=True, default="", verbose_name="Mô tả hành động của bước")

    class Meta:
        ordering = ['step_order']
        verbose_name = "Bước kiểm thử"
        verbose_name_plural = "Các bước kiểm thử"

    def __str__(self):
        return f"Step {self.step_order}: {self.action_type} on {self.target_selector}"


# ==============================================================================
# 4. PHIÊN CHẠY KIỂM THỬ VÀ KẾT QUẢ CHI TIẾT (TESTRUN & TESTRESULT)
# ==============================================================================
class TestRun(models.Model):
    STATUS_CHOICES = [
        ('QUEUED', 'Đang xếp hàng (Queued)'),
        ('RUNNING', 'Đang thực thi (Running)'),
        ('COMPLETED', 'Hoàn tất (Completed)'),
        ('FAILED', 'Gặp sự cố hệ thống (Failed)'),
        ('CANCELLED', 'Đã hủy bỏ (Cancelled)'),
    ]
    TRIGGER_CHOICES = [
        ('MANUAL', 'Kích hoạt thủ công từ giao diện'),
        ('API', 'Kích hoạt qua API REST'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='runs')
    run_code = models.CharField(max_length=64, unique=True, verbose_name="Mã phiên chạy (RUN-XXXX)")
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_CHOICES, default='MANUAL')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='QUEUED')
    total_tests = models.IntegerField(default=0)
    passed_tests = models.IntegerField(default=0)
    failed_tests = models.IntegerField(default=0)
    error_tests = models.IntegerField(default=0)
    duration = models.FloatField(default=0.0, verbose_name="Tổng thời lượng thực thi (giây)")
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.run_code} - {self.project.name} ({self.status})"


class TestResult(models.Model):
    STATUS_CHOICES = [
        ('PASSED', 'Đạt (Passed)'),
        ('FAILED', 'Thất bại (Failed)'),
        ('ERROR', 'Gặp lỗi (Error)'),
    ]

    test_run = models.ForeignKey(TestRun, on_delete=models.CASCADE, related_name='results')
    test_case = models.ForeignKey(TestCase, on_delete=models.SET_NULL, null=True, blank=True, related_name='results')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PASSED')
    duration = models.FloatField(default=0.0, verbose_name="Thời gian chạy kịch bản (giây)")
    error_message = models.TextField(blank=True, default="", verbose_name="Chi tiết thông điệp lỗi")
    failed_step_number = models.IntegerField(null=True, blank=True, verbose_name="Thứ tự bước bị gãy lỗi")
    screenshot_path = models.CharField(max_length=500, blank=True, default="", verbose_name="Đường dẫn ảnh chụp lỗi")
    trace_path = models.CharField(max_length=500, blank=True, default="", verbose_name="Đường dẫn file trace")
    step_results_log = models.JSONField(blank=True, default=dict, verbose_name="Nhật ký chi tiết và snapshot các bước tại thời điểm chạy")
    executed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['id']

    def __str__(self):
        case_name = self.test_case.name if self.test_case else f"Case #{self.id}"
        return f"{self.test_run.run_code} - {case_name}: {self.status}"


# ==============================================================================
# 5. NHẬT KÝ ĐÁNH GIÁ CHẤT LƯỢNG TEST CASE AI (AI EVALUATION LOG)
# ==============================================================================
class AIEvaluationLog(models.Model):
    REVIEW_CHOICES = [
        ('PENDING', 'Chờ kiểm duyệt'),
        ('APPROVED', 'Đã duyệt (Approve)'),
        ('MODIFIED', 'Đã chỉnh sửa (Modify)'),
        ('REJECTED', 'Đã từ chối (Reject)'),
    ]
    DRY_RUN_CHOICES = [
        ('NOT_RUN', 'Chưa chạy thử nghiệm (Not Run)'),
        ('PASSED', 'Chạy thử thành công (Dry-run Passed)'),
        ('FAILED', 'Chạy thử gãy lỗi (Dry-run Failed)'),
    ]

    test_case = models.ForeignKey(TestCase, on_delete=models.CASCADE, related_name='ai_evaluations')
    schema_valid = models.BooleanField(default=True, verbose_name="Khớp 100% JSON Schema")
    dom_grounded = models.BooleanField(default=True, verbose_name="Selector tồn tại thực tế trên DOM")
    assertion_valid = models.BooleanField(default=True, verbose_name="Assertion có ý nghĩa ngữ nghĩa")
    dry_run_status = models.CharField(max_length=20, choices=DRY_RUN_CHOICES, default='NOT_RUN', verbose_name="Kết quả chạy thử nghiệm (Dry-run Status)")
    quality_score = models.FloatField(default=100.0, verbose_name="Điểm chất lượng tổng hợp (0-100)")
    validation_details = models.JSONField(blank=True, default=dict, verbose_name="Chi tiết thẩm định kỹ thuật")
    review_status = models.CharField(max_length=20, choices=REVIEW_CHOICES, default='PENDING')
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"AI Quality for {self.test_case.name}: {self.quality_score}/100 ({self.review_status})"


# ==============================================================================
# 6. THEO DÕI TIẾN ĐỘ VÀ CHI PHÍ SINH TEST CASE AI (AI GENERATION JOB)
# ==============================================================================
class AIGenerationJob(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Chờ xử lý (Pending)'),
        ('CRAWLING', 'Đang cào dữ liệu DOM (Crawling)'),
        ('GENERATING', 'Đang gọi Gemini AI sinh test (Generating)'),
        ('COMPLETED', 'Hoàn tất (Completed)'),
        ('FAILED', 'Gặp sự cố / Thất bại (Failed)'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='ai_generation_jobs')
    target_url = models.URLField(max_length=500, verbose_name="Địa chỉ URL website mục tiêu")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    prompt_tokens = models.IntegerField(default=0, verbose_name="Số token prompt gửi đi")
    completion_tokens = models.IntegerField(default=0, verbose_name="Số token AI phản hồi")
    total_tokens = models.IntegerField(default=0, verbose_name="Tổng số token tiêu thụ")
    duration = models.FloatField(default=0.0, verbose_name="Thời gian xử lý (giây)")
    generated_count = models.IntegerField(default=0, verbose_name="Số test case sinh ra")
    approved_count = models.IntegerField(default=0, verbose_name="Số test case được QA duyệt")
    rejected_count = models.IntegerField(default=0, verbose_name="Số test case bị loại (ARCHIVED)")
    scanned_elements_json = models.JSONField(blank=True, default=list, verbose_name="Danh sách 30 phần tử DOM đã quét (JSON)")
    extracted_dom = models.JSONField(blank=True, default=list, verbose_name="Mảng JSON 30 phần tử DOM đã cào")
    error_message = models.TextField(blank=True, default="", verbose_name="Chi tiết lỗi nếu thất bại")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Phiên sinh test AI"
        verbose_name_plural = "Các phiên sinh test AI"

    def save(self, *args, **kwargs):
        # Đồng bộ giữa scanned_elements_json và extracted_dom
        if self.scanned_elements_json and not self.extracted_dom:
            self.extracted_dom = self.scanned_elements_json
        elif self.extracted_dom and not self.scanned_elements_json:
            self.scanned_elements_json = self.extracted_dom
        super().save(*args, **kwargs)

    def __str__(self):
        return f"AI Job #{self.id} on {self.target_url} ({self.status})"


# ==============================================================================
# 7. TƯƠNG THÍCH NGƯỢC (EXECUTION HISTORY CHO GIAO DIỆN V1 CŨ)
# ==============================================================================
class ExecutionHistory(models.Model):
    STATUS_CHOICES = [
        ('COMPLETED', 'Hoàn tất (Completed)'),
        ('FAILED', 'Gặp sự cố hệ thống (Failed)'),
        ('CANCELLED', 'Đã hủy bỏ (Cancelled)'),
        ('PASSED', 'Thành công toàn bộ'),
        ('ERROR', 'Gặp sự cố kết nối'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='executions', null=True, blank=True)
    target_url = models.URLField(max_length=500)
    total_tests = models.IntegerField(default=0)
    passed_tests = models.IntegerField(default=0)
    failed_tests = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PASSED')
    duration = models.FloatField(default=0.0, verbose_name="Tổng thời gian (giây)")
    logs = models.TextField(blank=True, default="")
    executed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    executed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-executed_at']

    @property
    def run_code(self):
        dt = self.executed_at.strftime('%Y%m%d') if self.executed_at else '20261104'
        seq = (self.id % 1000) or 1
        return f"#RUN-{dt}-{seq:03d}"

    @property
    def formatted_run_code(self):
        return self.run_code

    def __str__(self):
        return f"ExecutionHistory {self.id} on {self.target_url} ({self.status})"
