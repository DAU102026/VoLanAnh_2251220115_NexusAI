# Tài Liệu Đặc Tả API (API Specification) — NexusAI v2.4

**Hệ thống:** NexusAI — Nền tảng tự động hóa kiểm thử Web bằng AI (AI Web Test Automation Platform)  
**Tác giả:** Võ Lan Anh — MSSV: 2251220115 — Lớp: 22CT3  
**Môi trường:** Production (Render Cloud) & Local Development  
**Chuẩn giao tiếp:** RESTful JSON, HTTP/HTTPS  

---

## 1. Cơ Chế Xác Thực & Phân Quyền (Authentication & RBAC)

Hệ thống NexusAI áp dụng mô hình phân quyền **2 Tầng độc lập** (Two-Tier RBAC) theo chuẩn SRS & HLD:

1. **Tầng 1 — Vai trò Hệ thống (System-Level Role)**:
   - `ADMIN`: Quản trị viên toàn hệ thống, toàn quyền truy cập quản lý người dùng (`/iam/`, `/super-admin/`, `/settings/`), tự động có quyền bypass mọi dự án.
   - `USER`: Người dùng tiêu chuẩn, quyền hạn được giới hạn nghiêm ngặt theo vai trò tại từng dự án cụ thể (FR-2.5).

2. **Tầng 2 — Vai trò Dự án (Project-Level Role)**:
   - `OWNER`: Chủ sở hữu dự án, toàn quyền cấu hình URL, tài khoản test mã hóa Fernet (AES-128-CBC + HMAC-SHA256), phân quyền thành viên và xóa dự án.
   - `QA_LEAD`: Trưởng nhóm kiểm thử, quyền duyệt/từ chối kịch bản AI (`APPROVE_ROLES`), kích hoạt và hủy phiên chạy test.
   - `QA_ENGINEER`: Kỹ sư kiểm thử, quyền tạo/sửa kịch bản, kích hoạt chạy test (`EXECUTE_ROLES`), xem báo cáo.
   - `DEVELOPER`: Lập trình viên, quyền xem kịch bản, xem kết quả lỗi và log chi tiết.
   - `VIEWER`: Quyền chỉ đọc (Read-only), xem thống kê tổng quan và báo cáo kiểm thử.

### Yêu Cầu Header
- Mọi request thay đổi dữ liệu (`POST`, `PUT`, `DELETE`) qua Web UI hoặc API đều yêu cầu:
  - Header `X-CSRFToken` hoặc cookie `csrftoken` (bảo vệ chống CSRF).
  - Header `Content-Type: application/json` đối với payload JSON.
- Khi chưa đăng nhập, các API trả về `401 Unauthorized` (`{"error": "Unauthorized"}`).
- Khi không đủ quyền dự án hoặc không phải thành viên dự án (FR-2.5), API trả về `403 Forbidden` (`{"error": "Forbidden"}`).

---

## 2. Danh Sách Endpoint Chi Tiết

### 2.1. Động Cơ Sinh Kịch Bản AI & Quét DOM

#### `POST /api/ai-generate/`
Kích hoạt tiến trình quét DOM và sinh kịch bản kiểm thử E2E thông qua Google Gemini AI (`gemini-3.5-flash-lite`, kèm chuỗi mô hình dự phòng `gemini-flash-lite-latest -> gemini-3.8-flash -> gemini-3.5-flash`), sau đó tự động thẩm định chất lượng 5 Cấp (NFR-9). Thực thi nền qua `ThreadPoolExecutor` (giới hạn 2 AI Job đồng thời, timeout 180s, trạng thái & tín hiệu hủy lưu trong CSDL).

- **Quyền hạn:** `OWNER`, `QA_LEAD`, `QA_ENGINEER`
- **Request Body (JSON):**
  ```json
  {
    "project_id": 35,
    "target_url": "https://www.saucedemo.com",
    "prompt": "Kiểm thử luồng đăng nhập với tài khoản hợp lệ {{username}} và mật khẩu {{password}}",
    "num_cases": 1
  }
  ```
- **Bảo mật:** URL đích được kiểm tra qua `validate_url_security` (chặn toàn bộ IP nội bộ, loopback 127.0.0.1, private ranges, metadata 169.254.169.254).
- **Response 202 Accepted (Background Job):**
  ```json
  {
    "success": true,
    "message": "AI Generation job queued successfully",
    "job_id": 6,
    "status": "QUEUED"
  }
  ```
- **Mã lỗi:**
  - `400 Bad Request`: Thiếu tham số bắt buộc hoặc URL không hợp lệ (SSRF Guard chặn).
  - `403 Forbidden`: Người dùng không có quyền sinh test trong dự án.

---

#### `GET /api/generation-jobs/<id>/status/`
Truy vấn tiến độ thời gian thực của tác vụ sinh kịch bản AI.

