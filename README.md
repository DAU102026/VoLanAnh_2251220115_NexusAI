# NexusAI - AI Web Test Automation Platform

NexusAI là nền tảng tự động phân tích, sinh và thực thi Test Case cho ứng dụng Web sử dụng trí tuệ nhân tạo.

Hệ thống được xây dựng để hỗ trợ QA trong quá trình kiểm thử giao diện web: từ việc phát hiện phần tử trên trang, tạo kịch bản kiểm thử, kiểm duyệt kịch bản do AI sinh, đến thực thi và theo dõi kết quả.

---

## 1. GIỚI THIỆU CHUNG

NexusAI kết hợp ba thành phần chính:

1. **DOM Analysis:** Playwright mở website và thu thập các phần tử giao diện có thể tương tác.
2. **AI Test Generation:** Google Gemini phân tích DOM và sinh Test Case theo cấu trúc chuẩn.
3. **Browser Test Execution:** Playwright thực hiện các thao tác kiểm thử và ghi nhận kết quả.

Điểm khác biệt của hệ thống là AI chỉ đóng vai trò đề xuất. Test Case do AI sinh phải được QA kiểm tra và phê duyệt trước khi sử dụng trong quá trình chạy chính thức.

---

## 2. BỐI CẢNH VÀ MỤC TIÊU DỰ ÁN

### 2.1. Bối cảnh

Khi kiểm thử giao diện web thủ công, QA thường phải:

- Tìm các button, input, link và form trên website.
- Viết selector cho từng phần tử.
- Mô tả các bước thao tác.
- Xác định kết quả mong đợi.
- Chạy lại kịch bản sau mỗi lần website thay đổi.
- Ghi nhận lỗi và tổng hợp báo cáo.

Các công việc trên tốn thời gian và dễ xảy ra lỗi khi số lượng màn hình hoặc Test Case tăng.

### 2.2. Mục tiêu

- Tự động phân tích cấu trúc DOM của website.
- Sinh Test Case từ các phần tử giao diện thực tế.
- Hỗ trợ kịch bản kiểm thử nhiều bước.
- Giảm selector không hợp lệ do AI tự suy đoán.
- Cho phép QA kiểm duyệt trước khi chạy.
- Thực thi Test Case trên Chromium bằng Playwright.
- Lưu kết quả Pass/Fail, thời gian và thông tin lỗi.
- Cung cấp Dashboard, lịch sử và báo cáo kiểm thử.
- Kiểm soát URL mục tiêu để giảm rủi ro SSRF.

---

## 3. CÁC TÍNH NĂNG CỐT LÕI

### 3.1. Project Management

- Tạo project kiểm thử.
- Lưu tên, URL và mô tả website.
- Tìm kiếm project theo tên hoặc URL.
- Xem chi tiết project.
- Xem số lượng Test Case và số lần chạy.
- Xóa project.
- Liên kết Test Case với project tương ứng.

### 3.2. DOM Scanning

Playwright quét các phần tử tương tác trên trang:

- Button.
- Input.
- Link.
- Select.
- Textarea.
- Phần tử có role button.

Thông tin được thu thập gồm:

- Tên thẻ HTML.
- Loại phần tử.
- Nội dung hiển thị.
- Placeholder.
- Selector.
- Các thuộc tính hỗ trợ định vị.

Hệ thống giới hạn số lượng phần tử được gửi cho AI nhằm giảm dữ liệu dư thừa trong prompt.

### 3.3. AI Test Case Generation

Google Gemini phân tích danh sách phần tử DOM và sinh Test Case gồm:

- Tên kịch bản.
- Mô tả.
- Selector.
- Hành động.
- Dữ liệu nhập.
- Kết quả mong đợi.
- Mức độ nghiêm trọng.
- Độ ưu tiên.
- Các bước thực hiện.

Mô hình AI sử dụng:

- Google Gemini 2.5 Flash.

Các kịch bản có dữ liệu đăng nhập sử dụng biến giữ chỗ:

    {{username}}
    {{password}}

