import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib
import os

matplotlib.rcParams['font.sans-serif'] = ['Segoe UI', 'Arial', 'DejaVu Sans']
matplotlib.rcParams['font.family'] = 'sans-serif'
os.makedirs('docs/images', exist_ok=True)

# ==============================================================================
# 1. HÌNH 1: SƠ ĐỒ KIẾN TRÚC PHÂN TẦNG VÀ HỆ THỐNG WORKER NỀN (NEXUSAI)
# ==============================================================================
def generate_architecture_diagram():
    fig, ax = plt.subplots(figsize=(18, 12), dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Canvas background
    fig.patch.set_facecolor('#f8fafc')
    ax.set_facecolor('#f8fafc')

    # -------------------------------------------------------------
    # LAYER 1: PRESENTATION LAYER (y = 86 to 97.5)
    # -------------------------------------------------------------
    p1 = patches.FancyBboxPatch((4, 86), 92, 11.5, boxstyle="round,pad=0.4", ec="#0284c7", fc="#f0f9ff", lw=2)
    ax.add_patch(p1)
    ax.text(6.5, 94.5, "1. TẦNG GIAO DIỆN (PRESENTATION LAYER)", fontsize=10.5, fontweight='bold', color='#0369a1')
    ax.text(6.5, 90.0, 
            "• Django Templates, HTML5 & Tailwind CSS (Giao diện Dark Glassmorphism hiện đại)\n"
            "• Vanilla JavaScript & AJAX Fetch (Tương tác bất đồng bộ không tải lại trang)\n"
            "• Chart.js Dashboard (Trực quan hóa Pass/Fail, Severity) • Real-time Execution Polling Widget (Tiến độ 0% -> 100%)",
            fontsize=8.5, color='#0f172a', va='center', linespacing=1.35)

    # Arrow 1 -> 2 (Downwards)
    ax.annotate('', xy=(50, 75.5), xytext=(50, 86),
                arrowprops=dict(arrowstyle="<->", color="#0284c7", lw=2.2))
    ax.text(50, 80.5, "HTTP REST API / AJAX (Async Polling & Non-blocking Dispatch)", 
            ha='center', va='center', fontsize=8.2, color='#0369a1', fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.3", fc="#ffffff", ec="#0284c7", lw=1))

    # -------------------------------------------------------------
    # LAYER 2: APPLICATION & LOGIC LAYER (y = 60 to 75.5)
    # -------------------------------------------------------------
    p2 = patches.FancyBboxPatch((4, 60), 92, 15.5, boxstyle="round,pad=0.4", ec="#16a34a", fc="#f0fdf4", lw=2)
    ax.add_patch(p2)
    ax.text(6.5, 72.5, "2. TẦNG ĐIỀU PHỐI VÀ NGHIỆP VỤ (DJANGO APPLICATION LAYER)", fontsize=10.5, fontweight='bold', color='#15803d')
    ax.text(6.5, 65.5,
            "• URL Routing (nexus_ai/urls.py, core/urls.py) & View Controllers điều phối luồng\n"
            "• Authentication & Dual RBAC: Phân quyền cấp hệ thống (Admin, User) & cấp dự án (ProjectMember: Owner, QA Lead, Dev...)\n"
            "• Business Services: Quản lý Dự án, TestCase, TestStep tuần tự, khởi tạo phiên chạy TestRun\n"
            "• SSRF Protection Filter (Chặn loopback/private IP, Whitelist web demo, Redirect check) & Pydantic Schema Validator",
            fontsize=8.3, color='#0f172a', va='center', linespacing=1.35)

    # Dispatch arrows from Layer 2
    # Left arrow down to DB-Backed Queue
    ax.annotate('', xy=(26, 52), xytext=(26, 60),
                arrowprops=dict(arrowstyle="->", color="#ea580c", lw=2.2))
    ax.text(26, 56.0, "Đẩy Job bất đồng bộ (<100ms)", 
            ha='center', va='center', fontsize=8.0, color='#c2410c', fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#ea580c", lw=1))

    # Right arrow down to MySQL
    ax.annotate('', xy=(78, 52), xytext=(78, 60),
                arrowprops=dict(arrowstyle="<->", color="#059669", lw=2.2))
    ax.text(78, 56.0, "Django ORM (Read / Write)", 
            ha='center', va='center', fontsize=8.0, color='#059669', fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#059669", lw=1))

    # -------------------------------------------------------------
    # LAYER 3: DB-BACKED TASK QUEUE & STATE (y = 39 to 52, x = 4 to 48)
    # -------------------------------------------------------------
    p3 = patches.FancyBboxPatch((4, 39), 44, 13, boxstyle="round,pad=0.4", ec="#ea580c", fc="#fff7ed", lw=2)
    ax.add_patch(p3)
    ax.text(6.5, 48.5, "3. HÀNG ĐỢI & TRẠNG THÁI CSDL (DB-BACKED QUEUE)", fontsize=9.5, fontweight='bold', color='#c2410c')
    ax.text(6.5, 43.5,
            "• Lưu trạng thái, logs_json & tín hiệu hủy (cancel_requested) vào CSDL\n"
            "• Tự động đối soát phục hồi phiên gián đoạn khi máy chủ khởi động lại\n"
            "• Điều phối 2 luồng nghiệp vụ chính:\n"
            "  - AIGenerationJob (QUEUED/CRAWLING/GENERATING) | TestRun FIFO (FR-5.8)",
            fontsize=7.6, color='#0f172a', va='center', linespacing=1.25)

    # Arrow 3 -> 4 (Worker Consume)
    ax.annotate('', xy=(26, 32), xytext=(26, 39),
                arrowprops=dict(arrowstyle="->", color="#c2410c", lw=2.2))
    ax.text(26, 35.5, "ThreadPoolExecutor nhận Job", 
            ha='center', va='center', fontsize=8.0, color='#c2410c', fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#c2410c", lw=1))

    # -------------------------------------------------------------
    # LAYER 4: BACKGROUND WORKER ENGINE (y = 15 to 32, x = 4 to 48)
    # -------------------------------------------------------------
    p4 = patches.FancyBboxPatch((4, 15), 44, 17, boxstyle="round,pad=0.4", ec="#7c3aed", fc="#faf5ff", lw=2)
    ax.add_patch(p4)
    ax.text(6.5, 29.0, "4. WORKER NỀN ĐA LUỒNG (THREADPOOLEXECUTOR ENGINE)", fontsize=9.0, fontweight='bold', color='#6d28d9')
    ax.text(6.5, 21.5,
            "• Bounded ThreadPoolExecutor (Max 4 TestRun / 2 AI Job, Timeout 300s/180s)\n"
            "• Playwright Headless Chromium Engine (Context cô lập + Polling hủy DB)\n"
            "• Thực thi tuần tự TestStep, kiểm tra Assertion, chụp Screenshot lỗi\n"
            "• AI Pipeline: gemini-3.5-flash-lite + Fallback Chain & Retry 2 lần Pydantic\n"
            "• Thẩm định 5 cấp độ (Schema, DOM Grounding, Assertion, Dry-run)",
            fontsize=7.3, color='#0f172a', va='center', linespacing=1.25)

    # -------------------------------------------------------------
    # LAYER 5: PERSISTENCE & STORAGE (y = 15 to 52, x = 58 to 96)
    # -------------------------------------------------------------
    p5 = patches.FancyBboxPatch((58, 15), 38, 37, boxstyle="round,pad=0.4", ec="#059669", fc="#ecfdf5", lw=2)
    ax.add_patch(p5)
    ax.text(60.5, 49.0, "5. TẦNG DỮ LIỆU BỀN VỮNG (PERSISTENT STORAGE)", fontsize=9.3, fontweight='bold', color='#047857')
    ax.text(60.5, 32.5,
            "• TiDB Cloud Starter (MySQL 8.0 Compatible, TLS VERIFY_IDENTITY):\n"
            "  - User, UserProfile (Tài khoản & System RBAC: Admin, User)\n"
            "  - Project (kèm test_credentials mã hóa Fernet AES-256, is_deleted)\n"
            "  - ProjectMember (Phân quyền dự án: Owner, QA Lead, Dev...)\n"
            "  - TestCase, TestStep (Kịch bản đa bước & 8 loại Assertion)\n"
            "  - AIGenerationJob (Trạng thái, cancel_requested, model_name, token)\n"
            "  - TestRun (running_tests, cancel_requested, logs_json, duration)\n"
            "  - TestResult (Chi tiết ca test, snapshot các bước thực thi)\n"
            "  - AIEvaluationLog (Nhật ký thẩm định AI, reviewer_id)\n\n"
            "• Media & Export Storage:\n"
            "  - Failure Screenshots & Báo cáo CSV chuẩn UTF-8 BOM",
            fontsize=7.4, color='#0f172a', va='center', linespacing=1.25)

    # Bidirectional Connecting Arrows between Layer 4 (Worker) and Layer 5 (Storage)
    # Arrow 1: Worker reads TestCase / TestStep from MySQL (Requested by GVHD!)
    ax.annotate('', xy=(48, 26), xytext=(58, 26),
                arrowprops=dict(arrowstyle="->", color="#059669", lw=2.0))
    ax.text(53, 28.2, "Đọc TestCase &\nTestStep từ CSDL", 
            ha='center', va='center', fontsize=7.2, color='#047857', fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#059669", lw=0.9))

    # Arrow 2: Worker writes TestResult & Screenshots into MySQL
    ax.annotate('', xy=(58, 19), xytext=(48, 19),
                arrowprops=dict(arrowstyle="->", color="#7c3aed", lw=2.0))
    ax.text(53, 16.5, "Ghi TestResult,\nJob & Screenshot", 
            ha='center', va='center', fontsize=7.2, color='#6d28d9', fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#7c3aed", lw=0.9))

    # -------------------------------------------------------------
    # LAYER 6: HỆ THỐNG BÊN NGOÀI (EXTERNAL SERVICES) (y = 1 to 10.5)
    # -------------------------------------------------------------
    # Box 6A: Google Gemini 3.5 Flash-Lite API (x = 4 to 48)
    p6a = patches.FancyBboxPatch((4, 1), 44, 9.5, boxstyle="round,pad=0.35", ec="#dc2626", fc="#fef2f2", lw=1.8, ls="--")
    ax.add_patch(p6a)
    ax.text(6.5, 7.8, "HỆ THỐNG BÊN NGOÀI: GOOGLE GEMINI 3.5 FLASH-LITE + FALLBACK", fontsize=8.4, fontweight='bold', color='#b91c1c')
    ax.text(6.5, 4.2, 
            "• Chuỗi tự chuyển lỗi: 3.5-flash-lite -> 2.5-flash-lite -> 2.5-flash -> 2.0-flash\n"
            "• Tiếp nhận prompt DOM rút gọn, suy luận và phản hồi mảng JSON Test Case",
            fontsize=7.4, color='#0f172a', va='center', linespacing=1.2)

    # Box 6B: Target Websites (x = 52 to 96)
    p6b = patches.FancyBboxPatch((52, 1), 44, 9.5, boxstyle="round,pad=0.35", ec="#d97706", fc="#fffbeb", lw=1.8, ls="--")
    ax.add_patch(p6b)
    ax.text(54.5, 7.8, "HỆ THỐNG BÊN NGOÀI: WEBSITE KIỂM THỬ MỤC TIÊU", fontsize=8.8, fontweight='bold', color='#b45309')
    ax.text(54.5, 4.2, 
            "• NexusAI Web Demo nội bộ (Được cấu hình Whitelist an toàn)\n"
            "• Website kiểm thử chuẩn: SauceDemo, The-Internet Herokuapp, DemoQA",
            fontsize=7.4, color='#0f172a', va='center', linespacing=1.2)

    # Arrows between Worker and External Systems
    # Worker <-> Gemini API
    ax.annotate('', xy=(20, 10.5), xytext=(20, 15),
                arrowprops=dict(arrowstyle="<->", color="#b91c1c", lw=2.0))
    ax.text(20, 12.8, "Gửi DOM Prompt / Nhận JSON Test Case", ha='center', va='center',
            fontsize=6.8, color="#b91c1c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#b91c1c", lw=0.8))

    # Worker <-> Target Website
    ax.annotate('', xy=(68, 10.5), xytext=(48, 15),
                arrowprops=dict(arrowstyle="<->", color="#b45309", lw=2.0))
    ax.text(60, 12.8, "Playwright cào DOM & Thực thi hành động", ha='center', va='center',
            fontsize=6.8, color="#b45309", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#b45309", lw=0.8))

    plt.tight_layout()
    plt.savefig('docs/images/architecture_diagram.png', bbox_inches='tight', dpi=220)
    plt.close()
    print("Successfully updated docs/images/architecture_diagram.png")


# ==============================================================================
# 2. HÌNH 2: SƠ ĐỒ THỰC THỂ QUAN HỆ CƠ SỞ DỮ LIỆU (ERD - NEXUSAI)
# ==============================================================================
def generate_erd_diagram():
    fig, ax = plt.subplots(figsize=(16.5, 12), dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(-3, 98)
    ax.axis('off')

    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    # Helper function to draw an entity card with safe header and interior padding
    def draw_entity(x, y, w, h, title, fields, border_color='#0284c7', header_bg='#1e40af', body_bg='#eff6ff', font_size=7.2, line_spacing=1.22):
        card = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3", ec=border_color, fc=body_bg, lw=1.6)
        ax.add_patch(card)
        header_h = 3.4
        header_bar = patches.Rectangle((x, y + h - header_h), w, header_h, ec=border_color, fc=header_bg, lw=1.6)
        ax.add_patch(header_bar)
        ax.text(x + w/2, y + h - header_h/2, title, ha='center', va='center', fontsize=9.0, fontweight='bold', color='#ffffff')
        # Use Segoe UI / sans-serif with proper Vietnamese support and generous bottom padding
        ax.text(x + 1.2, y + h - header_h - 1.0, fields, ha='left', va='top', fontsize=font_size, color='#1e293b', linespacing=line_spacing)

    # -------------------------------------------------------------
    # PERFECT 3x3 ORTHOGONAL GRID
    # Column 1: x = 3 to 29 (w = 26)
    # Column 2: x = 37 to 63 (w = 26)
    # Column 3: x = 71 to 97 (w = 26)
    # -------------------------------------------------------------

    # ROW 1 (TOP, y = 68 to 94):
    # 1. UserProfile (Col 1, top, y = 76 to 94)
    draw_entity(3, 76, 26, 18, "UserProfile",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• user_id (FK -> User.id, 1:1, CASCADE)\n"
                "• role (VARCHAR: admin | user)\n"
                "• created_at (DATETIME)",
                "#0284c7", "#1e40af", "#eff6ff", font_size=7.4)

    # 2. User (Col 2, top, y = 74 to 94)
    draw_entity(37, 74, 26, 20, "User (auth_user)",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• username (VARCHAR 150, UNIQUE)\n"
                "• email (VARCHAR 254)\n"
                "• password (VARCHAR 128, HASH)\n"
                "• is_active (BOOLEAN)\n"
                "• date_joined (DATETIME)",
                "#0284c7", "#1e40af", "#eff6ff", font_size=7.4)

    # 3. AIGenerationJob (Col 3, top, y = 68 to 95)
    draw_entity(71, 68, 26, 27, "AIGenerationJob",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• project_id (FK -> Project.id)\n"
                "• target_url (VARCHAR 500, URL cào)\n"
                "• status (QUEUED | CRAWLING | GENERATING\n"
                "          | COMPLETED | FAILED | CANCELLED)\n"
                "• cancel_requested (BOOL) | model_name\n"
                "• prompt_tokens, completion_tokens (INT)\n"
                "• duration (FLOAT, thời gian sinh)\n"
                "• generated_count, approved_count (INT)\n"
                "• rejected_count (INT, từ chối)\n"
                "• scanned_elements_json (JSON, <=30 DOM)\n"
                "• created_by_id (FK -> User.id)\n"
                "• created_at, updated_at (DATETIME)",
                "#b91c1c", "#991b1b", "#fef2f2", font_size=6.5)

    # Arrow: User -> UserProfile (1:1) - Pure Horizontal Left in Row 1!
    ax.annotate('', xy=(29, 85), xytext=(37, 85),
                arrowprops=dict(arrowstyle="->", color="#1e40af", lw=1.8))
    ax.text(33, 87.5, "1:1 (profile)", ha='center', va='center', fontsize=7.6, color="#1e40af", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#1e40af", lw=0.9))

    # Arrow: User -> AIGenerationJob (1:N triggers) - Pure Horizontal Right in Row 1!
    ax.annotate('', xy=(71, 85), xytext=(63, 85),
                arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.8))
    ax.text(67, 87.5, "1:N (runs)", ha='center', va='center', fontsize=7.6, color="#b91c1c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#b91c1c", lw=0.9))

    # ROW 2 (MIDDLE, y = 40 to 65):
    # 4. ProjectMember (Col 1, middle, y = 40 to 65)
    draw_entity(3, 40, 26, 25, "ProjectMember",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• project_id (FK -> Project.id)\n"
                "• user_id (FK -> User.id)\n"
                "• role (VARCHAR: OWNER | QA_LEAD |\n"
                "        QA_ENGINEER | DEV | VIEWER)\n"
                "• joined_at (DATETIME)\n"
                "[CONSTRAINT: UNIQUE(project, user)]",
                "#0d9488", "#0f766e", "#f0fdfa", font_size=7.2)

    # 5. Project (Col 2, middle, y = 40 to 65)
    draw_entity(37, 40, 26, 25, "Project",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• name (VARCHAR 255, Tên dự án)\n"
                "• url (VARCHAR 500, Target Website)\n"
                "• description (TEXT, Mô tả dự án)\n"
                "• owner_id (FK -> User.id)\n"
                "• test_credentials (TEXT, mã hóa AES)\n"
                "• tc_seq_counter (INT, Bộ đếm TC)\n"
                "• is_deleted (BOOL, Soft Delete)\n"
                "• created_at, updated_at (DATETIME)",
                "#0d9488", "#0f766e", "#f0fdfa", font_size=6.9)

    # 6. TestRun (Col 3, middle, y = 40 to 65)
    draw_entity(71, 40, 26, 25, "TestRun",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• project_id (FK -> Project.id)\n"
                "• run_code (VARCHAR 64, UNIQUE)\n"
                "• trigger_type (MANUAL | API)\n"
                "• status (QUEUED | RUNNING |\n"
                "          COMPLETED | FAILED | CANCELLED)\n"
                "• total_tests, passed, failed, error_tests\n"
                "• running_tests (INT) | cancel_requested (BOOL)\n"
                "• duration (FLOAT) | triggered_by_id (FK)\n"
                "• started_at, completed_at (DATETIME)",
                "#ea580c", "#c2410c", "#fff7ed", font_size=6.7)

    # Arrow: User -> Project (1:N owns) - Pure Vertical Down in Col 2!
    ax.annotate('', xy=(50, 65), xytext=(50, 74),
                arrowprops=dict(arrowstyle="->", color="#1e40af", lw=1.8))
    ax.text(50, 69.5, "1:N (owns)", ha='center', va='center', fontsize=7.6, color="#1e40af", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#1e40af", lw=0.9))

    # Arrow: User -> ProjectMember (1:N member) - Diagonal through clear margin
    ax.annotate('', xy=(24, 65), xytext=(37, 76),
                arrowprops=dict(arrowstyle="->", color="#0d9488", lw=1.8))
    ax.text(29, 72, "1:N (member)", ha='center', va='center', fontsize=7.6, color="#0d9488", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#0d9488", lw=0.9))

    # Arrow: Project -> ProjectMember (1:N) - Pure Horizontal Left!
    ax.annotate('', xy=(29, 52.5), xytext=(37, 52.5),
                arrowprops=dict(arrowstyle="->", color="#0d9488", lw=1.8))
    ax.text(33, 55.0, "1:N", ha='center', va='center', fontsize=7.6, color="#0d9488", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#0d9488", lw=0.9))

    # Arrow: Project -> TestRun (1:N executes) - Pure Horizontal Right!
    ax.annotate('', xy=(71, 52.5), xytext=(63, 52.5),
                arrowprops=dict(arrowstyle="->", color="#ea580c", lw=1.8))
    ax.text(67, 55.0, "1:N (executes)", ha='center', va='center', fontsize=7.6, color="#ea580c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#ea580c", lw=0.9))

    # Arrow: Project -> AIGenerationJob (1:N jobs) - Up to Col 3!
    ax.plot([63, 67, 67, 71], [60, 60, 74, 74], color="#b91c1c", lw=1.6)
    ax.annotate('', xy=(71, 74), xytext=(69, 74),
                arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.6))
    ax.text(67, 67, "1:N (jobs)", ha='center', va='center', fontsize=7.2, color="#b91c1c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#b91c1c", lw=0.8))

    # Arrow: User -> TestRun (1:N triggered_by) - Down to TestRun!
    ax.plot([63, 69, 69, 71], [76, 76, 62, 62], color="#ea580c", lw=1.5)
    ax.annotate('', xy=(71, 62), xytext=(69.5, 62),
                arrowprops=dict(arrowstyle="->", color="#ea580c", lw=1.5))
    ax.text(69, 71, "1:N (runs)", ha='center', va='center', fontsize=7.0, color="#ea580c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#ea580c", lw=0.7))

    # Arrow: User -> AIEvaluationLog (1:N reviewer_id) - Down left corridor!
    ax.plot([37, 32.5, 32.5, 37], [76, 76, 9, 9], color="#475569", lw=1.4, ls="--")
    ax.annotate('', xy=(37, 9), xytext=(34.5, 9),
                arrowprops=dict(arrowstyle="->", color="#475569", lw=1.4))
    ax.text(32.5, 42, "1:N (reviews)", ha='center', va='center', fontsize=7.0, color="#475569", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#475569", lw=0.7))

    # ROW 3 (BOTTOM, y = 2 to 35):
    # 7. TestStep (Col 1, bottom, y = 2 to 34)
    draw_entity(3, 2, 26, 32, "TestStep",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• test_case_id (FK -> TestCase.id)\n"
                "• step_order (INT, Thứ tự 1..N)\n"
                "• action_type (navigate, fill, click,\n"
                "  hover, select_option, press_key,\n"
                "  wait_for_selector, scroll)\n"
                "• target_selector (VARCHAR 255)\n"
                "• input_value (TEXT, {{username}}...)\n"
                "• assertion_type (nullable, 8 types)\n"
                "• expected_value (TEXT, nullable)\n"
                "• expected_error_message (TEXT)\n"
                "• description (VARCHAR 255)",
                "#7c3aed", "#6d28d9", "#faf5ff", font_size=6.8)

    # 8. TestCase (Col 2, upper bottom, y = 19.5 to 35, h = 15.5)
    draw_entity(37, 19.5, 26, 15.5, "TestCase",
                "• id (PK, INT) | project_id (FK -> Project.id)\n"
                "• project_seq (INT) | code (VARCHAR, 'TC-001')\n"
                "• generation_job_id (FK -> AIGenJob.id)\n"
                "• name (VARCHAR 255, Tên kịch bản)\n"
                "• severity (CRITICAL|HIGH|MED|LOW)\n"
                "• priority (P1|P2|P3) | is_ai_generated (BOOL)\n"
                "• status (DRAFT | ACTIVE | ARCHIVED)\n"
                "• created_at (DATETIME)",
                "#7c3aed", "#6d28d9", "#faf5ff", font_size=6.5)

    # 9. TestResult (Col 3, bottom, y = 2 to 34)
    draw_entity(71, 2, 26, 32, "TestResult",
                "• id (PK, INT, AUTO_INCREMENT)\n"
                "• test_run_id (FK -> TestRun.id)\n"
                "• test_case_id (FK -> TestCase.id)\n"
                "• status (PASSED | FAILED | ERROR)\n"
                "• duration (FLOAT, thời gian chạy)\n"
                "• error_message (TEXT, chi tiết lỗi)\n"
                "• failed_step_number (INT)\n"
                "• screenshot_path (VARCHAR 500)\n"
                "• trace_path (VARCHAR 500, trace file)\n"
                "• step_results_log (JSON snapshot)\n"
                "• executed_at (DATETIME)",
                "#ea580c", "#c2410c", "#fff7ed", font_size=6.8)

    # 10. AIEvaluationLog (Col 2, lower bottom, y = 2 to 16.5, h = 14.5, generous padding!)
    draw_entity(37, 2, 26, 14.5, "AIEvaluationLog",
                "• id (PK, INT) | test_case_id (FK -> TestCase.id)\n"
                "• schema_valid, dom_grounded, assertion_valid (BOOL)\n"
                "• dry_run_status (NOT_RUN | PASSED | FAILED)\n"
                "• quality_score (FLOAT 0..100) | review_status\n"
                "• reviewer_id (FK -> User.id) | created_at",
                "#475569", "#334155", "#f1f5f9", font_size=6.6)

    # Arrow: Project -> TestCase (1:N contains) - Pure Vertical Down in Col 2!
    ax.annotate('', xy=(50, 35), xytext=(50, 40),
                arrowprops=dict(arrowstyle="->", color="#7c3aed", lw=1.8))
    ax.text(50, 37.5, "1:N (contains)", ha='center', va='center', fontsize=7.6, color="#7c3aed", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#7c3aed", lw=0.9))

    # Arrow: AIGenerationJob -> TestCase (1:N generates)
    ax.plot([71, 65, 65, 63], [71, 71, 27, 27], color="#991b1b", lw=1.4, ls=":")
    ax.annotate('', xy=(63, 27), xytext=(64.5, 27),
                arrowprops=dict(arrowstyle="->", color="#991b1b", lw=1.4))
    ax.text(65, 49, "1:N (job_id)", ha='center', va='center', fontsize=6.8, color="#991b1b", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#991b1b", lw=0.7))

    # Arrow: TestCase -> TestStep (1:N steps) - Pure Horizontal Left from Col 2 to Col 1! ZERO CROSSING!
    ax.annotate('', xy=(29, 26), xytext=(37, 26),
                arrowprops=dict(arrowstyle="->", color="#7c3aed", lw=1.8))
    ax.text(33, 28.5, "1:N steps", ha='center', va='center', fontsize=7.6, color="#7c3aed", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#7c3aed", lw=0.9))

    # Arrow: TestCase -> TestResult (1:N results) - Pure Horizontal Right from Col 2 to Col 3! ZERO CROSSING!
    ax.annotate('', xy=(71, 26), xytext=(63, 26),
                arrowprops=dict(arrowstyle="->", color="#ea580c", lw=1.8, ls="--"))
    ax.text(67, 28.5, "1:N (results)", ha='center', va='center', fontsize=7.6, color="#ea580c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#ea580c", lw=0.9))

    # Arrow: TestRun -> TestResult (1:N details) - Pure Vertical Down in Col 3! ZERO CROSSING!
    ax.annotate('', xy=(84, 34), xytext=(84, 40),
                arrowprops=dict(arrowstyle="->", color="#ea580c", lw=1.8))
    ax.text(84, 37.0, "1:N (details)", ha='center', va='center', fontsize=7.6, color="#ea580c", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#ea580c", lw=0.9))

    # Arrow: TestCase -> AIEvaluationLog (1:N eval) - Pure Vertical Down in Col 2! ZERO CROSSING!
    ax.annotate('', xy=(50, 16.5), xytext=(50, 19.5),
                arrowprops=dict(arrowstyle="->", color="#475569", lw=1.5))
    ax.text(50, 18.0, "1:N (eval)", ha='center', va='center', fontsize=7.0, color="#475569", fontweight='bold',
            bbox=dict(boxstyle="round,pad=0.15", fc="#ffffff", ec="#475569", lw=0.7))

    plt.tight_layout()
    plt.savefig('docs/images/erd_diagram.png', bbox_inches='tight', pad_inches=0.25, dpi=220)
    plt.close()
    print("Successfully updated docs/images/erd_diagram.png")


# ==============================================================================
# 3. HÌNH 4: KHUNG ĐÁNH GIÁ CHẤT LƯỢNG TEST CASE DO AI SINH (AI TEST QUALITY)
# ==============================================================================
def generate_ai_evaluation_diagram():
    fig, ax = plt.subplots(figsize=(14, 9), dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 95)
    ax.axis('off')

    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    # Levels definition (y_pos is bottom of box, h=17.5)
    levels = [
        ("CẤP ĐỘ 1: TÍNH HỢP LỆ CÚ PHÁP (SYNTACTIC & SCHEMA VALIDITY)",
         "• Kiểm tra cấu trúc JSON phản hồi từ Gemini 3.5 Flash-Lite API theo Schema chuẩn hóa (Pydantic / jsonschema)\n"
         "• Bắt buộc chứa các trường: title (tên kịch bản), severity, priority, mảng steps\n"
         "• Mỗi step gồm: step_order (1..N), action_type hợp lệ (8 loại), target_selector; assertion_type cho phép để trống\n"
         "• Cơ chế xử lý: Thử lại tối đa 2 lần kèm feedback lỗi để AI tự sửa; nếu vẫn sai mới từ chối và ghi log",
         "#0284c7", "#0284c7", "#f0f9ff", 72),
        
        ("CẤP ĐỘ 2: ĐỘ BÁM SÁT DOM THỰC TẾ (DOM GROUNDING & SELECTOR VALIDITY)",
         "• Quy tắc Level 2: Toàn bộ Selector trên URL ban đầu phải thực sự tồn tại trên mảng 30 phần tử DOM đã cào\n"
         "• Quy định trang sau: Các bước sau hành động navigate hoặc click submit được xem là bối cảnh trang mới, kiểm tra bằng text/URL\n"
         "• Thang điểm ưu tiên tính bền vững của Selector: data-testid / data-cy (100đ) > id (90đ) > name (80đ) > text/role (70đ) > class (50đ)\n"
         "• Giảm thiểu tối đa hiện tượng ảo giác (Hallucination) khi mô hình ngôn ngữ tự bịa ra selector không có thật",
         "#16a34a", "#15803d", "#f0fdf4", 49),
        
        ("CẤP ĐỘ 3: GIÁ TRỊ KIỂM CHỨNG & ASSERTION (ASSERTION QUALITY & DENSITY)",
         "• Bắt buộc mỗi TestCase phải chứa ít nhất 1 bước kiểm chứng (Assertion Step) có ý nghĩa nghiệp vụ rõ ràng\n"
         "• Hỗ trợ 8 loại Assertion kiểm chứng chuẩn; các bước thuần thao tác (fill, click) không bắt buộc assertion thừa\n"
         "• Loại bỏ triệt để các assertion rỗng (assert True, kiểm tra điều kiện hiển nhiên không mang giá trị test)\n"
         "• Cơ chế xử lý: Đánh giá mật độ Assertion Density; kịch bản không có bước kiểm chứng sẽ bị trừ điểm chất lượng",
         "#ca8a04", "#a16207", "#fefce8", 26),
        
        ("CẤP ĐỘ 4 & 5: DRY-RUN KHẢ THI VÀ PHÊ DUYỆT CHUYÊN GIA (HITL REVIEW)",
         "• Cấp độ 4 - Headless Dry-run: Worker chạy thử nghiệm kịch bản trong môi trường sandbox; ghi nhận trường dry_run_status\n"
         "• Cấp độ 5 - Human-in-the-Loop: Kịch bản đạt chuẩn lưu DRAFT; QA Lead bấm Duyệt (Approve), Sửa (Modify) hoặc Từ chối (Reject)\n"
         "• Bảo toàn dữ liệu Rejection: Kịch bản bị từ chối chuyển sang ARCHIVED (không xóa cứng) để bảo vệ toàn vẹn AIEvaluationLog\n"
         "• Lưu vết bản ghi AIEvaluationLog và thống kê chỉ số QA Acceptance Rate (%) chính xác 100% trên Dashboard",
         "#7c3aed", "#6d28d9", "#faf5ff", 3)
    ]

    card_h = 17.5
    for title, desc, border, header_bg, bg, y in levels:
        # Outer Card
        p = patches.FancyBboxPatch((4, y), 92, card_h, boxstyle="round,pad=0.4", ec=border, fc=bg, lw=1.8)
        ax.add_patch(p)
        
        # Header banner inside the card
        header_h = 3.6
        header_rect = patches.Rectangle((4, y + card_h - header_h), 92, header_h, ec=border, fc=header_bg, lw=1.6)
        ax.add_patch(header_rect)
        
        # Header text
        ax.text(6.5, y + card_h - header_h/2, title, ha='left', va='center', fontsize=9.2, fontweight='bold', color='#ffffff')
        
        # Description text starts BELOW the header bar with va='top'
        ax.text(6.5, y + card_h - header_h - 1.2, desc, ha='left', va='top', fontsize=8.2, color='#1e293b', linespacing=1.32)

    # Connecting arrows between cards (Clean, centered in gap with white pill badges)
    arrow_data = [
        (72, "100% Khớp JSON Schema"),
        (49, "Selector tồn tại thực tế trên DOM"),
        (26, "Có Assertion kiểm chứng hợp lệ")
    ]
    for y_top_box_bottom, label in arrow_data:
        ax.annotate('', xy=(50, y_top_box_bottom - 5.5), xytext=(50, y_top_box_bottom),
                    arrowprops=dict(arrowstyle="->", color="#475569", lw=2.0))
        ax.text(50, y_top_box_bottom - 2.75, label, 
                ha='center', va='center', fontsize=7.8, color="#334155", fontweight='bold',
                bbox=dict(boxstyle="round,pad=0.25", fc="#ffffff", ec="#94a3b8", lw=0.9))

    plt.tight_layout()
    plt.savefig('docs/images/ai_evaluation_framework.png', bbox_inches='tight', dpi=220)
    plt.close()
    print("Successfully updated docs/images/ai_evaluation_framework.png")


# ==============================================================================
# 4. HÌNH 4: SƠ ĐỒ TUẦN TỰ XỬ LÝ VÀ CÁC NHÁNH LỖI (SEQUENCE DIAGRAMS)
# ==============================================================================
def generate_sequence_diagrams():
    """Vẽ 2 sơ đồ tuần tự chuẩn UML: Luồng 1 (Quét DOM & Sinh AI kèm nhánh lỗi/Retry) và Luồng 2 (Chạy TestRun bất đồng bộ, đồng thời & Hủy phiên)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 11.5), dpi=220)
    fig.patch.set_facecolor('#ffffff')

    def setup_seq_ax(ax, title, lifelines):
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.axis('off')
        ax.set_facecolor('#ffffff')
        ax.text(50, 97.5, title, ha='center', va='center', fontsize=10.5, fontweight='bold', color='#1e3a8a')
        xs = [10 + i * (80 / (len(lifelines) - 1)) for i in range(len(lifelines))]
        for x, (name, bg, ec) in zip(xs, lifelines):
            box = patches.FancyBboxPatch((x - 7.5, 90), 15, 5.2, boxstyle="round,pad=0.25", ec=ec, fc=bg, lw=1.4)
            ax.add_patch(box)
            ax.text(x, 92.6, name, ha='center', va='center', fontsize=7.6, fontweight='bold', color='#0f172a')
            ax.plot([x, x], [3, 90], color='#94a3b8', lw=1.1, ls='--', zorder=1)
        return xs

    def draw_msg(ax, x1, x2, y, text, color='#1e40af', ls='-', label_offset=1.3, bold=False):
        ax.annotate('', xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.4, linestyle=ls), zorder=3)
        xm = (x1 + x2) / 2
        ax.text(xm, y + label_offset, text, ha='center', va='bottom', fontsize=6.9,
                fontweight='bold' if bold else 'normal', color=color,
                bbox=dict(boxstyle='round,pad=0.12', fc='#ffffff', ec='none', alpha=0.92), zorder=4)

    def draw_alt_box(ax, x, y, w, h, badge, border_color, fill_color):
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.2', ec=border_color, fc=fill_color, lw=1.3, ls='--', zorder=2)
        ax.add_patch(rect)
        ax.text(x + 1.0, y + h - 0.8, badge, ha='left', va='top', fontsize=6.8, fontweight='bold',
                color='#ffffff', bbox=dict(boxstyle='round,pad=0.18', fc=border_color, ec='none'), zorder=4)

    # ------------------------------------------------------------------
    # TRÁI: LUỒNG 1 — QUÉT DOM & SINH TEST AI (KÈM NHÁNH LỖI & RETRY)
    # ------------------------------------------------------------------
    l1 = [
        ("QA / Browser", "#eff6ff", "#1d4ed8"),
        ("Django API", "#f0fdf4", "#15803d"),
        ("ThreadPool (2)", "#fff7ed", "#c2410c"),
        ("Playwright", "#faf5ff", "#7c3aed"),
        ("Gemini 3.5+FB", "#fef2f2", "#b91c1c"),
        ("MySQL 8.0", "#f8fafc", "#334155"),
    ]
    xs1 = setup_seq_ax(ax1, "LUỒNG 1: QUÉT DOM & SINH TEST AI (THREADPOOL + FALLBACK MODEL + HỦY)", l1)
    u, dj, cel, pw, ai, db = xs1

    draw_msg(ax1, u, dj, 86, "1. POST /api/ai-generate/ (url, project_id, async=true)")
    draw_msg(ax1, dj, dj, 82, "2. Kiểm tra SSRF Whitelist (settings.py/.env)", color='#0f766e')

    # Alt 1: SSRF Error
    draw_alt_box(ax1, 4, 73.0, 42, 6.8, "ALT 1: LỖI SSRF / IP NỘI BỘ NGOÀI WHITELIST", "#dc2626", "#fef2f2")
    draw_msg(ax1, dj, u, 74.6, "HTTP 400 Bad Request (Chặn truy cập, dừng luồng)", color='#b91c1c', ls='--', bold=True)

    draw_msg(ax1, dj, db, 69.0, "3. Tạo AIGenerationJob (QUEUED, cancel_requested=False)", color='#334155')
    draw_msg(ax1, dj, cel, 65.0, "4. Submit execute_ai_generation_task -> ThreadPool (timeout 180s)", color='#c2410c')
    draw_msg(ax1, dj, u, 61.0, "HTTP 202 Accepted (job_id)", color='#15803d', ls='--')
    draw_msg(ax1, cel, db, 57.0, "5. Kiểm tra cancel_requested DB -> status = CRAWLING", color='#334155')
    draw_msg(ax1, cel, pw, 53.0, "6. Cào DOM (<=30 phần tử) + kiểm tra Redirect", color='#7c3aed')
    draw_msg(ax1, pw, cel, 49.0, "Trả mảng DOM (scanned_elements_json)", color='#7c3aed', ls='--')
    draw_msg(ax1, cel, db, 45.0, "7. Lưu scanned_elements_json | status = GENERATING", color='#334155')
    draw_msg(ax1, cel, ai, 41.0, "8. Gọi gemini-3.5-flash-lite ({{username}}/{{password}}), timeout 35s", color='#b91c1c', bold=True)

    # Alt 2: Schema Retry & Model Fallback
    draw_alt_box(ax1, 29, 28.5, 67, 10.5, "ALT 2: RETRY PYDANTIC (2 LẦN) & FALLBACK MÔ HÌNH THEO THỨ TỰ", "#d97706", "#fffbeb")
    draw_msg(ax1, ai, cel, 33.8, "JSON sai Schema hoặc 429/404/503 -> Retry hoặc chuyển model dự phòng", color='#b45309', ls='--')
    draw_msg(ax1, cel, ai, 29.8, "Thứ tự: 3.5-flash-lite -> 2.5-flash-lite -> 2.5-flash -> 2.0-flash", color='#b45309', bold=True)

    # Alt 3: Cancel / Timeout / Fail
    draw_alt_box(ax1, 29, 17.5, 67, 9.8, "ALT 3: HỦY (POST /cancel/) / TIMEOUT >180s / HẾT MÔ HÌNH DỰ PHÒNG", "#dc2626", "#fef2f2")
    draw_msg(ax1, ai, cel, 22.3, "cancel_requested=True trong DB / TimeoutError / 429 toàn chuỗi", color='#b91c1c', ls='--')
    draw_msg(ax1, cel, db, 18.6, "Cập nhật AIGenerationJob -> CANCELLED hoặc FAILED + error_message", color='#b91c1c', bold=True)

    draw_msg(ax1, cel, cel, 14.0, "9. Thẩm định 5 cấp (Cấp 1 Schema, Cấp 2 DOM, Cấp 3 Assertion)", color='#0f766e', bold=True)
    draw_msg(ax1, cel, db, 10.0, "10. Lưu TestCase (DRAFT), model_name thực tế & Job COMPLETED", color='#15803d', bold=True)
    draw_msg(ax1, u, dj, 6.0, "11. Polling /api/generation-jobs/<id>/status/ -> Hiện DRAFT duyệt HITL", color='#1e40af', ls='--')

    # ------------------------------------------------------------------
    # PHẢI: LUỒNG 2 — CHẠY TEST BẤT ĐỒNG BỘ, ĐỒNG THỜI & HỦY PHIÊN
    # ------------------------------------------------------------------
    l2 = [
        ("QA / Browser", "#eff6ff", "#1d4ed8"),
        ("Django API", "#f0fdf4", "#15803d"),
        ("ThreadPool (<=4)", "#fff7ed", "#c2410c"),
        ("Playwright", "#faf5ff", "#7c3aed"),
        ("MySQL 8.0", "#f8fafc", "#334155"),
    ]
    xs2 = setup_seq_ax(ax2, "LUỒNG 2: THỰC THI TESTRUN BẰNG THREADPOOL, ĐỒNG THỜI & HỦY TRONG CSDL", l2)
    u2, dj2, cel2, pw2, db2 = xs2

    draw_msg(ax2, u2, dj2, 86, "1. POST /api/test-runs/create/ (project_id)")
    draw_msg(ax2, dj2, db2, 81.5, "2. Kiểm tra TestCase ACTIVE (>0) & phiên đang chạy cùng dự án", color='#0f766e', bold=True)
    draw_msg(ax2, dj2, db2, 77.0, "3. Tạo TestRun (status = QUEUED, cancel_requested=False)", color='#334155')
    draw_msg(ax2, dj2, cel2, 72.5, "4. Submit execute_test_run_task -> ThreadPool (Max 4 luồng, 300s)", color='#c2410c', bold=True)
    draw_msg(ax2, dj2, u2, 68.0, "HTTP 202 Accepted (<200ms, run_id)", color='#15803d', ls='--')

    # Alt Concurrent
    draw_alt_box(ax2, 26, 57.5, 70, 8.5, "NGHIỆP VỤ CHẠY ĐỒNG THỜI (FR-5.8)", "#0284c7", "#f0f9ff")
    draw_msg(ax2, cel2, cel2, 60.0, "Cùng dự án -> Xếp hàng FIFO (QUEUED DB) | Khác dự án -> Song song (<=4 Thread)", color='#0369a1', bold=True)

    draw_msg(ax2, cel2, db2, 53.5, "5. Worker nhận job -> TestRun = RUNNING, đọc TestStep", color='#334155')
    draw_msg(ax2, cel2, pw2, 49.0, "6. Mở BrowserContext cô lập, kiểm tra SSRF & timeout 10s/bước", color='#7c3aed')

    # Alt Step Error
    draw_alt_box(ax2, 46, 36.5, 51, 10.5, "ALT 1: TESTSTEP LỖI / TIMEOUT 10s (NFR-3)", "#d97706", "#fffbeb")
    draw_msg(ax2, pw2, cel2, 42.5, "AssertionError / TimeoutError", color='#b45309', ls='--')
    draw_msg(ax2, cel2, db2, 38.5, "Chụp screenshot_path -> Ghi TestResult FAILED vào CSDL", color='#b45309', bold=True)

    # Alt Infra Error
    draw_alt_box(ax2, 46, 26.0, 51, 8.8, "ALT 2: LỖI HẠ TẦNG / TIMEOUT PHIÊN > 300s (NFR-5)", "#dc2626", "#fef2f2")
    draw_msg(ax2, cel2, db2, 28.5, "Cập nhật TestRun -> FAILED trong CSDL (kể cả khi restart)", color='#b91c1c', bold=True)

    # Alt Cancel FR-5.7
    draw_alt_box(ax2, 4, 13.0, 93, 11.2, "ALT 3: NGƯỜI DÙNG HỦY PHIÊN CHẠY (FR-5.7 - TÍN HIỆU LƯU CSDL)", "#7c3aed", "#faf5ff")
    draw_msg(ax2, u2, dj2, 19.5, "POST /api/test-runs/<id>/cancel/ (409 nếu đã kết thúc)", color='#6d28d9', bold=True)
    draw_msg(ax2, dj2, db2, 16.5, "Ghi cancel_requested=True & CANCELLED vào CSDL -> Worker đọc DB dừng", color='#6d28d9', bold=True)
    draw_msg(ax2, cel2, db2, 14.0, "Đóng BrowserContext | Ca chưa chạy -> TestResult ERROR (Bị hủy)", color='#6d28d9', bold=True)

    draw_msg(ax2, cel2, db2, 9.0, "7. Hoàn tất -> TestRun = COMPLETED & tự kích hoạt phiên QUEUED kế tiếp", color='#15803d', bold=True)
    draw_msg(ax2, u2, dj2, 5.0, "8. Polling GET /api/test-runs/<id>/status/ (1.5s) đọc từ CSDL -> Báo cáo", color='#1e40af', ls='--')

    plt.tight_layout()
    plt.savefig('docs/images/sequence_diagrams.png', bbox_inches='tight', pad_inches=0.25, dpi=220)
    plt.close()
    print("Successfully generated docs/images/sequence_diagrams.png")


if __name__ == '__main__':
    generate_architecture_diagram()
    generate_erd_diagram()
    generate_ai_evaluation_diagram()
    generate_sequence_diagrams()
    print("ALL 4 DIAGRAMS HAVE BEEN GENERATED SUCCESSFULLY!")
