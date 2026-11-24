# HƯỚNG DẪN TRẢI NGHIỆM VÀ NGHIỆM THU HỆ THỐNG TRỰC TUYẾN
## ĐỒ ÁN TỐT NGHIỆP: NEXUSAI - AI WEB TEST AUTOMATION PLATFORM

- **Sinh viên thực hiện:** Võ Lan Anh  
- **Mã số sinh viên (MSSV):** 2251220115  
- **Lớp chuyên ngành:** 22CT1  
- **Khoa:** Công Nghệ Thông Tin – Trường Đại học Kiến Trúc Đà Nẵng  
- **Ngày cập nhật:** 24/11/2026  

---

## 1. THÔNG TIN HỆ THỐNG & ĐƯỜNG DẪN TRUY CẬP (PRODUCTION CLOUD)

- **Đường dẫn Web trực tuyến (Live Deployment URL):**  
  👉 **[https://nexusai-ecof.onrender.com/](https://nexusai-ecof.onrender.com/)**
- **Kho mã nguồn GitHub chính thức (Official Repository):**  
  👉 **[https://github.com/DAU102026/VoLanAnh_2251220115_NexusAI.git](https://github.com/DAU102026/VoLanAnh_2251220115_NexusAI.git)** (Nhánh nộp bài: `dev`)
- **Hạ tầng triển khai (Cloud Infrastructure):** Render Cloud Web Service (Linux Container Ubuntu, Singapore Region).
- **Ngăn xếp công nghệ (Technology Stack):**
  - **Backend:** Python 3.12, Django 5.1, Gunicorn WSGI Server, WhiteNoise Static Asset Engine.
  - **Frontend:** HTML5, Tailwind CSS Modern Glassmorphism, Chart.js, Lucide Icons.
  - **AI Engine:** Tích hợp Google Gemini AI sinh kịch bản kiểm thử tự động E2E.
  - **Automation Core:** Playwright Engine điều phối Chromium Headless Runner.
  - **Database:** SQLite3 Production Seed nạp sẵn 4 dự án thực tế, 25 kịch bản kiểm thử, 148 phiên chạy mẫu.

> [!NOTE]  
> **Lưu ý về cơ chế Render Free Tier (Spin Down / Cold Start):**  
> Máy chủ Render gói Free sẽ tự động chuyển sang chế độ "ngủ đông" (Spin Down) sau 15 phút không nhận yêu cầu nhằm tiết kiệm tài nguyên.  
> Khi Thầy/Cô và người dùng truy cập lần đầu tiên sau khi máy chủ nghỉ, hệ thống cần khoảng **30 - 50 giây** để khởi động lại máy chủ (Cold Start). Sau khi trang chủ tải thành công, mọi tác vụ chuyển trang và thao tác tiếp theo sẽ phản hồi siêu tốc và mượt mà.

---

## 2. BẢNG TÀI KHOẢN ĐĂNG NHẬP & PHÂN QUYỀN (RBAC MATRIX)

Hệ thống tích hợp cơ chế Phân Quyền Theo Vai Trò (**Role-Based Access Control - RBAC**) nghiêm ngặt. Dưới đây là 5 tài khoản mẫu tương ứng với 5 vai trò để Thầy/Cô nghiệm thu:

| STT | Vai trò (Role) | Tên đăng nhập | Mật khẩu | Quyền hạn & Phạm vi kiểm thử |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Super Admin** | `admin` | `password123` | **Toàn quyền hệ thống:** Quản trị tài khoản IAM, Cài đặt bảo mật hệ thống, Xóa vĩnh viễn dự án trong thùng rác, Toàn quyền nghiệp vụ. |
| **2** | **QA Lead** | `qalead` | `password123` | **Trưởng nhóm QA:** Tạo/Sửa dự án, **Phê duyệt kịch bản AI (DRAFT -> ACTIVE)**, Phân công kịch bản, Quản lý tài nguyên kiểm thử. |
| **3** | **QA Engineer** | `qa_engineer` | `password123` | **Kỹ sư kiểm thử:** Quét cấu trúc DOM, Kích hoạt AI Gemini sinh kịch bản, Chỉnh sửa TestStep, Thực thi phiên kiểm thử (Test Run). |
| **4** | **Developer** | `developer` | `password123` | **Lập trình viên:** Tra cứu chi tiết lỗi kiểm thử, Xem log từng bước thực thi (Failure Traceback), Tải ảnh chụp màn hình (Screenshot). |
| **5** | **Viewer** | `viewer` | `password123` | **Khách quan sát:** Chỉ xem Bảng điều khiển, Danh sách kịch bản và Báo cáo phân tích; Không có quyền sửa đổi hay kích hoạt chạy test. |

---

## 3. QUY TRÌNH 7 BƯỚC TRẢI NGHIỆM VÀ NGHIỆM THU HỆ THỐNG (TỪ A - Z)

### Bước 1: Đăng nhập hệ thống & Kiểm chứng bảo mật phân quyền (RBAC)
1. Mở trình duyệt và truy cập: **`https://nexusai-ecof.onrender.com/login/`** (hoặc truy cập trang chủ, hệ thống sẽ tự động chuyển hướng đến màn hình Đăng Nhập).
2. Nhập thông tin tài khoản mẫu:
   - **Tài khoản:** `admin`
   - **Mật khẩu:** `password123`
3. Nhấn **Đăng Nhập** để vào Bảng Điều Khiển Tổng Quan.
4. *Kiểm chứng bảo mật RBAC*: Đăng xuất và đăng nhập lại bằng tài khoản `viewer` (`viewer` / `password123`), sau đó thử gõ trực tiếp URL `https://nexusai-ecof.onrender.com/iam/` hoặc `https://nexusai-ecof.onrender.com/super-admin/` trên thanh địa chỉ. Hệ thống sẽ ngay lập tức chặn lại và hiển thị màn hình cảnh báo **403 Forbidden** chuyên nghiệp.

---

### Bước 2: Khảo sát Bảng Điều Khiển Tổng Quan (Dashboard v2.4)
1. Quan sát **5 thẻ chỉ số KPI tổng hợp**:
   - **Tổng số dự án:** `4` dự án mẫu đang hoạt động.
   - **Tổng kịch bản:** `25` kịch bản kiểm thử (18 đã duyệt / 6 bản nháp / 1 từ chối).
   - **Tổng phiên chạy:** `148` phiên thực thi (142 Đạt / 6 Lỗi).
   - **Tỷ lệ đạt TB:** `95.3%` (Phiên gần nhất đạt `94.4%`).
   - **Tỷ lệ duyệt AI:** `72.0%` (18/25 kịch bản đã được QA Lead phê duyệt).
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
3. Chuyển sang tab **Thùng Rác (1 - Xóa mềm 30 ngày)**:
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
1. Nhấn vào menu **Thực Thi Kiểm Thử** (hoặc nút **Chạy Test** nổi bật trên thanh Header, URL `/test-runner/`).
2. Chọn dự án: `SauceDemo E-Commerce Core`.
3. Chọn các kịch bản kiểm thử cần thực thi hồi quy.
4. Bấm **Khởi Chạy Test**:
   - Hệ thống tự động kích hoạt phiên chạy kiểm thử.
   - Giao diện cung cấp **Thanh tiến trình thời gian thực (Real-time Progress Bar)**, hiển thị chi tiết từng bước đang chạy, thời gian phản hồi (ms) và trạng thái PASS / FAIL.

---

### Bước 7: Tra Cứu Lịch Sử, Báo Cáo Chi Tiết & Phân Tích Chuyên Sâu
1. **Lịch Sử Phiên Chạy (`/test-runs/`):**
   - Tra cứu danh sách 148 phiên chạy có sẵn trong cơ sở dữ liệu mẫu.
   - Lọc phiên chạy theo Dự án, Trạng thái (Thành công, Thất bại, Đang chạy), Người thực thi và Ngày tháng.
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
- **Lớp:** 22CT1 – Ngành Công Nghệ Thông Tin
- **Trường:** Đại học Kiến Trúc Đà Nẵng
- **Email:** volananh2k4@gmail.com
- **Đường dẫn ứng dụng:** [https://nexusai-ecof.onrender.com/](https://nexusai-ecof.onrender.com/)