Thông tin mật khẩu thật không được gửi vào prompt AI.

### 3.4. AI Review

Test Case sau khi sinh được lưu ở trạng thái DRAFT để QA kiểm tra.

QA có thể:

- Xem nội dung Test Case.
- Kiểm tra selector.
- Kiểm tra action và expected result.
- Phê duyệt Test Case.
- Chỉnh sửa Test Case.
- Từ chối Test Case.

Trạng thái xử lý:

    DRAFT
       |
       +--> ACTIVE       Kịch bản được duyệt
       |
       +--> ARCHIVED     Kịch bản bị từ chối

Kịch bản bị từ chối được lưu ở trạng thái ARCHIVED để bảo toàn lịch sử đánh giá, không xóa cứng khỏi hệ thống.

### 3.5. Multi-step Test Design

Một Test Case có thể gồm nhiều Test Step theo đúng thứ tự thực hiện.

Các action được hỗ trợ:

- navigate
- click
- fill
- hover
- select_option
- press_key
- wait_for_selector
- scroll

Các assertion được hỗ trợ:

- assert_visible
- assert_not_visible
- assert_text_equals
- assert_text_contains
- assert_url_contains
- assert_url_equals
- assert_value_equals
- assert_element_count

Assertion chỉ được sử dụng khi cần kiểm tra kết quả. Các bước thao tác như fill, click hoặc scroll không bắt buộc phải có assertion.

### 3.6. Automated Test Execution

Playwright thực hiện Test Case trên trình duyệt Chromium:

- Mở website.
- Chờ phần tử xuất hiện.
- Click phần tử.
- Nhập dữ liệu.
- Di chuyển chuột hoặc cuộn trang.
- Kiểm tra URL, text hoặc trạng thái phần tử.
- Ghi nhận Pass/Fail.
- Lưu thời gian và lỗi nếu có.

### 3.7. Reports and Analytics

Hệ thống cung cấp:

- Dashboard tổng quan.
- Thống kê số lượng project.
- Thống kê Test Case.
- Tỷ lệ Pass/Fail.
- Phân loại theo severity.
- Lịch sử các phiên chạy.
- Danh sách Test Case lỗi.
- Thời gian thực thi.
- Nhật ký kết quả kiểm thử.

### 3.8. Security Controls

- Kiểm tra URL trước khi truy cập.
- Chặn loopback và private IP.
- Chặn địa chỉ metadata.
- Kiểm tra redirect.
- Giới hạn hostname bằng whitelist.
- Không gửi credential thật cho Gemini.
- Tách thông tin cấu hình khỏi source code bằng file .env.

### 3.9. Identity & Access Management (IAM & RBAC)

- Quản lý tài khoản người dùng và trạng thái kích hoạt tài khoản.
- Phân định rõ ràng kiến trúc phân quyền 2 tầng: Tầng Hệ thống (System RBAC) và Tầng Dự án (Project RBAC).
- Quản lý thành viên theo từng dự án độc lập qua bảng liên kết `ProjectMember`, đảm bảo cô lập dữ liệu và bảo mật thông tin giữa các nhóm phát triển.
- Quản lý biến xác thực kiểm thử an toàn (`{{username}}`, `{{password}}`) mã hóa AES-256.
- Giám sát trạng thái hoạt động của các dịch vụ hạ tầng (Redis Broker, Celery Workers, Playwright Engine, Gemini API, CSDL).

---

## 4. LUỒNG HOẠT ĐỘNG

### 4.1. Luồng sinh Test Case

    User nhập URL
          |
          v
    Kiểm tra URL và SSRF
          |
          v
    Playwright mở website
          |
          v
    Quét và rút gọn DOM
          |
          v
    Gửi DOM cho Gemini
          |
          v
    Nhận Test Case JSON
          |
          v
    Lưu Test Case ở trạng thái DRAFT
          |
          v
    QA kiểm duyệt

