# HƯỚNG DẪN TRẢI NGHIỆM VÀ NGHIỆM THU HỆ THỐNG TRỰC TUYẾN
## ĐỒ ÁN TỐT NGHIỆP: NEXUSAI - AI WEB TEST AUTOMATION PLATFORM

- **Sinh viên thực hiện:** Võ Lan Anh  
- **Mã số sinh viên (MSSV):** 2251220115  
- **Lớp chuyên ngành:** 22CT3  
- **Khoa:** Công Nghệ Thông Tin – Trường Đại học Kiến Trúc Đà Nẵng  
- **Ngày cập nhật:** 28/11/2026  

---

## 1. THÔNG TIN HỆ THỐNG & ĐƯỜNG DẪN TRUY CẬP (PRODUCTION CLOUD)

- **Đường dẫn Web trực tuyến (Live Deployment URL):**  
  👉 **[https://nexusai-ecof.onrender.com/](https://nexusai-ecof.onrender.com/)**
- **Kho mã nguồn GitHub chính thức (Official Repository):**  
  👉 **[https://github.com/DAU102026/VoLanAnh_2251220115_NexusAI.git](https://github.com/DAU102026/VoLanAnh_2251220115_NexusAI.git)** (Nhánh nộp bài: `dev`)
- **Hạ tầng triển khai (Cloud Infrastructure):** Render Cloud Web Service (Linux Container Ubuntu, Singapore Region).
- **Ngăn xếp công nghệ (Technology Stack):**
  - **Backend:** Python 3.12, Django 5.1, Gunicorn WSGI Server (`--workers 1 --threads 8`), WhiteNoise Static Asset Engine, `ThreadPoolExecutor` đa luồng lưu trạng thái & tín hiệu hủy trực tiếp trong CSDL (giới hạn 4 TestRun / 2 AI Job song song, timeout 300s / 180s).
  - **Frontend:** HTML5, Tailwind CSS Modern Glassmorphism, Chart.js, Lucide Icons.
  - **AI Engine:** Tích hợp Google Gemini AI (`gemini-3.5-flash-lite` kèm chuỗi dự phòng `gemini-2.5-flash-lite -> gemini-2.5-flash -> gemini-2.0-flash`) sinh kịch bản kiểm thử tự động E2E.
  - **Automation Core:** Playwright Engine điều phối Chromium Headless Runner.
  - **Cơ sở dữ liệu (Database Engine):** **TiDB Cloud Starter (tương thích MySQL 8.0, kết nối qua `DATABASE_URL` TLS `VERIFY_IDENTITY` trên cổng `4000`)**. Nạp sẵn dữ liệu nền từ `demo_seed.json` (`seed_demo_data`): 5 tài khoản mẫu, 4 dự án hoạt động (1 dự án trong thùng rác) và 18 kịch bản nền `ACTIVE` do người viết (`AIGenerationJob` và `TestRun`/`TestResult` phát sinh khi chạy thật).

> [!IMPORTANT]
> **Xác nhận làm sạch CSDL TiDB Cloud & mốc số liệu thực nghiệm:**  
> - **Đã làm sạch CSDL & nạp lại seed nền chưa:** **Đã làm sạch hoàn toàn** CSDL TiDB Cloud Starter cũ (xóa sạch `3` AI Job, `148` phiên chạy và kết quả cũ) và **đã nạp lại** bộ dữ liệu nền sạch mới (vì `seed_demo_data` tự bỏ qua nếu bảng `auth_user` đã có người dùng).  
> - **Làm bằng cách nào:** Kết nối trực tiếp tới TiDB Cloud Starter qua `DATABASE_URL`, xóa toàn bộ bản ghi ở các bảng dữ liệu theo thứ tự khóa ngoại (`core_testresult`, `core_testrun`, `core_aievaluationlog`, `core_aigenerationjob`, `core_teststep`, `core_testcase`, `core_projectmember`, `core_project`, `core_userprofile`, `auth_user`), sau đó chạy `python backend/manage.py migrate` và `python backend/manage.py seed_demo_data` để nạp lại từ fixture nền sạch `demo_seed.json` (`5` tài khoản, `5` dự án nền, `18` kịch bản `ACTIVE` viết tay; `0` AI Job và `0` TestRun dựng sẵn).  
> - **Thực hiện vào ngày nào:** **Ngày 28/11/2026** (các lượt quét DOM và chạy kiểm thử thật đầu tiên sau khi nạp lại CSDL bắt đầu ghi nhận từ `14:19` ngày `28/11/2026`, giờ Việt Nam `UTC+7`).  
> - **Nguồn số liệu cho chương thực nghiệm:** Chương thực nghiệm **chỉ lấy số liệu từ các `AIGenerationJob`, kịch bản AI (`is_ai_generated=True`), `TestRun` (`#RUN-20261128-000` trở đi) và `TestResult` phát sinh thật trên bản deploy sau thời điểm làm sạch ngày 28/11/2026**; không dùng bất kỳ số liệu nào từ bộ seed cũ trước đó.

> [!NOTE]  
> **Lưu ý về cơ chế Render Free Tier (Spin Down & CSDL Bền Vững):**  
> 1. Máy chủ Render Web Service gói Free sẽ tự động chuyển sang chế độ "ngủ đông" (Spin Down) sau 15 phút không nhận yêu cầu. Khi truy cập lần đầu tiên, hệ thống cần khoảng **30 - 50 giây** để khởi động lại tiến trình web (Cold Start).  
> 2. Dữ liệu nghiệp vụ (Dự án, Kịch bản, Lịch sử TestRun, Trạng thái & Tín hiệu hủy Job) được lưu bền vững hoàn toàn trên **TiDB Cloud Starter (`DATABASE_URL` TLS `VERIFY_IDENTITY`)**, nên toàn bộ dữ liệu CSDL luôn được bảo toàn sau khi máy chủ khởi động lại. Riêng các file **ảnh chụp màn hình lỗi (`frontend/media/`)** mới phát sinh khi chạy Playwright trên Render Free (không gắn Persistent Disk) sẽ bị reset theo container khi máy chủ khởi động lại. Khi web service khởi động lại, hook phục hồi tự động đối soát CSDL để xử lý sạch các phiên `RUNNING` bị gián đoạn giữa chừng.

---

## 2. BẢNG TÀI KHOẢN ĐĂNG NHẬP & PHÂN QUYỀN 2 TẦNG (TWO-TIER RBAC MATRIX)

Hệ thống tuân thủ thiết kế phân quyền 2 tầng độc lập (**Two-Tier Role-Based Access Control**) theo đúng đặc tả SRS và HLD:
- **Tầng 1 - Vai trò Hệ thống (System IAM Role):** Phân định tài khoản cấp hệ thống gồm `Administrator` (Toàn quyền quản trị tài khoản, cấu hình hạ tầng, xóa vĩnh viễn dự án) và `Standard User` (Người dùng tiêu chuẩn, có quyền tạo không gian dự án mới).
- **Tầng 2 - Vai trò Không gian Dự án (Project Workspace Role):** Phân quyền nghiệp vụ kiểm thử bên trong từng dự án gồm 5 vai trò: `Owner`, `QA Lead`, `QA Engineer`, `Developer`, `Viewer`.

Dưới đây là 5 tài khoản mẫu được cấp sẵn tương ứng với ma trận phân quyền 2 tầng để Thầy/Cô nghiệm thu:

| STT | Tên đăng nhập | Mật khẩu dùng thử | Tầng 1: Vai trò Hệ thống (System IAM) | Tầng 2: Vai trò Dự án (Project Role) | Quyền hạn & Phạm vi kiểm thử chi tiết |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **1** | `admin` | `password123` | **Administrator** | **Project Owner** | **Toàn quyền hệ thống & dự án:** Quản trị IAM (`/iam/`), Cài đặt hạ tầng (`/settings/`, `/super-admin/`), Xóa vĩnh viễn dự án trong thùng rác, tạo/xóa kịch bản, chạy test. |
| **2** | `qalead` | `password123` | **Standard User** | **QA Lead** | **Trưởng nhóm QA:** Tạo/sửa dự án, **Toàn quyền phê duyệt kịch bản AI (`DRAFT` -> `ACTIVE`)**, chỉnh sửa kịch bản, phân công tài nguyên kiểm thử. |
| **3** | `qa_engineer` | `password123` | **Standard User** | **QA Engineer** | **Kỹ sư kiểm thử tự động:** Quét cấu trúc DOM, gọi Gemini AI sinh test, biên tập TestStep, kích hoạt phiên chạy (`TestRun`), hủy phiên chạy (`CANCELLED`). |
| **4** | `developer` | `password123` | **Standard User** | **Developer** | **Lập trình viên:** Tra cứu chi tiết lỗi kiểm thử, xem log từng bước thực thi (Failure Traceback), xem và tải ảnh chụp màn hình bằng chứng lỗi (Screenshot). |
| **5** | `viewer` | `password123` | **Standard User** | **Viewer** | **Khách quan sát:** Chỉ xem (Read-only): Bảng điều khiển KPI Dashboard, danh sách kịch bản và báo cáo phân tích; Không có quyền sửa đổi hay kích hoạt chạy test. |

> [!WARNING]  
> **Lưu ý Bảo mật & Kế hoạch Đổi Mật khẩu Sau Buổi Nghiệm thu:**  
> Nhằm tạo điều kiện thuận tiện cho Thầy/Cô đăng nhập kiểm thử trong buổi bảo vệ, 5 tài khoản mẫu dùng mật khẩu tạm `password123`.  
> Do tài khoản `admin` sở hữu quyền Administrator cấp cao nhất (quản trị tài khoản và xóa dự án), **ngay sau buổi chấm đồ án, sinh viên chạy lệnh `python backend/manage.py rotate_demo_passwords` (hoặc thêm `--deactivate`) trên Render Shell để đổi toàn bộ mật khẩu và hủy các phiên đăng nhập đang mở.**

---

## 3. QUY TRÌNH 7 BƯỚC TRẢI NGHIỆM VÀ NGHIỆM THU HỆ THỐNG (TỪ A - Z)

### Bước 1: Đăng nhập hệ thống & Kiểm chứng bảo mật phân quyền (RBAC)
1. Mở trình duyệt và truy cập: **`https://nexusai-ecof.onrender.com/auth/`** (hoặc truy cập trang chủ, hệ thống sẽ tự động chuyển hướng đến màn hình Đăng Nhập).
2. Nhập thông tin tài khoản mẫu:
   - **Tài khoản:** `admin`
   - **Mật khẩu:** `password123`
3. Nhấn **Đăng Nhập** để vào Bảng Điều Khiển Tổng Quan.
4. *Kiểm chứng bảo mật RBAC*: Đăng xuất và đăng nhập lại bằng tài khoản `viewer` (`viewer` / `password123`), sau đó thử gõ trực tiếp URL `https://nexusai-ecof.onrender.com/iam/` hoặc `https://nexusai-ecof.onrender.com/super-admin/` trên thanh địa chỉ. Hệ thống sẽ ngay lập tức chặn lại và hiển thị màn hình cảnh báo **403 Forbidden** chuyên nghiệp.

---

### Bước 2: Khảo sát Bảng Điều Khiển Tổng Quan (Dashboard — Dữ liệu nền Seed & Thực thi thật)
1. Quan sát **5 thẻ chỉ số KPI** đọc trực tiếp từ CSDL (khi mới khởi tạo gồm **5 tài khoản mẫu**, **4 dự án hoạt động**, **18 kịch bản nền `ACTIVE`**; sau khi thực hiện Bước 4–6, các chỉ số `AIGenerationJob`, `TestRun`, tỷ lệ đạt và tỷ lệ duyệt AI sẽ tự cập nhật từ lượt chạy thật).
2. **Biểu đồ trực quan:**
   - **Đường xu hướng tỷ lệ Đạt (10 phiên gần nhất):** Biểu đồ đường (Line Chart) thể hiện sự ổn định chất lượng qua các đợt phát hành.
   - **Kết quả phiên gần nhất:** Biểu đồ Donut thể hiện trực quan tỷ lệ Thành công / Thất bại / Sự cố.
   - **Phân bổ độ nghiêm trọng:** Thống kê kịch bản theo mức độ Critical, High, Medium, Low.
3. **Mascot Robot Công Nghệ:**
   - Mascot Robot hiển thị nổi bật ở góc dưới bên phải màn hình với hiệu ứng trôi nổi mềm mại.
   - Khung làm việc (Workspace) đã được tối ưu dịch sang trái **-3vw**, đảm bảo không bao giờ bị che khuất ngay cả khi trình duyệt thu phóng ở mức **90%** hay **80%**.

---

### Bước 3: Quản lý Dự Án Kiểm Thử & Kiểm nghiệm SSRF Guard
1. Nhấn vào menu **Quản Lý Dự Án** trên thanh Sidebar bên trái (hoặc URL `/projects/`).
2. Xem danh sách **4 dự án đang hoạt động**:
   - `NexusAI Web Demo Nội Bộ` (`http://web-demo-app.internal`)
   - `SauceDemo E-Commerce Core` (`https://www.saucedemo.com`)
   - `The Internet Herokuapp` (`https://the-internet.herokuapp.com`)
   - `DemoQA Automation Practice` (`https://demoqa.com`)
3. Chuyển sang tab **Thùng Rác (1 - Đã xóa mềm)**:
   - Thấy dự án `SauceDemo Mobile Staging (Lưu Trữ Cũ)`.
   - Có thể bấm **Khôi phục** để đưa về trạng thái hoạt động hoặc **Xóa vĩnh viễn** (chỉ cấp quyền cho Super Admin).
4. Thử nghiệm tính năng an toàn **SSRF Guard**:
   - Nhấn nút **+ Tạo Dự Án Mới**.
   - Thử nhập các địa chỉ mạng nội bộ như `http://127.0.0.1`, `http://localhost` hay `http://192.168.1.1`.
   - Hệ thống sẽ tự động phát hiện và chặn lại để bảo đảm an ninh mạng máy chủ.

---

### Bước 4: Quét Cấu Trúc DOM & Sinh Kịch Bản Bằng AI (AI Generator)
1. Nhấn vào menu **Quét DOM & Sinh AI** trên thanh Sidebar (hoặc URL `/ai-generator/`).
2. Chọn Dự án kiểm thử: `SauceDemo E-Commerce Core`.
3. Nhập URL trang web mục tiêu: `https://www.saucedemo.com`.
4. Nhấn nút **Khám Phá & Quét DOM**:
   - Công cụ Playwright tự động phân tích cấu trúc mã nguồn của trang web, bóc tách toàn bộ các phần tử tương tác (Button, Input, Form, Link).
5. Kích hoạt **Sinh Kịch Bản Bằng Google Gemini AI**:
   - Mô hình AI tiếp nhận cấu trúc DOM, tự động thiết kế các Test Case kiểm thử E2E hoàn chỉnh.
   - Mỗi kịch bản bao gồm: Tên kịch bản, Mã Test Case, Hành động (click, fill, verify), Dữ liệu kiểm thử mẫu và Kết quả mong đợi (Expected Results).

---

### Bước 5: Kiểm Duyệt Kịch Bản Kiểm Thử (AI Review & Approval Workflow)
1. Nhấn vào menu **Kiểm Duyệt Kịch Bản** trên thanh Sidebar (hoặc URL `/ai-review/`).
2. **Nguyên tắc thiết kế cốt lõi của đề tài:**
   - Kịch bản do AI sinh ra ban đầu luôn ở trạng thái **DRAFT (Bản Nháp)**.
   - AI đóng vai trò là trợ lý đắc lực đề xuất kịch bản, còn **QA Lead** là người giữ quyền kiểm soát chất lượng cuối cùng.
3. Thao tác kiểm duyệt:
   - Đọc chi tiết từng bước kiểm thử (TestSteps).
   - Nhấn **Phê Duyệt** -> Chuyển kịch bản sang trạng thái `ACTIVE` (sẵn sàng đưa vào hàng đợi thực thi).
   - Hoặc nhấn **Từ Chối** kèm ghi chú lý do để QA Engineer hiệu chỉnh lại.

---

### Bước 6: Thực Thi Kiểm Thử Tự Động Theo Thời Gian Thực (Test Runner)
1. Nhấn vào menu **Thực Thi Kiểm Thử** (hoặc nút **Chạy Test** nổi bật trên thanh Header, URL `/realtime-runner/`).
2. Chọn dự án: `SauceDemo E-Commerce Core`.
3. Chọn các kịch bản kiểm thử cần thực thi hồi quy.
4. Bấm **Khởi Chạy Test**:
   - Hệ thống tự động kích hoạt phiên chạy kiểm thử.
   - Giao diện cung cấp **Thanh tiến trình thời gian thực (Real-time Progress Bar)**, hiển thị chi tiết từng bước đang chạy, thời gian phản hồi (ms) và trạng thái PASS / FAIL.

---

### Bước 7: Tra Cứu Lịch Sử, Báo Cáo Chi Tiết & Phân Tích Chuyên Sâu
1. **Lịch Sử Phiên Chạy (`/history/`):**
   - Tra cứu danh sách các phiên chạy được ghi nhận sau mỗi lần thực thi kiểm thử ở Bước 6.
   - Lọc phiên chạy theo Dự án, Trạng thái (COMPLETED, FAILED, CANCELLED), Người thực thi và Ngày tháng.
2. **Báo Cáo Chi Tiết (`/reports/`):**
   - Bấm vào một phiên chạy bất kỳ để xem biên bản kiểm thử đầy đủ.
   - Thống kê tỷ lệ Pass/Fail, thời lượng chạy.
   - Hiển thị chi tiết từng bước thực thi (Step Execution Table), Selector đã dùng, thông báo lỗi (Error Stacktrace) và **ảnh chụp màn hình (Screenshot)** tại thời điểm xảy ra sự cố.
3. **Báo Cáo Phân Tích (`/analytics/`):**
   - Biểu đồ phân tích độ tin cậy của phần mềm.
   - Thống kê tỷ lệ lỗi hồi quy (Regression Rate) qua các đợt phát hành.

---

## 4. CÁC ĐIỂM SÁNG KỸ THUẬT & TIÊU CHÍ AN TOÀN ĐÃ HIỆN THỰC

1. **Kiến Trúc Phân Lớp & Chuẩn Hóa:**
   - Xây dựng trên nền tảng Django 5.1 hiện đại, phân tách rõ ràng giữa Model, Service, View và Template.
   - Hệ thống kiểm thử tự động toàn diện với **9/9 Test Suites PASSED (100% OK)** kiểm tra đầy đủ RBAC, SSRF Guard, AI Service và Test Execution.
2. **Cơ Chế Bảo Vệ An Toàn Tuyệt Đối (SSRF Protection):**
   - Tích hợp lớp kiểm tra bảo mật `SSRFGuard` tự động phân giải DNS và chặn mọi dải IP Private/Loopback (`127.0.0.1`, `10.0.0.0/8`, `192.168.0.0/16`, `169.254.169.254`), ngăn chặn việc lợi dụng hệ thống để quét mạng nội bộ máy chủ.
3. **Mã Hóa Dữ Liệu An Toàn:**
   - Mật khẩu người dùng được băm an toàn bằng thuật toán chuẩn công nghiệp `PBKDF2 SHA-256`.
   - Thông tin tài khoản đăng nhập website kiểm thử được mã hóa đối xứng bằng thuật toán `AES-256` trước khi lưu vào CSDL.
4. **Trải Nghiệm Người Dùng (Modern Glassmorphism UI):**
   - Giao diện thiết kế theo phong cách Glassmorphism sống động với Tailwind CSS, hiệu ứng bóng mờ cao cấp, tương thích đa kích thước màn hình.
   - Đã tối ưu hóa bố cục giao diện với CSS dịch khung làm việc `-3vw` sang trái, giải quyết triệt để vấn đề che khuất nội dung khi phóng to/thu nhỏ trình duyệt ở mức 90%.

---

## 5. THÔNG TIN LIÊN HỆ & BẢO VỆ ĐỒ ÁN

- **Sinh viên thực hiện:** Võ Lan Anh
- **Mã số sinh viên:** 2251220115
- **Lớp:** 22CT3 – Ngành Công Nghệ Thông Tin
- **Trường:** Đại học Kiến Trúc Đà Nẵng
- **Đường dẫn ứng dụng:** [https://nexusai-ecof.onrender.com/](https://nexusai-ecof.onrender.com/)