- **Quyền hạn:** Mọi thành viên dự án chứa job.
- **Response 200 OK:**
  ```json
  {
    "id": 6,
    "status": "COMPLETED",
    "model_name": "gemini-3.5-flash-lite",
    "target_url": "https://www.saucedemo.com",
    "generated_count": 7,
    "approved_count": 0,
    "rejected_count": 1,
    "created_at": "2026-11-25T08:30:00Z",
    "updated_at": "2026-11-25T08:31:15Z"
  }
  ```
- **Các trạng thái của Job (`status`):**
  - `QUEUED`: Đang chờ ThreadPoolExecutor tiếp nhận.
  - `CRAWLING`: Đang phân tích cấu trúc DOM trang đích bằng Playwright.
  - `GENERATING`: Đang gọi Gemini AI Engine (hoặc mô hình dự phòng) sinh test steps chuẩn Pydantic schema.
  - `COMPLETED`: Đã hoàn tất và lưu các test case DRAFT vào CSDL.
  - `FAILED`: Gặp lỗi trong quá trình xử lý (lỗi mạng, timeout 180s, parse JSON, 429).
  - `CANCELLED`: Người dùng chủ động hủy tác vụ qua nút Hủy.

---

#### `POST /api/generation-jobs/<id>/cancel/`
Hủy bỏ tác vụ quét DOM & sinh kịch bản AI đang chạy (`QUEUED`, `CRAWLING`, `GENERATING`). Tín hiệu hủy được ghi trực tiếp vào cột `cancel_requested` trong CSDL.

- **Quyền hạn:** `OWNER`, `QA_LEAD`, `QA_ENGINEER`
- **Response 200 OK:**
  ```json
  {
    "success": true,
    "job_id": 6,
    "status": "CANCELLED",
    "message": "Đã hủy tác vụ AI Job #6 thành công."
  }
  ```
- **Response 409 Conflict:** Khi job đã ở trạng thái kết thúc (`COMPLETED`, `FAILED`, `CANCELLED`).

---

#### `POST /api/quick-scan/`
Quét nhanh các thành phần tương tác trên trang đích phục vụ thiết lập ban đầu của dự án.

- **Request Body (JSON):**
  ```json
  {
    "url": "https://www.saucedemo.com"
  }
  ```
- **Response 200 OK:**
  ```json
  {
    "success": true,
    "url": "https://www.saucedemo.com",
    "elements_count": 8,
    "elements": [
      {
        "index": 1,
        "tag": "input",
        "type": "text",
        "id": "user-name",
        "name": "user-name",
        "data_test": "username",
        "selector": "[data-test=\"username\"]",
        "placeholder": "Username"
      }
    ]
  }
  ```

---

### 2.2. Kiểm Duyệt Kịch Bản AI (AI Quality Gate)

#### `POST /api/approve-case/`
Phê duyệt hoặc từ chối kịch bản do AI sinh ra. Áp dụng quy tắc toàn vẹn dữ liệu: Khi từ chối, kịch bản chuyển trạng thái `ARCHIVED` (không xóa cứng) và tăng biến đếm `rejected_count` của Job tương ứng (FR-4.6, AC-05).

- **Quyền hạn:** `OWNER`, `QA_LEAD` (`APPROVE_ROLES`)
- **Request Body (JSON):**
  ```json
  {
    "case_id": 173,
    "action": "reject"
  }
  ```
  *(Giá trị `action`: `"approve"` hoặc `"reject"`)*
- **Response 200 OK:**
  ```json
  {
    "success": true,
    "case_id": 173,
    "new_status": "ARCHIVED",
    "review_status": "REJECTED"
  }
  ```
- **Mã lỗi:**
  - `400 Bad Request`: `case_id` hoặc `action` không hợp lệ.
  - `403 Forbidden`: `QA_ENGINEER`, `DEVELOPER`, `VIEWER` không được phép duyệt kịch bản.
  - `404 Not Found`: Kịch bản không tồn tại.

---

### 2.3. Thực Thi Kiểm Thử & Quản Lý Phiên Chạy (Test Execution Engine)

#### `POST /api/run-tests/` (hoặc `POST /api/test-runs/create/`)
Kích hoạt phiên thực thi kiểm thử tự động tuần tự từng kịch bản trong phiên (`FR-5.4`, giới hạn `TEST_CASE_TIMEOUT_SECONDS = 45s` theo `NFR-4`) bằng Playwright Chromium Headless; hỗ trợ chạy đồng thời tối đa 4 `TestRun` khác dự án qua `ThreadPoolExecutor`.

- **Quyền hạn:** `OWNER`, `QA_LEAD`, `QA_ENGINEER` (`EXECUTE_ROLES`)
- **Request Body (JSON):**
  ```json
  {
    "project_id": 35,
    "headless": true,
    "browser_type": "chromium"
  }
  ```
- **Bảo mật:** Hệ thống tự động giải mã thông tin đăng nhập dự án bằng khóa Fernet (AES-128-CBC kèm HMAC-SHA256) để điền vào các placeholder `{{username}}`/`{{password}}`. Tuyệt đối không lưu lộ thông tin này ra log.
- **Response 202 Accepted:**
  ```json
  {
    "success": true,
    "message": "Phiên thực thi đã được kích hoạt thành công",
    "run_id": 149,
    "run_code": "RUN-20261125-001"
  }
  ```