### 4.2. Luồng thực thi

    QA chọn Test Case đã duyệt
          |
          v
    Playwright mở Chromium
          |
          v
    Thực hiện các Test Step
          |
          v
    Kiểm tra Assertion
          |
          v
    Ghi nhận Pass/Fail
          |
          v
    Lưu lịch sử và báo cáo

---

## 5. HỆ THỐNG PHÂN QUYỀN VÀ KIỂM SOÁT TRUY CẬP (RBAC)

Để đảm bảo tính bảo mật, linh hoạt và tránh sự chồng chéo quyền hạn, NexusAI áp dụng **mô hình phân quyền 2 tầng độc lập (Dual-level RBAC)** tuân thủ đặc tả yêu cầu kỹ thuật (SRS FR-1 và FR-2):

```
                   ┌─────────────────────────────────────────┐
                   │       TẦNG HỆ THỐNG (SYSTEM RBAC)       │
                   │     Quản lý qua UserProfile.role        │
                   └────────────────────┬────────────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    ▼                                       ▼
        ┌───────────────────────┐               ┌───────────────────────┐
        │     Administrator     │               │     Standard User     │
        │ (Quản trị toàn cục)   │               │ (Người dùng chuẩn)    │
        └───────────────────────┘               └───────────┬───────────┘
                                                            │ Tạo dự án & trở thành
                                                            ▼
                   ┌─────────────────────────────────────────┐
                   │        TẦNG DỰ ÁN (PROJECT RBAC)        │
                   │      Quản lý qua ProjectMember.role     │
                   └────────────────────┬────────────────────┘
                                        │
         ┌──────────────┬───────────────┼───────────────┬──────────────┐
         ▼              ▼               ▼               ▼              ▼
   ┌───────────┐  ┌───────────┐   ┌───────────┐   ┌───────────┐  ┌───────────┐
   │   OWNER   │  │  QA LEAD  │   │QA ENGINEER│   │ DEVELOPER │  │  VIEWER   │
   │(Chủ dự án)│  │(Duyệt test│   │ (Tạo/chạy)│   │ (Xem lỗi) │  │ (Xem đọc) │
   └───────────┘  └───────────┘   └───────────┘   └───────────┘  └───────────┘
```

---

### 5.1. Tầng Hệ thống (System-level RBAC)

Được lưu trữ tại bảng `UserProfile` liên kết 1-1 với `auth_user` của Django, gồm **2 vai trò chính**:

- **Administrator (Admin):**
  - Quản trị toàn bộ tài khoản người dùng trong hệ thống (kích hoạt, vô hiệu hóa, gán vai trò).
  - Cấu hình an ninh toàn cục, thiết lập danh sách bảo vệ `SSRF_ALLOWED_HOSTS`.
  - Giám sát trạng thái hạ tầng hệ thống thời gian thực (Redis Broker, Celery Workers, CSDL, Playwright, Gemini API).
  - Có toàn quyền truy cập quản trị trên mọi dự án kiểm thử trong hệ thống.
  - Sử dụng giao diện quản trị IAM (`/iam/`), Cài đặt (`/settings/`) và Django Admin (`/admin/`).

- **Standard User (User):**
  - Người dùng thông thường trong tổ chức được cấp tài khoản để làm việc.
  - Có quyền tạo dự án kiểm thử mới (và tự động trở thành **Project Owner** của dự án vừa tạo).
  - Tham gia vào các dự án kiểm thử khác khi được mời và phân vai trò tương ứng.

---

### 5.2. Tầng Dự án (Project-level RBAC)

Được quản lý thông qua bảng quan hệ `ProjectMember` với khóa ràng buộc `UNIQUE(project_id, user_id)`, đảm bảo một người dùng có thể đảm nhận các vai trò khác nhau ở từng dự án khác nhau. Gồm **5 vai trò chi tiết**:

1. **Project Owner (Chủ sở hữu dự án):**
   - Là người khởi tạo dự án hoặc được chuyển nhượng quyền sở hữu.
   - Toàn quyền cấu hình URL website mục tiêu, thiết lập thông tin đăng nhập kiểm thử `{{username}}`, `{{password}}` (mã hóa AES-256).
   - Quản lý danh sách thành viên dự án: mời thành viên mới, phân bổ hoặc điều chỉnh vai trò, xóa thành viên khỏi dự án.
   - Thực hiện xóa mềm dự án (lưu trữ thùng rác 30 ngày) hoặc khôi phục dự án.

