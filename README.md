# NexusAI - AI Web Test Automation Platform

> 🚀 **Live Production Cloud (Render):** [https://volananh-2251220115-nexusai.onrender.com/](https://volananh-2251220115-nexusai.onrender.com/)  
> 📖 **Tài liệu hướng dẫn nghiệm thu:** [HUONG_DAN_DEPLOY.md](HUONG_DAN_DEPLOY.md)  
> 🎓 **Đồ án tốt nghiệp:** Võ Lan Anh (MSSV: 2251220115 - Lớp: 22CT3 - Trường Đại học Kiến Trúc Đà Nẵng)

> [!IMPORTANT]
> **Kiến trúc Dữ liệu Bền vững & Thực thi Nền trên Render Cloud:**
> - **Cơ sở dữ liệu bền vững duy nhất:** Hệ thống kết nối trực tiếp tới **TiDB Cloud Starter (tương thích MySQL 8.0, TLS `VERIFY_IDENTITY`, cổng `4000`)** thông qua biến môi trường `DATABASE_URL` nhằm bảo toàn 100% dữ liệu ACID sau mỗi lần máy chủ khởi động lại.
> - **Thực thi nền bằng Thread (`ThreadPoolExecutor`):** Các tác vụ quét DOM/sinh AI và chạy Playwright được điều phối qua `ThreadPoolExecutor` (giới hạn luồng đồng thời, có timeout và nút hủy), với toàn bộ trạng thái job, log và tín hiệu hủy lưu trực tiếp trong CSDL.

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

Mô hình AI sử dụng (Ưu tiên chính + Chuỗi dự phòng theo thứ tự):

- **Mô hình chính:** Google Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`).
- **Thứ tự tự động chuyển mô hình dự phòng khi gặp lỗi (404/429/503/504/Timeout):**
  1. `gemini-3.5-flash-lite` (Ưu tiên 1 — Tối ưu tốc độ và chi phí)
  2. `gemini-flash-lite-latest` (Dự phòng 1 — Cân bằng hiệu năng)
  3. `gemini-3.8-flash` (Dự phòng 2 — Suy luận tác vụ phức tạp)
  4. `gemini-3.5-flash` (Dự phòng 3 — Dự phòng cuối cùng)
- Mô hình thực tế sinh kết quả được lưu chính xác vào cột `AIGenerationJob.model_name` để đảm bảo tính trung thực khi đo đạc thực nghiệm.
- Ước tính token: Mỗi request tiêu thụ khoảng 1.300–1.500 tokens input (Prompt + 30 DOM elements) và 800–1.200 tokens output (JSON test cases) -> Tổng khoảng 2.100–2.700 tokens/request.
- Quota & Giới hạn: Hạn mức Free Tier 15 RPM (Requests Per Minute) và 1.500 RPD (Requests Per Day). Hệ thống thiết lập độ trễ (delay) hợp lý khi retry và xác thực đầu ra qua Pydantic Schema.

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

Kịch bản bị từ chối được chuyển sang trạng thái ARCHIVED (Lưu vết, không xóa vật lý CASCADE) để bảo toàn bản ghi đánh giá và không làm sai lệch tỷ lệ chấp thuận AI (approved_count / generated_count).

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
- Quản lý biến xác thực kiểm thử an toàn (`{{username}}`, `{{password}}`) mã hóa đối xứng Fernet (AES-128-CBC + HMAC-SHA256).
- Giám sát trạng thái hoạt động của các dịch vụ hạ tầng (`ThreadPoolExecutor` Workers, Hàng đợi CSDL, Playwright Engine, Gemini API, MySQL 8.0).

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
  - Giám sát trạng thái hạ tầng hệ thống thời gian thực (`ThreadPoolExecutor` Workers, Hàng đợi & Trạng thái CSDL, MySQL 8.0, Playwright, Gemini API).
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
   - Toàn quyền cấu hình URL website mục tiêu, thiết lập thông tin đăng nhập kiểm thử `{{username}}`, `{{password}}` (mã hóa đối xứng Fernet AES-128-CBC + HMAC-SHA256).
   - Quản lý danh sách thành viên dự án: mời thành viên mới, phân bổ hoặc điều chỉnh vai trò, xóa thành viên khỏi dự án.
   - Thực hiện xóa mềm dự án (`is_deleted=True`, chuyển vào Thùng rác) hoặc khôi phục dự án.

2. **QA Lead (Trưởng nhóm kiểm thử):**
   - Chịu trách nhiệm chính về chất lượng và độ tin cậy của bộ kịch bản kiểm thử.
   - **Toàn quyền kiểm duyệt kịch bản do AI sinh** theo quy trình kiểm định 5 cấp độ: Phê duyệt (Approve - chuyển sang ACTIVE), Sửa kịch bản (Modify), Từ chối (Reject - chuyển sang ARCHIVED), hoặc Phê duyệt hàng loạt.
   - Cấu hình tham số thực thi, quản lý bộ Test Suite và kích hoạt các đợt kiểm thử hồi quy.

3. **QA Engineer (Kỹ sư kiểm thử tự động):**
   - Kích hoạt phân tích DOM website và gửi yêu cầu đến Gemini 3.5 Flash-Lite để sinh kịch bản kiểm thử tự động.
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
| **Xóa mềm & Khôi phục dự án** | ✅ | — | ✅ | ❌ | ❌ | ❌ | ❌ |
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
| AI Model | Google Gemini 3.5 Flash-Lite (gemini-3.5-flash-lite) | Sinh Test Case |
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
    ├── .env.example               # Mẫu biến môi trường (không commit .env)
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

Hệ thống cung cấp danh mục API RESTful hoàn chỉnh hỗ trợ tương tác bất đồng bộ và tự động hóa:

| Phương thức | Đường dẫn Endpoint | Tên View / Xử lý | Phân quyền | Chức năng nghiệp vụ |
|:---:|---|---|:---:|---|
| `POST` | `/api/quick-scan/` | `api_quick_scan` | User | Quét nhanh URL và khởi tạo dự án kiểm thử |
| `POST` | `/api/ai-generate/`<br>`/api/ai/scan-and-generate/` | `api_ai_generate` | QA Lead, QA Eng | Quét DOM và gửi yêu cầu sinh Test Case E2E tới Gemini AI (qua `ThreadPoolExecutor`) |
| `GET` | `/api/generation-jobs/<id>/status/` | `api_generation_job_status` | Project Member | AJAX Polling theo dõi trạng thái tiến độ job sinh test từ CSDL |
| `POST` | `/api/generation-jobs/<id>/cancel/` | `api_cancel_ai_job` | QA Lead, QA Eng | Hủy tác vụ quét DOM & sinh kịch bản AI đang chạy (lưu CSDL) |
| `POST` | `/api/approve-case/`<br>`/api/ai/cases/<id>/approve/` | `api_approve_case` | QA Lead, Owner | Kiểm duyệt phê duyệt (Approve: DRAFT -> ACTIVE) hoặc từ chối |
| `POST` | `/api/testcases/<id>/dry-run/` | `api_dry_run_case` | QA Lead, QA Eng | Chạy thử nghiệm Cấp 4 (Dry-run Sandbox) bằng Playwright |
| `POST` | `/api/testcases/<id>/save/` | `api_save_testcase_steps` | QA Lead, QA Eng | Lưu cấu hình chi tiết các bước TestStep và Assertion |
| `POST` | `/api/run-tests/`<br>`/api/test-runs/create/` | `api_run_tests` | QA Lead, QA Eng | Khởi tạo phiên chạy TestRun qua `ThreadPoolExecutor`, điều phối xếp hàng (FR-5.8) |
| `GET` | `/api/test-runs/<id>/status/` | `api_test_run_status` | Project Member | AJAX Polling tiến độ thực thi thời gian thực từ CSDL (0-100%) |
| `POST` | `/api/test-runs/<id>/cancel/` | `api_cancel_test_run` | QA Lead, QA Eng | Hủy phiên chạy đang thực thi (FR-5.7 CANCELLED, trả 409 nếu đã kết thúc) |
| `GET` | `/api/reports/<id>/export-csv/`<br>`/api/reports/export/?run_id=<id>` | `export_test_report` | Project Member | Xuất biên bản báo cáo kết quả kiểm thử sang định dạng CSV (UTF-8 BOM) |
| `GET` | `/api/health/` | `api_health_check` | Public / Admin | Giám sát trạng thái hạ tầng thực tế (DB, ThreadPoolExecutor, Playwright, Gemini) |

Chi tiết tham số Request/Response xem tại [API_DOCS.md](API_DOCS.md).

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

    CREATE DATABASE nexus_ai
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

    CREATE USER 'nexusai_user'@'localhost'
    IDENTIFIED BY 'your-password';

    GRANT ALL PRIVILEGES ON nexus_ai.* TO 'nexusai_user'@'localhost';
    FLUSH PRIVILEGES;

### 12.5. Migration & Khởi tạo Dữ liệu Nền (Seed)

    python backend\manage.py migrate

**Khởi tạo dữ liệu nền (4 dự án hoạt động, 1 dự án lưu trữ thùng rác, 5 tài khoản mẫu và 18 kịch bản nền `ACTIVE` do người viết; `AIGenerationJob` và `TestRun`/`TestResult` được tạo ra khi chạy thật):**

- **Đối với CSDL Cloud (TiDB Cloud Starter — MySQL 8.0 / `DATABASE_URL` trên Render):**
  ```bash
  python backend\manage.py migrate
  python backend\manage.py seed_demo_data
  ```
- **Đối với MySQL 8.0 (CSDL Local / Docker):**
  ```bash
  mysql -u nexusai_user -p nexus_ai < nexus_ai_seed_mysql.sql
  ```

> **Lưu ý quan trọng về thứ tự:** Phải chạy `seed_demo_data` **trước** `createsuperuser` (nếu muốn nạp 5 tài khoản mẫu), vì `seed_demo_data` tự động bỏ qua khi bảng `User` đã có người dùng. Chỉ chạy `python backend\manage.py createsuperuser` nếu bạn muốn tự tạo tài khoản quản trị riêng từ đầu hoặc tạo thêm tài khoản sau khi đã seed.

- **Chạy kiểm thử tự động trên TiDB Cloud Starter (`DATABASE_URL`):**
  ```powershell
  python backend\manage.py test core --verbosity=2
  ```

### 12.6. Chạy hệ thống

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
- Tên model có đúng là gemini-3.5-flash-lite không.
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
- Database nexus_ai đã được tạo.

### Selector không tìm thấy phần tử

Website có thể đã thay đổi DOM. Hãy:

1. Quét lại website.
2. Kiểm tra selector trong Test Case.
3. Chỉnh sửa Test Case trước khi chạy.

### URL bị chặn

Kiểm tra hostname có nằm trong SSRF_ALLOWED_HOSTS hay không. Không nên tắt kiểm tra SSRF để chạy một website không xác định.

---

## 16. FUTURE IMPROVEMENTS

- **Tích hợp CI/CD Webhook:** Hỗ trợ GitHub Actions / GitLab CI Webhook tự động kích hoạt TestRun khi có commit hoặc pull request mới.
- **Mở rộng kiểm thử ứng dụng di động:** Tích hợp Appium và Android Emulator để tự động hóa kiểm thử giao diện Mobile Native App.
- **Kiểm thử hồi quy trực quan (Visual Regression Testing):** Ứng dụng Vision AI so khớp ảnh chụp màn hình theo từng pixel để phát hiện lỗi vỡ layout hoặc lệch màu sắc.
- **Hỗ trợ đa trình duyệt:** Mở rộng từ Chromium sang Firefox và WebKit (Safari engine).
- **Phát hiện Flaky Test bằng Machine Learning:** Phân tích lịch sử phiên chạy để dự báo và cách ly các kịch bản kiểm thử không ổn định.

---