---

#### `GET /api/test-runs/<id>/status/`
Lấy thông tin tiến độ, log chi tiết và trạng thái của một phiên chạy theo thời gian thực (Polled by Realtime Runner UI).

- **Response 200 OK:**
  ```json
  {
    "id": 149,
    "run_code": "RUN-20261125-001",
    "status": "RUNNING",
    "progress_percent": 65,
    "current_step_text": "Đang thực thi Test Step 3/4: click [data-test=\"login-button\"]",
    "passed_count": 12,
    "failed_count": 1,
    "error_count": 0,
    "total_tests": 18,
    "logs": [
      "[14:30:02] Khởi tạo Browser Context cho kịch bản TC-001",
      "[14:30:04] Step 1: Navigate https://www.saucedemo.com - PASSED",
      "[14:30:05] Step 2: Fill standard_user vào [data-test=\"username\"] - PASSED"
    ]
  }
  ```
- **Các trạng thái của TestRun (`status`):**
  - `QUEUED`: Đang chờ ThreadPoolExecutor hoặc phiên cùng dự án chạy xong (`FR-5.8`).
  - `RUNNING`: Đang chạy tuần tự từng kịch bản trong phiên (`FR-5.4`).
  - `COMPLETED`: Hoàn thành toàn bộ kịch bản (kể cả có kịch bản FAILED).
  - `FAILED`: Lỗi hạ tầng thực thi hoặc vượt timeout phiên (`300s`).
  - `CANCELLED`: Người dùng chủ động hủy phiên (`FR-5.7`).

---

#### `POST /api/test-runs/<id>/cancel/`
Hủy bỏ một phiên kiểm thử đang `QUEUED` hoặc `RUNNING`. Nếu phiên còn `QUEUED`, API hủy ngay sang `CANCELLED`; nếu đang `RUNNING`, API chỉ đặt `cancel_requested = True` để worker dừng an toàn, tự ghi `ERROR` cho các kịch bản chưa chạy và chuyển `CANCELLED` (FR-5.7).

- **Quyền hạn:** `OWNER`, `QA_LEAD`, `QA_ENGINEER`
- **Response 200 OK (Hủy thành công khi đang RUNNING hoặc QUEUED):**
  ```json
  {
    "success": true,
    "message": "Yêu cầu hủy phiên RUN-20261125-001 đã được tiếp nhận"
  }
  ```
- **Response 409 Conflict (Khi phiên đã hoàn tất):**
  ```json
  {
    "success": false,
    "error": "Phiên chạy đã hoàn thành hoặc đã kết thúc, không thể hủy."
  }
  ```

---

### 2.4. Báo Cáo & Giám Sát Hệ Thống

#### `GET /api/reports/export/?project_id=<id>`
Xuất toàn bộ kết quả kiểm thử của dự án ra định dạng CSV chuẩn UTF-8 kèm BOM.

- **Headers:** `Content-Disposition: attachment; filename="nexus_ai_report_project_<id>.csv"`
- **Cấu trúc cột:** `Run Code`, `Test Case`, `Severity`, `Status`, `Execution Time (s)`, `Failed Step`, `Error Message`, `Executed At`.

---

#### `GET /api/health/`
Endpoint giám sát trạng thái sức khỏe hạ tầng (Health Check Probe) cho Render Cloud hoặc Docker.

- **Response 200 OK:**
  ```json
  {
    "success": true,
    "database": { "ok": true, "engine": "mysql" },
    "playwright": { "ok": true },
    "gemini": {
      "configured": true,
      "model": "gemini-3.5-flash-lite",
      "fallback_models": [
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.8-flash",
        "gemini-3.5-flash"
      ]
    },
    "worker": {
      "engine": "ThreadPoolExecutor (DB-Backed State & Cancel)",
      "max_concurrent_runs": 4,
      "max_concurrent_ai_jobs": 2,
      "test_run_timeout_seconds": 300,
      "ai_job_timeout_seconds": 180
    },
    "ssrf_whitelist_count": 1
  }
  ```

---

## 3. Mã Lỗi Chuẩn (HTTP Status Codes)

| Mã lỗi | Tên lỗi | Mô tả |
| :--- | :--- | :--- |
| `200` | OK | Xử lý thành công request đồng bộ |
| `202` | Accepted | Request bất đồng bộ đã được tiếp nhận (Background Task) |
| `400` | Bad Request | Dữ liệu gửi lên sai định dạng, thiếu trường hoặc vi phạm SSRF |
| `401` | Unauthorized | Chưa đăng nhập hệ thống |
| `403` | Forbidden | Không có quyền trên dự án hoặc không phải thành viên dự án (FR-2.5) |
| `404` | Not Found | Tài nguyên (Dự án, Test Case, Test Run) không tồn tại |
| `409` | Conflict | Trạng thái tài nguyên xung đột (VD: Hủy một TestRun đã COMPLETED) |
| `500` | Internal Error | Lỗi nội bộ máy chủ |