2. **QA Lead (Trưởng nhóm kiểm thử):**
   - Chịu trách nhiệm chính về chất lượng và độ tin cậy của bộ kịch bản kiểm thử.
   - **Toàn quyền kiểm duyệt kịch bản do AI sinh** theo quy trình kiểm định 5 cấp độ: Phê duyệt (Approve - chuyển sang ACTIVE), Sửa kịch bản (Modify), Từ chối (Reject - chuyển sang ARCHIVED), hoặc Phê duyệt hàng loạt.
   - Cấu hình tham số thực thi, quản lý bộ Test Suite và kích hoạt các đợt kiểm thử hồi quy.

3. **QA Engineer (Kỹ sư kiểm thử tự động):**
   - Kích hoạt phân tích DOM website và gửi yêu cầu đến Gemini 2.5 Flash để sinh kịch bản kiểm thử tự động.
   - Thiết kế, chỉnh sửa các Test Step đa bước và gắn các điều kiện kiểm tra (8 loại Assertion).
   - Trực tiếp kích hoạt phiên chạy kiểm thử tự động thời gian thực (`/realtime-runner/`) và có quyền hủy phiên chạy khi cần thiết.

4. **Developer (Lập trình viên / Kỹ sư phần mềm):**
   - Xem danh sách kịch bản kiểm thử và kết quả thực thi của dự án.
   - Tra cứu chi tiết nhật ký thực thi (TestStep Execution Log), snapshot dữ liệu từng bước và ảnh chụp màn hình bằng chứng lỗi Playwright để phục vụ tái hiện lỗi và debug mã nguồn.
   - Không có quyền chỉnh sửa kịch bản kiểm thử hay phê duyệt test case do AI sinh.

5. **Viewer (Khách theo dõi / Stakeholder):**
   - Chỉ có quyền đọc (Read-only): Xem tổng quan Dashboard KPI, danh sách kịch bản và báo cáo tổng hợp.
   - Không có quyền kích hoạt chạy test, không có quyền can thiệp vào kịch bản hay cấu hình dự án.

---

### 5.3. Ma trận Phân quyền Chi tiết (RBAC Permission Matrix)

Bảng đối chiếu quyền hạn chi tiết giữa các vai trò trên toàn bộ các tính năng của hệ thống NexusAI:

| Phân hệ / Thao tác chức năng | Admin (Hệ thống) | User (Hệ thống) | Project Owner | QA Lead | QA Engineer | Developer | Viewer |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Quản trị người dùng & IAM (`/iam/`)** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Cài đặt & Giám sát hạ tầng (`/settings/`)** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Cấu hình SSRF Whitelist** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Tạo dự án kiểm thử mới** | ✅ | ✅ | — | — | — | — | — |
| **Cấu hình URL & Biến mật khẩu test (`{{password}}`)** | ✅ | — | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Mời, xóa & đổi vai trò thành viên dự án** | ✅ | — | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Xóa mềm (30 ngày) & Khôi phục dự án** | ✅ | — | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Quét DOM & Sinh Test Case AI (`/ai-generator/`)** | ✅ | — | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Kiểm duyệt kịch bản AI (`/ai-review/`)** | ✅ | — | ✅ | ✅ (Chính) | ❌ | ❌ | ❌ |
| **Thiết kế TestStep & Assertion (`/teststep-designer/`)** | ✅ | — | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Khởi chạy kiểm thử tự động (`/realtime-runner/`)** | ✅ | — | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Hủy phiên chạy kiểm thử đang diễn ra (Cancel)** | ✅ | — | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Xem Dashboard, Lịch sử & Báo cáo tổng hợp** | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Xem chi tiết TestStep Log & Ảnh chụp màn hình lỗi** | ✅ | — | ✅ | ✅ | ✅ | ✅ | ❌ |

---

## 6. KIẾN TRÚC HỆ THỐNG

NexusAI được tổ chức theo mô hình Django Monolith với các lớp chức năng:

### 6.1. Presentation Layer

- Django Templates.
- HTML5.
- Vanilla JavaScript.
- Tailwind CSS.
- Lucide Icons.
- Chart.js.

Layout dùng chung được định nghĩa trong frontend/templates/base.html.

### 6.2. Application Layer

Django xử lý:

- URL routing.
- Authentication.
- Permission.
- Render giao diện.
- Nhận request từ trình duyệt.
- Trả dữ liệu JSON cho các API.

### 6.3. Automation and AI Layer

Service layer xử lý:

- Kiểm tra an toàn URL.
- Mở Chromium bằng Playwright.
- Thu thập DOM.
- Gọi Google Gemini.
- Phân tích dữ liệu JSON.
- Chạy Test Case.
- Ghi nhận kết quả.

### 6.4. Persistence Layer

Django ORM kết nối MySQL để lưu:

- User.
- UserProfile.
- Project.
- ProjectMember.
- TestCase.
- TestStep.
- AIGenerationJob.
- AIEvaluationLog.
- TestRun.
- TestResult.
- ExecutionHistory.

### 6.5. Sơ đồ tổng quát

    Browser
       |
       v
    Django Templates / JavaScript
       |
       v
    Django Views and API
       |
       +------------------+
       |                  |
       v                  v
    MySQL             Playwright Service
                           |
                           +--> Target Website
                           |
                           +--> Gemini API

---

## 7. TECHNOLOGY STACK

| Thành phần | Công nghệ | Mục đích |
|---|---|---|
| Programming Language | Python 3.12 | Ngôn ngữ phát triển |
| Web Framework | Django 5.1 | Xây dựng Web App và API |
| Database | MySQL 8.0 | Lưu trữ dữ liệu quan hệ |
| ORM | Django ORM | Truy vấn và quản lý database |
| AI Model | Google Gemini 2.5 Flash | Sinh Test Case |
| Browser Automation | Playwright Python | Điều khiển Chromium |
| Frontend | Django Templates, JavaScript | Xây dựng giao diện |
| CSS Framework | Tailwind CSS | Thiết kế giao diện |
| Icons | Lucide Icons | Hiển thị icon |
| Charts | Chart.js | Biểu đồ và thống kê |
| Configuration | python-dotenv | Quản lý biến môi trường |

---

## 8. CẤU TRÚC THƯ MỤC

    NexusAI/
    │
    ├── backend/
    │   ├── core/
    │   │   ├── models.py          # Model dữ liệu nghiệp vụ
    │   │   ├── views.py           # View giao diện và API
    │   │   ├── services.py        # Playwright, Gemini và SSRF
    │   │   ├── admin.py           # Django Admin
    │   │   └── migrations/        # Lịch sử database
    │   ├── nexus_ai/
    │   │   ├── settings.py        # Cấu hình Django và MySQL
    │   │   ├── urls.py            # Định tuyến hệ thống
    │   │   ├── asgi.py            # ASGI entry point
    │   │   └── wsgi.py            # WSGI entry point
    │   ├── manage.py              # Django command line
    │   └── requirements.txt       # Python dependencies
    │
    ├── frontend/
    │   ├── templates/
    │   │   ├── base.html          # Layout dùng chung
    │   │   ├── dashboard.html     # Dashboard
    │   │   ├── projects.html      # Quản lý project
    │   │   ├── ai_generator.html  # Sinh Test Case AI
    │   │   ├── ai_review.html     # Kiểm duyệt AI
    │   │   ├── testcases.html     # Danh sách Test Case
    │   │   ├── realtime_runner.html # Thực thi kiểm thử
    │   │   ├── reports.html       # Báo cáo
    │   │   ├── history.html       # Lịch sử
    │   │   └── analytics.html     # Phân tích
    │   ├── static/                # CSS, icon và hình ảnh
    │   └── media/                 # Screenshot và file kiểm thử
    ├── docs/                      # Tài liệu SRS và HLD
    ├── API_DOCS.md                # Tài liệu API
    ├── .env                       # Cấu hình môi trường
    └── README.md

---

## 9. TESTING WORKFLOW

### 9.1. Tạo Project

1. Mở trang Projects.
2. Chọn tạo project mới.
3. Nhập tên, URL và mô tả.
4. Lưu project.

### 9.2. Sinh Test Case

1. Chọn project.
2. Mở trang AI Generator.
3. Nhập hoặc xác nhận URL.
4. Bắt đầu quét DOM.
5. Chờ Gemini trả về Test Case.
6. Kiểm tra danh sách kịch bản DRAFT.

### 9.3. Kiểm duyệt

1. Mở trang AI Review.
2. Kiểm tra selector và action.
3. Kiểm tra expected result.
4. Approve, Modify hoặc Reject.
5. Chỉ Test Case ACTIVE mới được sử dụng để chạy.

### 9.4. Chạy Test

1. Mở Realtime Runner.
2. Chọn project hoặc Test Case.
3. Bắt đầu phiên chạy.
4. Theo dõi kết quả.
5. Mở báo cáo khi hoàn tất.

---

## 10. CÁC TRANG CHÍNH

| Đường dẫn | Chức năng |
|---|---|
| / | Dashboard |
| /dashboard/ | Dashboard tổng quan |
| /projects/ | Quản lý project |
| /projects/<id>/ | Chi tiết project |
| /ai-generator/ | Quét DOM và sinh Test Case |
| /ai-review/ | Kiểm duyệt Test Case |
| /testcases/ | Danh sách Test Case |
| /teststep-designer/ | Thiết kế Test Step |
| /realtime-runner/ | Thực thi kiểm thử |
| /reports/ | Báo cáo |
| /history/ | Lịch sử chạy |
| /analytics/ | Phân tích thống kê |
| /iam/ | Quản lý người dùng |
| /settings/ | Cài đặt hệ thống |
| /auth/ | Đăng nhập |
| /admin/ | Django Admin |

---

## 11. API ENDPOINTS

| Method | Endpoint | Chức năng |
|---|---|---|
| POST | /api/quick-scan/ | Tạo project nhanh từ URL |
| POST | /api/ai-generate/ | Quét DOM và sinh Test Case |
| POST | /api/approve-case/ | Cập nhật trạng thái kiểm duyệt |
| POST | /api/run-tests/ | Thực thi Test Case |

Ví dụ sinh Test Case:

    POST /api/ai-generate/

    {
      "project_id": 1,
      "url": "https://example.com"
    }

Ví dụ kiểm duyệt:

    POST /api/approve-case/

    {
      "testcase_id": 10,
      "action": "approve"
    }

Ví dụ chạy kiểm thử:

    POST /api/run-tests/

    {
      "url": "https://example.com"
    }

Chi tiết API xem tại [API_DOCS.md](API_DOCS.md).

---

## 12. QUICK START

### 12.1. Requirements

- Python 3.12.
- MySQL 8.0.
- Google Gemini API key.
- Chromium được cài bằng Playwright.

### 12.2. Tạo virtual environment

Windows PowerShell:

    cd D:\ĐATN\NexusAI
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

### 12.3. Cài thư viện

    pip install -r backend\requirements.txt
    playwright install chromium

### 12.4. Tạo MySQL Database

    CREATE DATABASE nexusai
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

    CREATE USER 'nexusai_user'@'localhost'
    IDENTIFIED BY 'your-password';

    GRANT ALL PRIVILEGES ON nexusai.* TO 'nexusai_user'@'localhost';
    FLUSH PRIVILEGES;

### 12.5. Cấu hình môi trường

Hệ thống sử dụng file `.env` để quản lý biến môi trường. Vì lý do bảo mật, file `.env` thật (chứa API key và mật khẩu cơ sở dữ liệu) được đưa vào `.gitignore` và tuyệt đối không lưu trữ trên repository.

Người cài đặt tạo file `.env` tại thư mục gốc dựa trên file mẫu `.env.example`:

```bash
# Trên Windows PowerShell:
Copy-Item .env.example .env

# Trên Linux / macOS:
cp .env.example .env
```

Nội dung cấu hình mẫu trong `.env.example`:

```ini
# Django Secret Key (sinh ngẫu nhiên hoặc dùng lệnh get_random_secret_key)
SECRET_KEY=your-django-secret-key
DEBUG=True

# Cấu hình CSDL MySQL
DB_NAME=nexusai
DB_USER=nexusai_user
DB_PASSWORD=your-password
DB_HOST=127.0.0.1
DB_PORT=3306

# Google Gemini API (dùng mô hình Gemini 2.5 Flash)
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash

# SSRF Whitelist (chặn tuyệt đối loopback localhost/127.0.0.1 theo chuẩn an ninh NFR-8)
SSRF_ALLOWED_HOSTS=saucedemo.com,the-internet.herokuapp.com,demoqa.com
```

### 12.6. Migration

    python backend\manage.py migrate

Tạo tài khoản quản trị:

    python backend\manage.py createsuperuser

### 12.7. Chạy hệ thống

    python backend\manage.py runserver

Ứng dụng:

    http://127.0.0.1:8000/

Django Admin:

    http://127.0.0.1:8000/admin/

---

## 13. SECURITY

NexusAI thực hiện kiểm tra URL trước khi truy cập website:

- Chỉ hỗ trợ HTTP và HTTPS.
- Kiểm tra hostname hợp lệ.
- Chặn loopback IP.
- Chặn private network.
- Chặn link-local và cloud metadata IP.
- Kiểm tra redirect.
- Chỉ cho phép hostname trong SSRF whitelist.
- Credential chỉ được sử dụng qua biến giữ chỗ trong prompt.
- API key và secret key được lưu trong .env.

---

## 14. REPORTS AND TEST ARTIFACTS

Sau mỗi lần chạy, hệ thống lưu thông tin:

- Trạng thái Test Case.
- Thời gian thực thi.
- Nội dung lỗi.
- URL mục tiêu.
- Tổng số Test Case.
- Số lượng Pass/Fail.
- Log thực thi.

Screenshot lỗi và các file kiểm thử được lưu trong thư mục frontend/media/.

---

## 15. TROUBLESHOOTING

### Gemini API không hoạt động

Kiểm tra:

- GEMINI_API_KEY đã được khai báo chưa.
- Tên model có đúng là gemini-2.5-flash không.
- Máy có kết nối Internet không.
- API key còn hạn mức sử dụng không.

### Playwright không mở được trình duyệt

Chạy lại:

    playwright install chromium

### Không kết nối được MySQL

Kiểm tra:

- MySQL service đang chạy.
- DB_NAME, DB_USER và DB_PASSWORD đúng.
- DB_HOST và DB_PORT đúng.
- Database nexusai đã được tạo.

### Selector không tìm thấy phần tử

Website có thể đã thay đổi DOM. Hãy:

1. Quét lại website.
2. Kiểm tra selector trong Test Case.
3. Chỉnh sửa Test Case trước khi chạy.

### URL bị chặn

Kiểm tra hostname có nằm trong SSRF_ALLOWED_HOSTS hay không. Không nên tắt kiểm tra SSRF để chạy một website không xác định.

---

## 16. FUTURE IMPROVEMENTS

- Hoàn thiện xử lý toàn bộ Test Step và Assertion.
- Tách tác vụ Playwright và AI thành background worker.
- Lưu TestRun và TestResult chi tiết cho từng phiên.
- Tự động chụp screenshot khi Test Step thất bại.
- Hỗ trợ xuất báo cáo PDF hoặc Excel.
- Bổ sung kiểm thử tự động cho service và API.
- Hoàn thiện phân quyền theo từng project.
- Đóng gói hệ thống bằng Docker khi triển khai thực tế.

---
