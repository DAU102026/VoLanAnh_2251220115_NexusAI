import os
import re
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def create_styled_table(doc, headers, data, col_widths=None):
    tbl = doc.add_table(rows=len(data) + 1, cols=len(headers))
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    # Header row
    hdr_cells = tbl.rows[0].cells
    for i, title in enumerate(headers):
        hdr_cells[i].text = title
        set_cell_background(hdr_cells[i], '1E40AF') # Deep Blue
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.name = 'Times New Roman'
            run.font.size = Pt(11.5)
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
            
    # Data rows
    for r_idx, row_values in enumerate(data):
        row_cells = tbl.rows[r_idx + 1].cells
        bg_color = 'F8FAFC' if r_idx % 2 == 1 else 'FFFFFF'
        for c_idx, val in enumerate(row_values):
            if bg_color != 'FFFFFF':
                set_cell_background(row_cells[c_idx], bg_color)
            p = row_cells[c_idx].paragraphs[0]
            p.text = ''
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.2
            text = str(val)
            parts = re.split(r'(\*\*.*?\*\*)', text)
            for part in parts:
                if not part:
                    continue
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                else:
                    run = p.add_run(part)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(11)
                
    if col_widths:
        for row in tbl.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = width
                
    doc.add_paragraph() # Spacing
    return tbl

def add_dau_cover_page(doc, doc_type_title, doc_subtitle_code):
    """
    Tạo trang bìa chuẩn theo quy định của Trường Đại học Kiến trúc Đà Nẵng
    Khoa Công nghệ Thông tin - Áp dụng cho Đồ án Tốt nghiệp Đại học.
    """
    section = doc.sections[0]
    sectPr = section._sectPr
    
    # Border khung trang đôi cho bìa
    pgBorders = OxmlElement('w:pgBorders')
    pgBorders.set(qn('w:offsetFrom'), 'page')
    pgBorders.set(qn('w:display'), 'firstPage') # Chỉ áp dụng riêng cho trang bìa
    for b_name in ['top', 'left', 'bottom', 'right']:
        b = OxmlElement(f'w:{b_name}')
        b.set(qn('w:val'), 'double')
        b.set(qn('w:sz'), '12') # 1.5 pt
        b.set(qn('w:space'), '24')
        b.set(qn('w:color'), '1E40AF') # Deep Blue
        pgBorders.append(b)
    sectPr.append(pgBorders)

    # 1. Header: Trường & Khoa
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_header.paragraph_format.space_before = Pt(10)
    p_header.paragraph_format.space_after = Pt(2)
    
    r_uni = p_header.add_run("TRƯỜNG ĐẠI HỌC KIẾN TRÚC ĐÀ NẴNG\n")
    r_uni.font.name = 'Times New Roman'
    r_uni.font.size = Pt(14)
    r_uni.font.bold = True
    r_uni.font.color.rgb = RGBColor(15, 23, 42)

    r_fac = p_header.add_run("KHOA CÔNG NGHỆ THÔNG TIN\n")
    r_fac.font.name = 'Times New Roman'
    r_fac.font.size = Pt(13)
    r_fac.font.bold = True
    r_fac.font.color.rgb = RGBColor(30, 64, 175)

    r_star = p_header.add_run("***\n")
    r_star.font.name = 'Times New Roman'
    r_star.font.size = Pt(11)
    r_star.font.bold = True

    # 2. Logo trường
    if os.path.exists('docs/images/dau_logo.png'):
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(8)
        p_logo.paragraph_format.space_after = Pt(12)
        r_logo = p_logo.add_run()
        r_logo.add_picture('docs/images/dau_logo.png', width=Inches(1.15))
    else:
        doc.add_paragraph("\n")

    # 3. Loại báo cáo
    p_cat = doc.add_paragraph()
    p_cat.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cat.paragraph_format.space_after = Pt(2)
    r_cat = p_cat.add_run("ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC\n")
    r_cat.font.name = 'Times New Roman'
    r_cat.font.size = Pt(18)
    r_cat.font.bold = True
    r_cat.font.color.rgb = RGBColor(15, 23, 42)

    r_maj = p_cat.add_run("NGÀNH: CÔNG NGHỆ THÔNG TIN\n\n")
    r_maj.font.name = 'Times New Roman'
    r_maj.font.size = Pt(13)
    r_maj.font.bold = True
    r_maj.font.color.rgb = RGBColor(71, 85, 105)

    # 4. Tên đề tài chính thức đã đăng ký
    p_topic = doc.add_paragraph()
    p_topic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_topic.paragraph_format.space_after = Pt(12)
    r_topic_lbl = p_topic.add_run("ĐỀ TÀI:\n")
    r_topic_lbl.font.name = 'Times New Roman'
    r_topic_lbl.font.size = Pt(13)
    r_topic_lbl.font.bold = True
    r_topic_lbl.font.color.rgb = RGBColor(15, 23, 42)

    r_topic_name = p_topic.add_run("HỆ THỐNG TỰ ĐỘNG PHÂN TÍCH, SINH VÀ\nTHỰC THI TEST CASE CHO ỨNG DỤNG WEB\nSỬ DỤNG TRÍ TUỆ NHÂN TẠO\n")
    r_topic_name.font.name = 'Times New Roman'
    r_topic_name.font.size = Pt(15.5)
    r_topic_name.font.bold = True
    r_topic_name.font.color.rgb = RGBColor(30, 64, 175)

    r_sys_name = p_topic.add_run("(TÊN THƯƠNG MẠI SẢN PHẨM: NEXUSAI)\n\n")
    r_sys_name.font.name = 'Times New Roman'
    r_sys_name.font.size = Pt(12)
    r_sys_name.font.bold = True
    r_sys_name.font.italic = True
    r_sys_name.font.color.rgb = RGBColor(71, 85, 105)

    r_doc_type = p_topic.add_run(f"{doc_type_title}\n")
    r_doc_type.font.name = 'Times New Roman'
    r_doc_type.font.size = Pt(14)
    r_doc_type.font.bold = True
    r_doc_type.font.color.rgb = RGBColor(15, 23, 42)

    r_doc_sub = p_topic.add_run(f"{doc_subtitle_code}\n")
    r_doc_sub.font.name = 'Times New Roman'
    r_doc_sub.font.size = Pt(10.5)
    r_doc_sub.font.italic = True
    r_doc_sub.font.color.rgb = RGBColor(71, 85, 105)

    # 5. Khối thông tin Sinh viên & Giảng viên
    info_table = doc.add_table(rows=5, cols=3)
    info_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    info_data = [
        ("Giảng viên hướng dẫn", ":", "PGS.TS Trần Mạnh Huy"),
        ("Sinh viên thực hiện", ":", "Võ Lan Anh"),
        ("Mã số sinh viên", ":", "2251220115"),
        ("Lớp sinh hoạt", ":", "22CT3"),
        ("Khóa học", ":", "2022 – 2026")
    ]
    col_widths = [Inches(2.3), Inches(0.25), Inches(3.8)]
    for r_idx, (label, sep, val) in enumerate(info_data):
        row = info_table.rows[r_idx]
        for c_idx, text_val in enumerate([label, sep, val]):
            cell = row.cells[c_idx]
            cell.text = text_val
            cell.width = col_widths[c_idx]
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2.5)
            for run in p.runs:
                run.font.name = 'Times New Roman'
                run.font.size = Pt(12)
                if c_idx == 0:
                    run.font.bold = True
                elif c_idx == 2:
                    if r_idx in [1, 2]: # In đậm tên sinh viên và MSSV
                        run.font.bold = True
                        run.font.color.rgb = RGBColor(15, 23, 42)

    # Ẩn đường viền bảng thông tin
    tblPr = info_table._tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')
    for b_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        b = OxmlElement(f'w:{b_name}')
        b.set(qn('w:val'), 'none')
        tblBorders.append(b)
    tblPr.append(tblBorders)

    # Khoảng cách trước footer
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(18)

    # 6. Địa điểm & Năm
    p_footer = doc.add_paragraph()
    p_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_foot = p_footer.add_run("Đà Nẵng, Năm 2026")
    r_foot.font.name = 'Times New Roman'
    r_foot.font.size = Pt(12)
    r_foot.font.italic = True
    r_foot.font.bold = True
    r_foot.font.color.rgb = RGBColor(71, 85, 105)

    doc.add_page_break()


def add_table_of_contents(doc, toc_entries):
    """
    Thêm Mục lục tự động chuẩn vào đầu tài liệu
    """
    p_toc = doc.add_paragraph()
    p_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_toc = p_toc.add_run("MỤC LỤC TỔNG THỂ")
    r_toc.font.name = 'Times New Roman'
    r_toc.font.size = Pt(16)
    r_toc.font.bold = True
    r_toc.font.color.rgb = RGBColor(30, 64, 175)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(14)
    r_sub = p_sub.add_run("(Nhấn chuột phải vào mục lục trong MS Word và chọn 'Update Field' để đồng bộ số trang tự động)\n")
    r_sub.font.name = 'Times New Roman'
    r_sub.font.size = Pt(10)
    r_sub.font.italic = True
    r_sub.font.color.rgb = RGBColor(100, 116, 139)

    # Nhúng mã trường Word TOC
    p_field = doc.add_paragraph()
    p_field.paragraph_format.space_after = Pt(4)
    run_f = p_field.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    run_f._r.append(fldChar1)
    run_f._r.append(instrText)
    run_f._r.append(fldChar2)
    run_f._r.append(fldChar3)

    for level, title in toc_entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        indent = Inches(0.25 * (level - 1))
        p.paragraph_format.left_indent = indent
        
        r_item = p.add_run(title)
        r_item.font.name = 'Times New Roman'
        if level == 1:
            r_item.font.size = Pt(11.5)
            r_item.font.bold = True
            r_item.font.color.rgb = RGBColor(30, 64, 175)
        elif level == 2:
            r_item.font.size = Pt(11)
            r_item.font.bold = True
            r_item.font.color.rgb = RGBColor(15, 23, 42)
        else:
            r_item.font.size = Pt(10.5)
            r_item.font.color.rgb = RGBColor(51, 65, 85)

    doc.add_page_break()


def build_srs_document():
    doc = docx.Document()
    
    # Cấu hình lề trang chuẩn đóng gáy đồ án (Trái 3.0cm, Phải 2.0cm, Trên 2.5cm, Dưới 2.5cm)
    section = doc.sections[0]
    section.top_margin = Inches(0.98)     # ~ 2.5 cm
    section.bottom_margin = Inches(0.98)  # ~ 2.5 cm
    section.left_margin = Inches(1.18)    # ~ 3.0 cm (đóng gáy)
    section.right_margin = Inches(0.79)   # ~ 2.0 cm

    # Cấu hình Style Normal chuẩn đồ án tốt nghiệp DAU (Times New Roman 13pt)
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Times New Roman'
    style_normal.font.size = Pt(13)
    style_normal.font.color.rgb = RGBColor(15, 23, 42)
    style_normal.paragraph_format.line_spacing = 1.3
    style_normal.paragraph_format.space_after = Pt(4.5)

    # Cấu hình các cấp Heading chuẩn đồ án DAU (Times New Roman)
    for lvl_name, pt_size, color_rgb in [
        ('Heading 1', Pt(15.5), RGBColor(30, 64, 175)),
        ('Heading 2', Pt(13.5), RGBColor(15, 23, 42)),
        ('Heading 3', Pt(13), RGBColor(51, 65, 85))
    ]:
        if lvl_name in doc.styles:
            h_style = doc.styles[lvl_name]
            h_style.font.name = 'Times New Roman'
            h_style.font.size = pt_size
            h_style.font.bold = True
            h_style.font.color.rgb = color_rgb
            h_style.paragraph_format.space_before = Pt(8)
            h_style.paragraph_format.space_after = Pt(3)
    
    # 1. Thêm trang bìa chuẩn mẫu trường ĐH Kiến trúc Đà Nẵng
    add_dau_cover_page(doc, "TÀI LIỆU ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)", 
                       "SOFTWARE REQUIREMENTS SPECIFICATION – VERSION 5.0")

    # 2. Thêm Mục lục tự động
    srs_toc_items = [
        (1, "1. Giới thiệu tổng quan (Introduction)"),
        (2, "1.1. Mục đích tài liệu"),
        (2, "1.2. Bối cảnh và mục tiêu đề tài"),
        (2, "1.3. Phạm vi sản phẩm (Scope & Non-Scope Boundaries)"),
        (2, "1.4. Bảng thuật ngữ chuyên ngành (Glossary)"),
        (1, "2. Mô tả tổng thể hệ thống (Overall Description)"),
        (2, "2.1. Phân quyền người dùng 2 tầng (Dual-level RBAC)"),
        (2, "2.2. Ngăn xếp Công nghệ Lựa chọn (Tech Stack)"),
        (1, "3. Yêu cầu chức năng chi tiết (Functional Requirements - Có Role & Priority)"),
        (2, "Module 1: Xác Thực & Phân Quyền Người Dùng (Auth & System RBAC)"),
        (2, "Module 2: Quản Lý Dự Án & Phân Quyền Nhóm (Project & ProjectMember)"),
        (2, "Module 3: Quản Lý Kịch Bản Kiểm Thử Đa Bước & Assertion (TestCase & TestStep)"),
        (2, "Module 4: Quét DOM, Sinh Test AI & Khung Đánh Giá Chất Lượng (FR-4.1 đến FR-4.6)"),
        (2, "Module 5: Thực Thi Kiểm Thử Bất Đồng Bộ & Chạy Đồng Thời (FR-5.1 đến FR-5.8)"),
        (2, "Module 6: Quản Lý Phiên Chạy & Báo Cáo Kết Quả (TestRun & TestResult)"),
        (2, "Module 7: Dashboard Báo Cáo & Phân Tích Thống Kê (Dashboard & Analytics)"),
        (2, "Module 8: Quản Trị Hệ Thống & Giám Sát Hạ Tầng (Settings & Admin)"),
        (1, "4. Yêu cầu phi chức năng (Non-Functional Requirements – Định lượng cụ thể)"),
        (1, "5. Danh mục Chi tiết Danh sách URL & API Endpoints"),
        (1, "6. Kế hoạch kiểm thử chính hệ thống (Self-Testing & Verification)"),
        (1, "7. Phương án triển khai hạ tầng & Docker Container"),
        (1, "8. Tiêu chí nghiệm thu sơ bộ (Acceptance Criteria)"),
        (1, "9. Kết luận và Kế hoạch tiếp theo")
    ]
    add_table_of_contents(doc, srs_toc_items)

    # Title Block đầu nội dung
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_t1 = p_title.add_run("TÀI LIỆU ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)\n")
    run_t1.font.name = 'Times New Roman'
    run_t1.font.size = Pt(16)
    run_t1.font.bold = True
    run_t1.font.color.rgb = RGBColor(15, 23, 42)
    
    run_t2 = p_title.add_run("SOFTWARE REQUIREMENTS SPECIFICATION\n")
    run_t2.font.name = 'Times New Roman'
    run_t2.font.size = Pt(12.5)
    run_t2.font.bold = True
    run_t2.font.color.rgb = RGBColor(30, 64, 175)
    
    run_t3 = p_title.add_run("ĐỀ TÀI: HỆ THỐNG TỰ ĐỘNG PHÂN TÍCH, SINH VÀ THỰC THI TEST CASE CHO ỨNG DỤNG WEB SỬ DỤNG TRÍ TUỆ NHÂN TẠO (NEXUSAI)")
    run_t3.font.name = 'Times New Roman'
    run_t3.font.size = Pt(11)
    run_t3.font.bold = True
    run_t3.font.color.rgb = RGBColor(71, 85, 105)
    
    doc.add_paragraph()
    
    # Document Metadata Table
    meta_headers = ["Thuộc tính", "Nội dung đặc tả yêu cầu"]
    meta_data = [
        ["Tên đề tài chính thức", "**Hệ thống tự động phân tích, sinh và thực thi Test Case cho ứng dụng Web sử dụng trí tuệ nhân tạo**"],
        ["Tên thương mại sản phẩm", "NexusAI – Nền tảng kiểm thử giao diện tự động hóa thông minh tích hợp AI"],
        ["Loại tài liệu", "Tài liệu Đặc tả Yêu cầu Phần mềm (SRS - Software Requirements Specification)"],
        ["Sinh viên thực hiện", "Võ Lan Anh (MSSV: 2251220115, Lớp: 22CT3, Khóa: 2022 – 2026)"],
        ["Giảng viên hướng dẫn", "PGS.TS Trần Mạnh Huy (Khoa Công nghệ Thông tin)"],
        ["Cơ sở đào tạo", "Trường Đại học Kiến trúc Đà Nẵng (DAU)"],
        ["Phiên bản tài liệu", "**5.0**"]
    ]
    create_styled_table(doc, meta_headers, meta_data, [Inches(2.2), Inches(4.5)])
    
    # Section 1: Giới thiệu
    doc.add_heading("1. Giới thiệu tổng quan (Introduction)", level=1)
    
    p = doc.add_paragraph()
    p.add_run("1.1. Mục đích tài liệu: ").bold = True
    p.add_run("Tài liệu SRS này xác định chi tiết và toàn diện các yêu cầu nghiệp vụ, yêu cầu chức năng (FR) và yêu cầu phi chức năng (NFR) của hệ thống ")
    p.add_run("NexusAI").bold = True
    p.add_run(". Tài liệu đóng vai trò là căn cứ kỹ thuật chính thức quy định các tính năng, ràng buộc nghiệp vụ, tiêu chuẩn kiến trúc và phương pháp nghiệm thu đồ án tốt nghiệp.")
    
    p = doc.add_paragraph()
    p.add_run("1.2. Bối cảnh và mục tiêu đề tài: ").bold = True
    p.add_run("Trong công tác đảm bảo chất lượng phần mềm (QA), việc viết và bảo trì kịch bản kiểm thử giao diện web (UI Test Automation) đòi hỏi rất nhiều thời gian. Hệ thống NexusAI ứng dụng Trí tuệ Nhân tạo để:\n")
    p.add_run("• Tự động quét cấu trúc DOM các phần tử tương tác trên website mục tiêu bằng Playwright Headless Chromium.\n")
    p.add_run("• Tinh gọn DOM (DOM Pruning) theo thuật toán ưu tiên và gửi sang Google Gemini AI để suy luận sinh kịch bản kiểm thử đa bước có ý nghĩa.\n")
    p.add_run("• Thiết lập Khung đánh giá chất lượng test case do AI sinh (AI Evaluation Framework) kết hợp quy trình Human-in-the-Loop để QA phê duyệt.\n")
    p.add_run("• Thực thi bất đồng bộ bằng ").bold = False
    p.add_run("ThreadPoolExecutor đa luồng (trạng thái, giới hạn đồng thời, timeout và tín hiệu hủy lưu bền vững trong CSDL)").bold = True
    p.add_run(", giúp không gây nghẽn máy chủ web khi chạy Playwright.\n")
    p.add_run("• Lưu trữ toàn vẹn lịch sử kiểm thử theo phiên TestRun, tiến trình AIGenerationJob và chi tiết TestResult kèm ảnh chụp bằng chứng lỗi.")

    p = doc.add_paragraph()
    p.add_run("1.3. Phạm vi sản phẩm (Scope & Non-Scope Boundaries): ").bold = True
    p.add_run("\nPhạm vi hệ thống NexusAI được xác định cụ thể như sau:\n")
    p.add_run("• Trong phạm vi (In-Scope):\n")
    p.add_run("  + Quản lý tài khoản, phân quyền hệ thống (System RBAC: Admin, User) và phân quyền dự án đa thành viên (ProjectMember: Owner, QA Lead, QA Engineer, Developer, Viewer).\n")
    p.add_run("  + Quản lý kịch bản kiểm thử đa bước (TestCase gồm nhiều TestStep tuần tự) kèm 8 loại Assertion chuẩn hóa.\n")
    p.add_run("  + Module cào DOM, rút gọn DOM thông minh và sinh test case JSON tuân thủ JSON Schema nghiêm ngặt.\n")
    p.add_run("  + Khung đo lường chất lượng kịch bản AI sinh trên các website thử nghiệm chuẩn hóa.\n")
    p.add_run("  + Động cơ Worker nền đa luồng ")
    p.add_run("ThreadPoolExecutor (giới hạn luồng, có timeout và tín hiệu hủy lưu trong CSDL)").bold = True
    p.add_run(" điều khiển Playwright Chromium không gây nghẽn máy chủ web.\n")
    p.add_run("  + Lưu vết lịch sử phiên chạy TestRun, kết quả TestResult, theo dõi phiên AIGenerationJob, chụp ảnh lỗi, ")
    p.add_run("xuất báo cáo CSV (UTF-8 BOM)").bold = True
    p.add_run(" và Dashboard báo cáo biểu đồ trực quan.\n")
    p.add_run("• Phạm vi ứng dụng mục tiêu: ").bold = True
    p.add_run("Ứng dụng Web Demo nội bộ duy nhất là NexusAI Web Demo nội bộ (chạy trên mạng Docker Local tại http://web-demo-app.internal, không triển khai trên Render Cloud công khai), kết hợp cùng 3 website kiểm thử công khai chuẩn hóa (SauceDemo https://www.saucedemo.com, The Internet Herokuapp https://the-internet.herokuapp.com, DemoQA https://demoqa.com). Riêng bộ đo thực nghiệm 30 phiên sử dụng 3 website ổn định (Web Demo nội bộ Docker Local, SauceDemo, The-Internet), tách riêng DemoQA do trang chứa nhiều script/quảng cáo ngoài.\n").bold = True
    p.add_run("  + Đối với website cần xác thực: ").bold = True
    p.add_run("Tài khoản thử nghiệm cho Web Demo thương mại điện tử nội bộ và các website mục tiêu yêu cầu đăng nhập được cấu hình tập trung trong test_credentials (mã hóa AES-256 trong CSDL); AI Prompt sử dụng biến giữ chỗ {{username}} và {{password}}, tuyệt đối không gửi mật khẩu thật lên Gemini.\n").bold = True
    p.add_run("• Ngoài phạm vi (Out-of-Scope):\n")
    p.add_run("  + Hệ thống KHÔNG vượt mã CAPTCHA, mã xác thực OTP hay các cơ chế sinh trắc học.\n")
    p.add_run("  + KHÔNG thực hiện kiểm thử hiệu năng/kiểm thử tải hàng loạt (Load Testing / Stress Testing).\n")
    p.add_run("  + KHÔNG can thiệp vào các cổng thanh toán thật hay thực hiện giao dịch tài chính thực tế.")

    p = doc.add_paragraph()
    p.add_run("1.4. Bảng thuật ngữ chuyên ngành (Glossary): ").bold = True
    term_headers = ["Thuật ngữ", "Ý nghĩa và vai trò trong hệ thống NexusAI"]
    term_data = [
        ["SRS", "Software Requirements Specification – Tài liệu đặc tả yêu cầu phần mềm."],
        ["HLD", "High-Level Design – Tài liệu thiết kế kiến trúc mức cao."],
        ["TestCase", "Kịch bản kiểm thử chức năng tổng thể, đại diện cho một mục tiêu nghiệp vụ cần kiểm chứng; **mã kịch bản cố định theo từng dự án (project_seq, code 'TC-001'... không đổi khi dự án khác thêm/xóa kịch bản); liên kết với AIGenerationJob qua generation_job_id; lưu vết kịch bản bị từ chối bằng trạng thái ARCHIVED**."],
        ["TestStep", "Bước thao tác tuần tự trong một TestCase (**8 hành động chuẩn: navigate, click, fill, hover, select_option, press_key, wait_for_selector, scroll**; 8 loại assertion; expected_value, expected_error_message)."],
        ["Assertion", "Biểu thức khẳng định/kiểm chứng điều kiện kỳ vọng (8 loại: assert_visible, assert_text_equals, assert_url_contains...)."],
        ["TestRun", "Phiên thực thi kiểm thử tổng thể cho một dự án, chứa siêu dữ liệu và trạng thái của toàn bộ đợt chạy độc lập; **liên kết User (1-N) TestRun qua triggered_by_id**."],
        ["TestResult", "Kết quả chi tiết của từng TestCase trong một TestRun (PASSED, FAILED, ERROR, duration, screenshot, **đường dẫn trace/video thực thi Playwright trace_path**, step results snapshot)."],
        ["ProjectMember", "Thực thể liên kết người dùng vào dự án với vai trò xác định (Owner, QA Lead, QA Engineer, Developer, Viewer)."],
        ["AIGenerationJob", "Thực thể theo dõi phiên quét DOM và sinh test bằng AI (**vòng đời trạng thái: QUEUED -> CRAWLING -> GENERATING -> COMPLETED / FAILED / CANCELLED**, tín hiệu hủy cancel_requested trong CSDL, số token, thời lượng, **model_name thực tế**, **thống nhất bộ đếm: generated_count, approved_count, rejected_count**, **trường JSON scanned_elements_json lưu tối đa 30 phần tử DOM đã quét**)."],
        ["Background Worker", "Luồng thực thi nền trong ThreadPoolExecutor (giới hạn đồng thời 4 TestRun / 2 AI Job, có timeout và nút hủy) đọc/ghi toàn bộ trạng thái và tín hiệu hủy trực tiếp từ CSDL để chạy Playwright không làm treo web server."],
        ["SSRF", "Server-Side Request Forgery – Lỗ hổng máy chủ bị lợi dụng gửi request đến IP nội bộ; NexusAI ngăn chặn bằng bộ lọc IP phân giải kèm danh sách cho phép (Whitelist) cho web demo và kiểm tra redirect."],
        ["HITL", "Human-in-the-Loop – Quy trình có sự tham gia phê duyệt của kỹ sư QA đối với các kịch bản do AI tự động sinh ra; **lưu vết từ chối sang ARCHIVED, không xóa CASCADE để bảo toàn log AIEvaluationLog**."],
        ["DOM Pruning", "Kỹ thuật lược bỏ thẻ rác, lọc thuộc tính quan trọng và giới hạn phần tử tương tác trước khi đưa vào ngữ cảnh LLM."]
    ]
    create_styled_table(doc, term_headers, term_data, [Inches(1.8), Inches(4.9)])

    # Section 2: Mô tả tổng thể
    doc.add_heading("2. Mô tả tổng thể hệ thống (Overall Description)", level=1)
    
    p = doc.add_paragraph()
    p.add_run("2.1. Phân quyền người dùng 2 tầng rõ ràng (Dual-level RBAC): ").bold = True
    p.add_run("Để tránh sự chồng chéo giữa quyền hạn hệ thống và quyền hạn trong dự án, hệ thống phân định độc lập 2 tầng quyền hạn:")
    p.add_run("\n• Tầng Hệ thống (System-level RBAC): ")
    p.add_run("Chỉ gồm 2 vai trò: (1) Administrator (Quản trị viên toàn hệ thống, quản lý tài khoản người dùng, cấu hình Whitelist và giám sát hạ tầng); (2) User (Người dùng hệ thống thông thường). Bất kỳ User nào cũng có quyền tạo Dự án kiểm thử mới, và khi tạo xong thì tự động trở thành Project Owner của dự án đó.\n")
    p.add_run("• Tầng Dự án (Project-level RBAC qua bảng ProjectMember): ")
    p.add_run("Gồm 5 vai trò chi tiết quản lý riêng biệt trong phạm vi từng dự án:")
    
    role_headers = ["Vai trò", "Cấp độ", "Quyền hạn chi tiết trong hệ thống NexusAI"]
    role_data = [
        ["Administrator", "Toàn hệ thống", "Quản trị tài khoản người dùng, cấu hình bảo mật toàn cục, cấu hình SSRF Whitelist, giám sát hạ tầng ThreadPoolExecutor Workers / CSDL, xem toàn bộ dự án."],
        ["User", "Toàn hệ thống", "Người dùng thông thường: Có quyền tạo dự án kiểm thử mới (và tự động trở thành Project Owner của dự án đó), tham gia vào các dự án được mời."],
        ["Project Owner", "Cấp dự án", "Chủ dự án: Toàn quyền cấu hình URL, tài khoản test, thêm/xóa/đổi vai trò thành viên ProjectMember, thực hiện xóa mềm/khôi phục/xóa cứng dự án."],
        ["QA Lead", "Cấp dự án", "Trưởng nhóm QA: Tạo/sửa kịch bản TestStep, duyệt/từ chối kịch bản AI sinh (Approve/Reject/Modify hoặc Duyệt tất cả), tạo phiên TestRun."],
        ["QA Engineer", "Cấp dự án", "Kỹ sư kiểm thử: Kích hoạt quét AI sinh test, tạo kịch bản thủ công, kích hoạt chạy kiểm thử nền, theo dõi tiến độ thời gian thực (0-100%)."],
        ["Developer", "Cấp dự án", "Lập trình viên: Xem danh sách kịch bản test của dự án, tra cứu log chi tiết và phóng to ảnh chụp màn hình bằng chứng lỗi để sửa lỗi code."],
        ["Viewer", "Cấp dự án", "Khách xem: Chỉ xem báo cáo tổng hợp, biểu đồ KPI Dashboard và lịch sử phiên chạy, không có quyền chỉnh sửa hay kích hoạt chạy test."]
    ]
    create_styled_table(doc, role_headers, role_data, [Inches(1.5), Inches(1.1), Inches(4.1)])

    p = doc.add_paragraph()
    p.add_run("2.2. Ngăn xếp Công nghệ Lựa chọn: ").bold = True
    p.add_run("• Máy chủ Web: Python 3.12, Django 5.1 (Batteries-included MVC Architecture).\n")
    p.add_run("• Điều phối tác vụ nền & Hàng đợi: ")
    p.add_run("Python ThreadPoolExecutor giới hạn luồng (Max 4 TestRun / 2 AI Job, Timeout 300s / 180s) kết hợp Hàng đợi & Trạng thái lưu bền vững trong CSDL MySQL 8.0 (lưu trạng thái và tín hiệu hủy trong DB, tự đối soát phục hồi khi máy chủ khởi động lại).\n").bold = True
    p.add_run("• Automation Engine: Playwright for Python 1.48 (Headless Chromium Isolated Browser Contexts).\n")
    p.add_run("• Trí tuệ Nhân tạo (Mô hình chính + Chuỗi dự phòng theo thứ tự): ")
    p.add_run("Google Gemini 3.5 Flash-Lite (mô hình chính: gemini-3.5-flash-lite), tự động chuyển theo thứ tự dự phòng khi gặp lỗi (404/429/503/504/Timeout): [1] gemini-3.5-flash-lite -> [2] gemini-2.5-flash-lite -> [3] gemini-2.5-flash -> [4] gemini-2.0-flash, đồng thời lưu chính xác tên mô hình thực tế đã sinh kết quả vào AIGenerationJob.model_name (ước tính 2.100–2.700 tokens/request; Free Tier 15 RPM và 1.500 RPD; giữ tốc độ an toàn với delay khi retry và xác thực đầu ra bằng Pydantic Schema).\n").bold = True
    p.add_run("• Hệ quản trị CSDL bền vững: ")
    p.add_run("TiDB Cloud Starter (tương thích MySQL 8.0, kết nối qua biến DATABASE_URL với TLS VERIFY_IDENTITY trên cổng 4000, bảo đảm toàn vẹn ACID và không mất dữ liệu khi máy chủ khởi động lại).\n").bold = True
    p.add_run("• Giao diện người dùng: Django Templates, HTML5, Vanilla JavaScript, Tailwind CSS, Chart.js (Dark Glassmorphism hiện đại).")

    # Section 3: Yêu cầu chức năng chi tiết
    doc.add_heading("3. Yêu cầu chức năng chi tiết (Functional Requirements)", level=1)
    
    # Module 1
    doc.add_heading("Module 1: Xác Thực & Phân Quyền Người Dùng (Auth & System RBAC)", level=2)
    m1_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m1_data = [
        ["FR-1.1", "Đăng nhập & Đăng xuất", "Public / User", "Must Have", "Cho phép người dùng đăng nhập an toàn bằng Username/Email và Password; quản lý phiên qua Django Session."],
        ["FR-1.2", "Phân quyền cấp hệ thống", "Admin", "Must Have", "Phân định **2 vai trò hệ thống: Administrator và Standard User (Admin, User)** trong UserProfile. Standard User có quyền tạo dự án mới."],
        ["FR-1.3", "Bảo vệ Endpoints", "Hệ thống", "Must Have", "Áp dụng Decorator (@login_required, @permission_required) bảo vệ toàn bộ View và API; từ chối truy cập trái phép."],
        ["FR-1.4", "Bảo mật mật khẩu", "Hệ thống", "Must Have", "Mật khẩu được băm chuẩn PBKDF2/Argon2; mã hóa token phiên làm việc; bảo vệ chống tấn công CSRF trên mọi biểu mẫu."]
    ]
    create_styled_table(doc, m1_headers, m1_data, [Inches(1.0), Inches(1.5), Inches(1.0), Inches(0.9), Inches(2.5)])

    # Module 2
    doc.add_heading("Module 2: Quản Lý Dự Án & Phân Quyền Nhóm (Project & ProjectMember)", level=2)
    m2_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m2_data = [
        ["FR-2.1", "Khởi tạo Dự án", "Standard User", "Must Have", "Bất kỳ người dùng nào cũng có quyền tạo dự án mới với Tên, URL website mục tiêu, Mô tả; người tạo tự động trở thành Project Owner."],
        ["FR-2.2", "Danh sách & Chi tiết dự án", "Project Member", "Must Have", "Hiển thị danh sách dự án người dùng được cấp quyền; hiển thị tổng số TestCase, TestRun và danh sách thành viên tham gia."],
        ["FR-2.3", "Thành viên dự án (ProjectMember)", "Project Owner", "Must Have", "Cho phép Project Owner thêm thành viên vào dự án theo Username/Email, phân **5 vai trò dự án: Owner, QA Lead, QA Engineer, Developer, Viewer**. Ràng buộc UNIQUE(project, user)."],
        ["FR-2.4", "Cập nhật & Thu hồi quyền", "Project Owner", "Must Have", "**Project Owner (hoặc QA Lead với các vai trò dưới OWNER) thêm thành viên qua POST /projects/<id>/members/add/, thay đổi vai trò qua API POST/PUT /projects/<id>/members/<user_id>/ hoặc xóa thành viên qua POST /projects/<id>/members/<user_id>/remove/.**"],
        ["FR-2.5", "Kiểm soát truy cập dự án", "Hệ thống", "Must Have", "Chỉ thành viên có bản ghi trong ProjectMember (hoặc Admin hệ thống) mới được xem và tương tác với tài nguyên của dự án đó."],
        ["FR-2.6", "Quản lý thông tin đăng nhập test & Chính sách tài khoản", "Project Owner", "Must Have", "Lưu thông tin tài khoản kiểm thử theo từng dự án (**áp dụng cho Web Demo thương mại điện tử nội bộ duy nhất và các website mục tiêu cần đăng nhập**); mã hóa đối xứng AES-256 trường test_credentials. Quy định sử dụng: (1) Mặc định: Lưu một cặp tài khoản tiêu chuẩn dạng JSON {'username': '...', 'password': '...'}, trong prompt AI và kịch bản dùng biến placeholder {{username}}, {{password}} để Playwright worker giải mã an toàn tại runtime mà không in log. **(2) Quy định bước nhập tên tài khoản (Username Fill Policy): Bước nhập tên tài khoản được phép ghi giá trị cố định trực tiếp (như locked_out_user trong TC-003, performance_glitch_user trong TC-020, problem_user) đối với các kịch bản kiểm thử tình huống biên/tài khoản công khai của mục tiêu, không vi phạm bảo mật.** (3) Cơ chế mở rộng đa tài khoản: Trường test_credentials hỗ trợ cấu trúc JSON từ điển đa vai trò {'standard': {...}, 'locked': {...}, 'glitch': {...}} để quản lý nhiều tài khoản test song song."],
        ["**FR-2.7**", "**Chính sách xóa dự án & Khôi phục**", "**Project Owner**", "**Must Have**", "**Hỗ trợ 2 chế độ xóa: (1) Xóa mềm (Soft Delete) gán is_deleted=True để đưa dự án vào Thùng rác (lưu trữ chờ Project Owner tự chọn Khôi phục qua POST /projects/<id>/restore/); (2) Xóa cứng (Hard Delete) thực hiện tường minh qua POST /projects/<id>/hard-delete/ (chỉ System Admin hoặc Project Owner) với cơ chế ON DELETE CASCADE.**"]
    ]
    create_styled_table(doc, m2_headers, m2_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    # Module 3
    doc.add_heading("Module 3: Quản Lý Kịch Bản Kiểm Thử Đa Bước & Assertion (TestCase & TestStep)", level=2)
    p = doc.add_paragraph()
    p.add_run("Hệ thống NexusAI chuẩn hóa cấu trúc mỗi kịch bản TestCase gồm nhiều TestStep (1-N) tuần tự kèm danh mục 8 loại Assertion chuẩn hóa:")
    m3_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m3_data = [
        ["FR-3.1", "Cấu trúc TestCase đa bước", "QA Lead/Eng", "Must Have", "Một TestCase gồm **mã cố định theo từng dự án (`code` dạng `TC-001`, cấp từ bộ đếm `Project.tc_seq_counter` với khóa `select_for_update` và không tái cấp lại số đã xóa)**, Tên, Mô tả, Severity (Critical/High/Medium/Low), Priority (P1/P2/P3), trạng thái (DRAFT/ACTIVE/**ARCHIVED**) và mảng các TestStep theo **chuỗi hành trình nghiệp vụ hoàn chỉnh (navigate -> fill -> click -> assert_url_contains); liên kết với AIGenerationJob qua khóa ngoại generation_job_id**."],
        ["FR-3.2", "Quản lý TestStep tuần tự", "QA Lead/Eng", "Must Have", "Mỗi TestStep có số thứ tự step_order (1..N). Hệ thống hỗ trợ thêm mới, chỉnh sửa, xóa và thay đổi thứ tự thực hiện."],
        ["FR-3.3", "Các loại hành động (Action Types)", "QA Lead/Eng", "Must Have", "Hỗ trợ chuẩn hóa **8 hành động**: **navigate** (chuyển URL), **click** (nhấp phần tử), **fill** (nhập dữ liệu), **hover** (rê chuột), **select_option** (chọn dropdown), **press_key** (nhấn phím), **wait_for_selector** (chờ phần tử), **scroll** (cuộn trang)."],
        ["FR-3.4", "Danh mục 8 loại Assertion chuẩn", "QA Lead/Eng", "Must Have", "Hỗ trợ đầy đủ **8 loại assertion chuẩn**: (1) **assert_visible**, (2) **assert_not_visible**, (3) **assert_text_equals**, (4) **assert_text_contains**, (5) **assert_url_contains**, (6) **assert_url_equals**, (7) **assert_value_equals**, (8) **assert_element_count**."],
        ["FR-3.5", "Đặc tả điều kiện Assertion & Error", "QA Lead/Eng", "Must Have", "Mỗi bước kiểm chứng xác định rõ: target_selector, assertion_type, expected_value và expected_error_message (thông điệp lỗi kỳ vọng). Cho phép assertion_type và expected_value để trống (null) đối với các bước thuần thao tác (fill, click, scroll)."],
        ["FR-3.6", "Vòng đời & Quy tắc nghiệp vụ", "Hệ thống", "Must Have", "TestCase AI sinh mang trạng thái DRAFT; QA duyệt chuyển sang ACTIVE. Sửa bước kiểm thử quan trọng của kịch bản ACTIVE sẽ tự động chuyển về DRAFT để duyệt lại. Sinh lại lần 2 lưu dạng DRAFT không ghi đè kịch bản ACTIVE cũ. TestResult lưu snapshot các bước thực thi để bảo toàn tính đúng đắn lịch sử."]
    ]
    create_styled_table(doc, m3_headers, m3_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    # Module 4: Phần AI trọng tâm
    doc.add_heading("Module 4: Quét DOM, Sinh Test AI & Khung Đánh Giá Chất Lượng (AI Engine & Quality Framework)", level=2)
    p = doc.add_paragraph()
    p.add_run("Đây là phần đóng góp khoa học chính của đề tài, bao gồm: Kỹ thuật rút gọn DOM, Prompting chuẩn JSON Schema, Khung đánh giá chất lượng 5 cấp độ và Quy trình Human-in-the-Loop.")
    
    m4_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m4_data = [
        ["FR-4.1", "Rút gọn DOM & Ưu tiên Selector", "Hệ thống", "Must Have", "Lọc các thẻ tương tác (<button>, <input>, <a>, <select>, <textarea>), loại bỏ thẻ rác (<script>, <style>, <svg>, phần tử ẩn), **giới hạn tối đa 30 phần tử DOM (lưu vào scanned_elements_json)**. Ưu tiên selector: data-testid / data-cy (100đ) > id (90đ) > name (80đ) > text/role (70đ) > class (50đ)."],
        ["FR-4.2", "Kịch bản nhiều trang & Bảo mật thông tin đăng nhập", "Hệ thống", "Must Have", "Cấp độ 2 DOM Grounding chỉ kiểm tra selector trên trang đã cào ban đầu; **Quy tắc nhận diện bước thuộc 'trang sau': Bất kỳ bước nào đứng sau hành động navigate sang URL mới hoặc bước click/press_key kèm assertion thay đổi URL sang trang khác (khác với URL trang đã quét qua assert_url_contains / assert_url_equals) đều được hệ thống xác định thuộc bối cảnh trang sau, không kiểm tra selector ở Cấp 2 mà kiểm chứng bằng text/URL**. **Quy định bảo mật & tài khoản cố định: Mật khẩu luôn dùng placeholder {{password}} mã hóa AES-256; bước nhập tên tài khoản (fill username) được phép ghi giá trị cố định (như locked_out_user, performance_glitch_user) cho các ca kiểm thử đặc thù công khai, luồng tiêu chuẩn dùng {{username}}.**"],
        ["FR-4.3", "Cơ chế gọi AI, Chuỗi dự phòng, Retry & Hủy", "Hệ thống", "Must Have", "Gọi **Google Gemini 3.5 Flash-Lite (gemini-3.5-flash-lite)** kèm danh sách mô hình dự phòng theo thứ tự khi gặp lỗi 404/429/503/504/Timeout: **gemini-3.5-flash-lite -> gemini-2.5-flash-lite -> gemini-2.5-flash -> gemini-2.0-flash** (timeout 35s/lượt, tổng timeout job 180s). Nếu sai JSON Schema, tự động Retry tối đa 2 lần kèm feedback lỗi Pydantic; lưu chính xác mô hình thực tế vào `AIGenerationJob.model_name`. Hỗ trợ nút hủy qua `POST /api/generation-jobs/<id>/cancel/` lưu `cancel_requested=True` vào CSDL."],
        ["FR-4.4", "Theo dõi phiên sinh test (AIGenerationJob)", "Hệ thống", "Must Have", "Lưu vết mọi phiên sinh test vào bảng **AIGenerationJob** (target_url, status: **QUEUED -> CRAWLING -> GENERATING -> COMPLETED -> FAILED / CANCELLED**, **cancel_requested (BOOL)**, **model_name (VARCHAR)**, ước tính **2.100–2.700 tokens/request**, prompt_tokens, completion_tokens, duration, **thống nhất bộ đếm: generated_count, approved_count, rejected_count**, mảng JSON **scanned_elements_json** lưu tối đa 30 phần tử đã cào, created_by). **Liên kết TestCase với Job qua khóa ngoại generation_job_id; liên kết Project (1-N) AIGenerationJob**."],
        ["FR-4.5", "Khung thẩm định 5 cấp độ", "Hệ thống", "Must Have", "Áp dụng 5 cấp: (1) Cú pháp & JSON Schema; (2) DOM Grounding bám sát thực tế & **quy định trang sau**; (3) Chất lượng & Mật độ Assertion; (4) Dry-run an toàn (chỉ chạy trên Web demo nội bộ hoặc do QA chủ động nhấn chạy thử, **ghi nhận trường dry_run_status trong AIEvaluationLog**); (5) Phê duyệt chuyên gia (HITL)."],
        ["FR-4.6", "Giao diện duyệt kịch bản & Quy tắc ARCHIVED", "QA Lead / Project Owner", "Must Have", "Giao diện QA Review cho phép xem chi tiết từng kịch bản DRAFT, chỉnh sửa selector/bước (Modify), duyệt (Approve chuyển ACTIVE) hoặc từ chối (**Reject**). **Quy định chuyển sang ARCHIVED: Khi QA Lead hoặc Project Owner từ chối kịch bản DRAFT (do lỗi selector Cấp 2 không sửa, lỗi Cấp 4 Dry-run, hoặc kịch bản trùng/không đạt chất lượng) hoặc khi lưu trữ kịch bản cũ hết hiệu lực, hệ thống chuyển trạng thái sang ARCHIVED ('Lưu vết, không bị xóa') thay vì xóa vật lý CASCADE, bảo toàn bản ghi AIEvaluationLog (review_status = 'REJECTED') và tăng rejected_count mà không làm sai lệch tỷ lệ chấp thuận (approved_count / generated_count). Developer/Viewer không có quyền duyệt hay từ chối.**"]
    ]
    create_styled_table(doc, m4_headers, m4_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    p_dom = doc.add_paragraph()
    p_dom.add_run("4.1. Kỹ thuật rút gọn DOM (DOM Pruning Algorithm) & Bảng thứ tự ưu tiên Selector:").bold = True
    p_dom.add_run("\nĐể tránh tràn Token ngữ cảnh LLM và loại bỏ thông tin rác, hệ thống áp dụng quy trình rút gọn DOM 4 bước:\n")
    p_dom.add_run("1. Lọc thẻ tương tác: Chỉ trích xuất các thẻ có khả năng tương tác: <button>, <input>, <a>, <select>, <textarea>, [role='button'], [onclick].\n")
    p_dom.add_run("2. Loại bỏ thành phần rác & ẩn: Tự động xóa bỏ các thẻ <script>, <style>, <svg>, <path>, <noscript>, <iframe> và các phần tử có style 'display:none', 'visibility:hidden', 'aria-hidden=true'.\n")
    p_dom.add_run("3. Giới hạn số lượng phần tử: Giới hạn tối đa 30 phần tử tương tác tiêu biểu nhất trên trang hiện tại.\n")
    p_dom.add_run("4. Bảng chấm điểm thứ tự ưu tiên Selector (Selector Priority Rule) - Thống nhất giữa SRS, HLD và Hình 4:")

    sel_headers = ["Thứ tự ưu tiên", "Điểm số", "Loại Selector", "Cú pháp mẫu", "Lý do lựa chọn & Độ bền vững"]
    sel_data = [
        ["Ưu tiên 1 (Cao nhất)", "100 điểm", "data-testid / data-cy", "[data-testid='login-btn']", "Thuộc tính chuyên biệt cho kiểm thử, không bị thay đổi khi đổi CSS/HTML."],
        ["Ưu tiên 2", "90 điểm", "id", "#login-button", "Định danh duy nhất trên DOM, tốc độ tìm kiếm nhanh nhất trong Playwright."],
        ["Ưu tiên 3", "80 điểm", "name", "input[name='username']", "Thuộc tính chuẩn của Form HTML, độ tin cậy rất cao cho các trường nhập liệu."],
        ["Ưu tiên 4", "70 điểm", "role & inner_text", "button:has-text('Đăng nhập')", "Bám sát trải nghiệm người dùng thực tế (Accessibility-first testing)."],
        ["Ưu tiên 5 (Thấp nhất)", "50 điểm", "CSS Selector phân cấp", "div.auth-container > form > button", "Chỉ dùng khi phần tử không có thuộc tính nào ở trên; dễ bị gãy khi sửa CSS."]
    ]
    create_styled_table(doc, sel_headers, sel_data, [Inches(1.2), Inches(0.8), Inches(1.5), Inches(1.6), Inches(1.8)])

    p_schema = doc.add_paragraph()
    p_schema.add_run("4.2. Đặc tả JSON Schema chuẩn cho phản hồi của Gemini AI:").bold = True
    p_schema.add_run("\nToàn bộ phản hồi từ Gemini API bắt buộc phải khớp với cấu trúc JSON Schema sau (hỗ trợ đủ 8 action_type gồm scroll; các trường assertion_type và expected_value là tùy chọn/nullable để tránh bắt buộc thừa trên các bước fill/click/navigate):")

    p_code = doc.add_paragraph()
    p_code.paragraph_format.left_indent = Inches(0.4)
    r_schema = p_code.add_run(
        "{\n"
        '  "type": "array",\n'
        '  "items": {\n'
        '    "type": "object",\n'
        '    "required": ["name", "steps"],\n'
        '    "properties": {\n'
        '      "name": {"type": "string"},\n'
        '      "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"], "default": "MEDIUM"},\n'
        '      "priority": {"type": "string", "enum": ["P1", "P2", "P3"], "default": "P2"},\n'
        '      "description": {"type": "string", "default": ""},\n'
        '      "steps": {\n'
        '        "type": "array",\n'
        '        "items": {\n'
        '          "type": "object",\n'
        '          "required": ["step_order", "action_type"],\n'
        '          "properties": {\n'
        '            "step_order": {"type": "integer"},\n'
        '            "action_type": {"type": "string", "enum": ["navigate", "click", "fill", "hover", "select_option", "press_key", "wait_for_selector", "scroll"]},\n'
        '            "target_selector": {"type": ["string", "null"], "default": ""},\n'
        '            "input_value": {"type": ["string", "null"], "default": ""},\n'
        '            "assertion_type": {"type": ["string", "null"], "enum": ["assert_visible", "assert_not_visible", "assert_text_equals", "assert_text_contains", "assert_url_contains", "assert_url_equals", "assert_value_equals", "assert_element_count", ""]},\n'
        '            "expected_value": {"type": ["string", "null"], "default": ""},\n'
        '            "expected_error_message": {"type": ["string", "null"], "default": ""},\n'
        '            "description": {"type": ["string", "null"], "default": ""}\n'
        '          }\n'
        '        }\n'
        '      }\n'
        '    }\n'
        '  }\n'
        "}"
    )
    r_schema.font.name = 'Consolas'
    r_schema.font.size = Pt(10)
    r_schema.font.color.rgb = RGBColor(30, 64, 175)

    p_prompt = doc.add_paragraph()
    p_prompt.add_run("4.3. Prompt & Few-shot thực tế gửi cho Gemini AI (chép nguyên văn từ services.py):").bold = True
    p_prompt_box = doc.add_paragraph()
    p_prompt_box.paragraph_format.left_indent = Inches(0.4)
    r_prompt_1 = p_prompt_box.add_run(
        "[PROMPT THẬT TRONG SERVICES.PY]:\n"
        "Bạn là Chuyên gia Kiểm thử Tự động hóa QA Automation Cao cấp (Senior QA Automation Engineer).\n"
        "Nhiệm vụ của bạn là phân tích cấu trúc DOM trang web mục tiêu và tự động sinh ra các kịch bản kiểm thử E2E (End-to-End) đa bước chuẩn xác.\n\n"
        "ĐỊA CHỈ TRANG WEB MỤC TIÊU: {url}\n"
        "DANH SÁCH PHẦN TỬ DOM THỰC TẾ TRÍCH XUẤT TỪ TRANG: {json.dumps(extracted_elements, indent=2, ensure_ascii=False)}\n\n"
        "FEW-SHOT VÍ DỤ MẪU (CHUẨN ĐỊNH DẠNG ĐẦU RA THEO SRS 3.3):\n"
        "[\n"
        "  {\n"
        '    "name": "TC-001: Đăng nhập thành công với tài khoản hợp lệ",\n'
        '    "severity": "CRITICAL",\n'
        '    "priority": "P1",\n'
        '    "description": "Xác thực luồng đăng nhập thành công đưa người dùng vào trang quản trị sản phẩm",\n'
        '    "steps": [\n'
        '      {"step_order": 1, "action_type": "navigate", "target_selector": "{url}", "input_value": "", "assertion_type": "assert_url_contains", "expected_value": "{urlparse(url).netloc}", "description": "Mở trang đăng nhập mục tiêu"},\n'
        '      {"step_order": 2, "action_type": "fill", "target_selector": "[data-test=\\"username\\"]", "input_value": "{{username}}", "assertion_type": "assert_visible", "expected_value": "", "description": "Nhập tên đăng nhập chuẩn"},\n'
        '      {"step_order": 3, "action_type": "fill", "target_selector": "[data-test=\\"password\\"]", "input_value": "{{password}}", "assertion_type": "assert_visible", "expected_value": "", "description": "Nhập mật khẩu kiểm thử"},\n'
        '      {"step_order": 4, "action_type": "click", "target_selector": "[data-test=\\"login-button\\"]", "input_value": "", "assertion_type": "assert_url_contains", "expected_value": "inventory", "description": "Nhấn nút đăng nhập và kiểm chứng chuyển hướng thành công"}\n'
        "    ]\n"
        "  },\n"
        "  {\n"
        '    "name": "TC-002: Đăng nhập thất bại khi để trống mật khẩu",\n'
        '    "severity": "HIGH",\n'
        '    "priority": "P2",\n'
        '    "description": "Kiểm tra hệ thống hiển thị thông báo lỗi khi người dùng chỉ nhập username và bỏ trống password",\n'
        '    "steps": [\n'
        '      {"step_order": 1, "action_type": "navigate", "target_selector": "{url}", "input_value": "", "assertion_type": "assert_url_equals", "expected_value": "{url}", "description": "Truy cập biểu mẫu đăng nhập"},\n'
        '      {"step_order": 2, "action_type": "fill", "target_selector": "[data-test=\\"username\\"]", "input_value": "{{username}}", "assertion_type": "assert_visible", "expected_value": "", "description": "Nhập tên người dùng"},\n'
        '      {"step_order": 3, "action_type": "click", "target_selector": "[data-test=\\"login-button\\"]", "input_value": "", "assertion_type": "assert_visible", "expected_value": "", "description": "Nhấn nút đăng nhập mà không nhập mật khẩu"},\n'
        '      {"step_order": 4, "action_type": "wait_for_selector", "target_selector": "[data-test=\\"error\\"]", "input_value": "", "assertion_type": "assert_text_contains", "expected_value": "Password is required", "description": "Xác nhận thông báo lỗi bắt buộc nhập mật khẩu xuất hiện"}\n'
        "    ]\n"
        "  }\n"
        "]\n\n"
        "QUY TẮC BẮT BUỘC:\n"
        "1. KHÔNG XÉ VỤN LUỒNG: Tuyệt đối KHÔNG tách luồng thành các test case đơn lẻ 1 bước. Mỗi kịch bản phải là một chuỗi hành trình nghiệp vụ hoàn chỉnh (E2E).\n"
        "2. TIỀN ĐỀ ĐĂNG NHẬP: Các kịch bản kiểm tra chức năng nội bộ (giỏ hàng, thanh toán, cài đặt...) phải bao gồm chuỗi bước đăng nhập hoàn chỉnh ở đầu.\n"
        "3. BẢO MẬT BIẾN GIỮ CHỖ: Sử dụng biến giữ chỗ {{username}} và {{password}}, không hardcode mật khẩu thật.\n"
        "4. SELECTOR THỰC TẾ: Bắt buộc sử dụng đúng các selector có trong danh sách phần tử DOM đã cào ở trên (ưu tiên data-test, data-testid, id).\n"
        "5. SỐ LƯỢNG KỊCH BẢN: Sinh từ 6 đến 8 kịch bản E2E thực tế (gồm luồng chuẩn, luồng dữ liệu biên, và luồng kiểm tra thông báo lỗi).\n"
        "CHỈ TRẢ VỀ DUY NHẤT CHUỖI JSON ARRAY HỢP LỆ, KHÔNG BỌC TRONG MARKDOWN, KHÔNG CÓ LỜI DẪN.\n\n"
    )
    r_prompt_1.font.name = 'Consolas'
    r_prompt_1.font.size = Pt(9.5)
    r_prompt_1.font.bold = True
    r_prompt_1.font.color.rgb = RGBColor(15, 23, 42)

    r_prompt_rule6 = p_prompt_box.add_run(
        "[QUY TẮC THẨM ĐỊNH CẤP 2 TRONG evaluate_generated_testcase()]: Mọi target_selector trên trang ban đầu phải khớp tập selector trong scanned_elements_json. Khi gặp bước navigate sang URL khác hoặc bước click/press_key kèm assertion thay đổi URL sang trang mới khác với URL đã quét, hệ thống chuyển on_scanned_page = False để không ép dò DOM trang đầu cho các bước ở trang sau."
    )
    r_prompt_rule6.font.name = 'Consolas'
    r_prompt_rule6.font.size = Pt(9.5)
    r_prompt_rule6.font.bold = True
    r_prompt_rule6.font.color.rgb = RGBColor(30, 64, 175)

    p_rubric = doc.add_paragraph()
    p_rubric.add_run("4.4. Khung đánh giá chất lượng test case do AI sinh (AI Evaluation Rubric & Measurement Methodology):").bold = True
    p_rubric.add_run("\nHệ thống thiết lập khung đánh giá chất lượng gồm 6 chỉ số định lượng kèm phương pháp đo lường thực tế trên 3 website thử nghiệm chuẩn hóa (Web Demo nội bộ, SauceDemo, The-Internet) với ")
    p_rubric.add_run("quy mô 3 website × 10 lần đo độc lập = 30 phiên sinh (mô hình chính gemini-3.5-flash-lite kèm chuỗi dự phòng; ước tính 2.100–2.700 tokens/request, tối đa 90 requests/ngày kể cả Retry chiếm 6% hạn mức 1.500 RPD và dưới 15 RPM):").bold = True

    ai_rubric_headers = ["Chỉ số đo lường (Metric)", "Công thức tính toán", "Mục tiêu (Benchmark)", "Phương pháp đo lường & Tiêu chí nghiệm thu thực tế"]
    ai_rubric_data = [
        ["1. Tỷ lệ tuân thủ Schema\n(Schema Conformance Rate)", 
         "(Số phản hồi khớp 100% JSON Schema / Tổng số lần gọi API) * 100", 
         ">= 95.0%", 
         "Đo trên 3 website mục tiêu (Web Demo nội bộ, SauceDemo, The-Internet); mỗi website thực hiện sinh 10 lần đo độc lập (**thống nhất tổng 30 phiên sinh test độc lập**); kiểm tra tính hợp lệ bằng Pydantic Validator."],
        ["2. Tỷ lệ kịch bản chạy được\n(Executability / Dry-run Rate)", 
         "(Số kịch bản Playwright nạp & chạy được không lỗi cú pháp / Tổng test AI sinh) * 100", 
         ">= 85.0%", 
         "Playwright nạp kịch bản chạy trong môi trường sandbox; đếm số test vượt qua bước tìm selector đầu tiên mà không gặp SelectorTimeout (**ghi nhận trường dry_run_status trong AIEvaluationLog**)."],
        ["**3. Tỷ lệ kịch bản chạy thành công bước đầu\n(Initial Execution Success Rate)**", 
         "**(Số kịch bản cú pháp hợp lệ & chạy thành công bước đầu / Tổng kịch bản thực thi) * 100**", 
         "**>= 75.0%**", 
         "**Đo lường tỷ lệ kịch bản có cú pháp hợp lệ và Playwright thực thi thành công bước đầu trên các website chuẩn (không gặp lỗi selector timeout hay syntax error). Lưu ý: Không dùng bộ test viết tay làm ground-truth cho chỉ số này; bộ test viết tay của QA chỉ dùng cho Chỉ số 6 về so sánh độ bao phủ và tốc độ.**"],
        ["4. Độ bao phủ phần tử tương tác\n(Interactive Element Coverage)", 
         "(Số phần tử tương tác xuất hiện trong test / Tổng phần tử tương tác trên DOM) * 100", 
         ">= 70.0%", 
         "Trích xuất danh sách selector trong 30 phần tử DOM đã cào (lưu trường **scanned_elements_json**); đếm tỷ lệ phần tử được kích hoạt hoặc kiểm chứng trong các TestStep của bộ test sinh ra."],
        ["5. Thời gian sinh kịch bản\n**(Generation Latency - 30 phiên đo)**", 
         "Đo độc lập từ lúc bấm 'Sinh Test' đến khi lưu CSDL (tính Mean & Max trên **30 phiên sinh**)", 
         "**Luồng chuẩn: TB 12–18s, Max <= 25.0s (NFR-7)\nCó Retry (<=2 lần): Max <= 95.0s**", 
         "Đo đạc tự động qua timestamp ghi trong bảng AIGenerationJob (từ lúc tạo job **QUEUED** đến lúc cập nhật trạng thái **COMPLETED**). **Luồng chuẩn (1 lượt gọi thành công) đạt <= 25.0s; nếu kích hoạt Retry tối đa 2 lần (timeout 35s/lần + delay 3s) thì tổng thời gian tối đa <= 95.0s.**"],
        ["6. So sánh đối chứng với Test viết tay\n(Manual QA Comparison)", 
         "So sánh thời gian tạo, độ bao phủ lỗi và khả năng tái sử dụng so với QA làm thủ công", 
         "Nhanh hơn gấp 8 - 10 lần", 
         "Đo đối chứng thực tế: **Bộ test viết tay của QA chỉ dùng để so sánh đối chứng độ bao phủ và thời gian tạo test với AI** (02 người gồm 1 kỹ sư QA và 1 sinh viên cùng viết 5 test case hoàn chỉnh cho các trang của SauceDemo; so sánh thời gian hoàn thành). Toàn bộ số liệu thực nghiệm được lấy từ các job quét và chạy thật trên hệ thống, **không lấy từ bộ dữ liệu seed minh họa**."]
    ]
    create_styled_table(doc, ai_rubric_headers, ai_rubric_data, [Inches(1.7), Inches(1.6), Inches(1.2), Inches(2.5)])

    p_seed_note = doc.add_paragraph()
    p_seed_note.add_run("Lưu ý về Dữ liệu Nền (Baseline Seed), Phân tách model_name & Nguồn Quota Free Tier: ").bold = True
    p_seed_note.add_run("Bộ dữ liệu seed (demo_seed.json / nexus_ai_seed_mysql.sql) chỉ lưu dữ liệu nền (5 tài khoản mẫu, 4 dự án hoạt động + 1 dự án lưu trữ thùng rác và 18 kịch bản nền ACTIVE do người viết); không chứa AIGenerationJob, AIEvaluationLog, TestRun hay TestResult dựng tay. ").bold = True
    p_seed_note.add_run("Mọi phiên sinh test AI và kết quả thực thi TestRun/TestResult đều được hệ thống tạo ra khi chạy thật qua Playwright và Gemini API, ").bold = False
    p_seed_note.add_run("được phân tách riêng theo trường AIGenerationJob.model_name (tách biệt lượt chạy của gemini-3.5-flash-lite với các mô hình dự phòng nếu có). Thông số quota Free Tier (15 RPM / 1.500 RPD) được đối chiếu theo tài liệu Google AI Studio Rate Limits (tra cứu tháng 11/2026).").bold = True

    p_hitl = doc.add_paragraph()
    p_hitl.add_run("4.5. Cơ chế kiểm duyệt Human-in-the-Loop (HITL) & Bảo toàn dữ liệu đánh giá:").bold = True
    p_hitl.add_run("\n• 100% kịch bản do AI sinh ra ban đầu được gắn trạng thái DRAFT (Nháp) và liên kết với AIGenerationJob qua khóa ngoại ")
    p_hitl.add_run("generation_job_id").bold = True
    p_hitl.add_run(".\n• Kỹ sư QA kiểm duyệt trên giao diện: có thể bấm Duyệt (Approve), Chỉnh sửa selector/bước (Modify) hoặc Từ chối (Reject).\n• ")
    p_hitl.add_run("Xử lý từ chối & Chuyển sang ARCHIVED: Khi QA Lead hoặc Project Owner bấm Từ chối (Reject) kịch bản DRAFT (do lỗi selector Cấp 2 không sửa, lỗi Cấp 4 Dry-run hoặc trùng lặp) hoặc lưu trữ kịch bản cũ, hệ thống chuyển trạng thái sang ARCHIVED ('Lưu vết, không bị xóa' thay vì xóa vật lý CASCADE) để bảo toàn bản ghi AIEvaluationLog (review_status = 'REJECTED') và tăng trường rejected_count trong AIGenerationJob, giữ chính xác tỷ lệ chấp thuận AI (approved_count / generated_count).\n").bold = True
    p_hitl.add_run("• Đa dạng hóa thẻ kiểm định 5 cấp độ: Hệ thống tính toán chỉ số độc lập cho từng kịch bản (không dùng chung một thông số sao chép). Thiết kế 2 kịch bản trượt kiểm duyệt mẫu (1 kịch bản trượt Cấp 2 do selector không có trong DOM quét được, 1 kịch bản trượt Cấp 4 do chạy thử Dry-run thất bại) nhằm minh chứng cơ chế sàng lọc chất lượng AI hoạt động hiệu quả.\n").bold = True
    p_hitl.add_run("• Khóa nút tác vụ: Nút 'Phê duyệt' tự động ẩn đối với các thẻ kịch bản đã ở trạng thái ACTIVE hoặc ARCHIVED để ngăn ngừa thao tác trùng lặp.\n").bold = True
    p_hitl.add_run("• Giao diện cung cấp nút 'Duyệt tất cả' (Approve All) để chuyển nhanh toàn bộ kịch bản DRAFT sang ACTIVE chỉ với 1 thao tác.\n")
    p_hitl.add_run("• Chỉ các kịch bản ACTIVE mới được nạp vào các phiên chạy kiểm thử TestRun.")

    # Module 5: Worker nền
    doc.add_heading("Module 5: Thực Thi Kiểm Thử Bất Đồng Bộ Với ThreadPoolExecutor (DB-Backed Worker Engine)", level=2)
    p = doc.add_paragraph()
    p.add_run("Để giải phóng luồng HTTP của máy chủ web và vận hành ổn định trên hạ tầng miễn phí, ")
    p.add_run("NexusAI thiết kế kiến trúc thực thi bất đồng bộ bằng Python ThreadPoolExecutor kết hợp lưu trạng thái, giới hạn luồng, timeout và tín hiệu hủy trực tiếp trong CSDL:").bold = True
    m5_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m5_data = [
        ["**FR-5.1**", "**Kiến trúc Asynchronous Non-blocking**", "**Hệ thống**", "**Must Have**", "**Khi bấm 'Chạy Kiểm Thử', Django API tạo bản ghi TestRun (status QUEUED) trong CSDL, đẩy tác vụ vào ThreadPoolExecutor (giới hạn luồng đồng thời) và trả về ngay HTTP 202 (<200ms); giải phóng thread xử lý HTTP.**"],
        ["**FR-5.2**", "**Lưu trạng thái & phục hồi trên CSDL**", "**Hệ thống**", "**Must Have**", "**Toàn bộ trạng thái (QUEUED/RUNNING/COMPLETED/FAILED/CANCELLED), tiến độ %, running_tests, logs_json và tín hiệu hủy cancel_requested được lưu trực tiếp trong CSDL (không chỉ giữ trong RAM); khi máy chủ khởi động lại, hook đối soát tự động cập nhật các phiên RUNNING/CRAWLING/GENERATING bị gián đoạn sang FAILED và tái xếp hàng cả TestRun lẫn AIGenerationJob còn ở trạng thái QUEUED.**"],
        ["**FR-5.3**", "**Cô lập luồng Playwright và Kiểm soát Timeout**", "**Hệ thống**", "**Must Have**", "**Mỗi luồng thực thi trong ThreadPoolExecutor khởi tạo phiên sync_playwright() và BrowserContext cô lập; áp dụng timeout đa tầng (10s/bước, 15s navigate, 300s/TestRun, 180s/AI Job) để tránh treo luồng.**"],
        ["**FR-5.4**", "**Thực thi tuần tự TestCase & TestStep**", "**Worker**", "**Must Have**", "**Mỗi phiên TestRun mở duy nhất 1 phiên Playwright Chromium cô lập và duyệt tuần tự từng TestCase, lần lượt chạy từng TestStep (không mở thêm pool luồng con bên trong một TestRun để tiết kiệm RAM trên Render Free); Playwright tương tác phần tử và kiểm tra kết quả assertion.**"],
        ["FR-5.5", "Chụp ảnh màn hình bằng chứng lỗi", "Worker", "Must Have", "Khi một TestStep gặp lỗi (AssertionError, TimeoutError), Playwright tự động chụp ảnh màn hình lưu vào media/screenshots và ghi nhận thông điệp lỗi."],
        ["FR-5.6", "Cập nhật tiến độ Real-time Polling", "Hệ thống", "Must Have", "Worker cập nhật tiến độ (số test đã chạy/tổng số test, running_tests, logs_json) vào CSDL; Frontend gọi API GET /api/test-runs/<id>/status/ định kỳ mỗi 1.5 giây để cập nhật thanh tiến trình 0-100%."],
        ["**FR-5.7**", "**Hủy phiên chạy & Tác vụ AI (DB Cancel Signal)**", "**Owner, QA Lead, QA Eng**", "**Must Have**", "**Cho phép chủ động hủy phiên chạy TestRun (POST /api/test-runs/<id>/cancel/) hoặc tác vụ AI (POST /api/generation-jobs/<id>/cancel/) khi đang QUEUED/RUNNING/CRAWLING/GENERATING (nếu đã kết thúc trả về 409 Conflict). Nếu TestRun còn QUEUED, API hủy ngay sang CANCELLED và đánh ERROR các ca chưa chạy; nếu đang RUNNING, API chỉ ghi `cancel_requested=True` vào CSDL để worker hoàn tất ca đang chạy dở (tránh trùng TestResult và lệch error_tests), tự ghi TestResult ERROR cho ca còn lại và chuyển sang CANCELLED.**"],
        ["**FR-5.8**", "**Điều phối chạy đồng thời & Giới hạn luồng**", "**Hệ thống**", "**Must Have**", "**ThreadPoolExecutor giới hạn tối đa 4 TestRun song song và 2 AI Job song song, mỗi phiên khởi tạo BrowserContext cô lập hoàn toàn. Khi có >= 2 yêu cầu TestRun gửi cùng lúc: (1) Nếu cùng một dự án đã có phiên ở trạng thái QUEUED hoặc RUNNING, phiên mới được giữ trạng thái QUEUED và tự động xếp hàng tuần tự FIFO trong CSDL để tự động kích hoạt ngay khi phiên trước hoàn tất; (2) Nếu thuộc các dự án khác nhau và còn slot luồng rảnh (trong giới hạn 4 TestRun), hệ thống thực thi song song độc lập.**"]
    ]
    create_styled_table(doc, m5_headers, m5_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    # Module 6: Quản lý phiên chạy & kết quả
    doc.add_heading("Module 6: Quản Lý Phiên Chạy & Báo Cáo Kết Quả (TestRun & TestResult)", level=2)
    p = doc.add_paragraph()
    p.add_run("Hệ thống quản lý phiên chạy và kết quả kiểm thử theo mô hình phân tách chuyên nghiệp giữa TestRun (Phiên) và TestResult (Chi tiết):")
    m6_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m6_data = [
        ["FR-6.1", "Bản ghi phiên chạy (TestRun)", "Hệ thống", "Must Have", "Lưu trữ phiên chạy: run_code (mã phiên duy nhất), dự án, **người kích hoạt triggered_by (liên kết User 1-N TestRun qua triggered_by_id)**, **trigger_type (ENUM: MANUAL | API — chỉ hỗ trợ kích hoạt thủ công từ giao diện hoặc qua REST API; không thuộc phạm vi lập lịch định kỳ tự động)**, trạng thái enum (**QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED**), thời lượng tổng, số test Pass/Fail/Error. **Quy tắc trạng thái: Phiên chạy thực thi hết danh sách kịch bản mang trạng thái COMPLETED (kể cả khi có test con FAILED); trạng thái FAILED chỉ áp dụng cho sự cố hạ tầng (worker lỗi, timeout phiên > 300s theo NFR-5); trạng thái CANCELLED khi người dùng chủ động hủy phiên (FR-5.7).**"],
        ["FR-6.2", "Kết quả chi tiết (TestResult)", "Hệ thống", "Must Have", "Mỗi TestCase tạo một TestResult con: test_run_id, test_case_id, status (**PASSED, FAILED, ERROR**), duration, error_message, failed_step_number, screenshot_path, **trace_path (lưu đường dẫn file trace Playwright)**, step_results_log (lưu snapshot các bước)."],
        ["FR-6.3", "Bảo toàn toàn vẹn lịch sử", "Hệ thống", "Must Have", "Mọi lần chạy đều tạo phiên TestRun mới; tuyệt đối không ghi đè dữ liệu của các lần chạy trước, cho phép truy cứu toàn diện."],
        ["FR-6.4", "Báo cáo kiểm thử tương tác trên Web", "Project Member", "Must Have", "Báo cáo hiển thị trực tiếp trên giao diện web với biểu đồ phân bổ trạng thái, danh sách kịch bản chi tiết, thời gian chạy từng bước và phóng to ảnh chụp màn hình lỗi."],
        ["**FR-6.5**", "**Xuất báo cáo CSV (Export)**", "**Project Member**", "**Should Have**", "**Hỗ trợ xuất báo cáo kết quả kiểm thử sang định dạng CSV (.csv chuẩn UTF-8 BOM, thay thế Excel/PDF) qua API GET /api/reports/<run_id>/export-csv/ (hoặc /api/reports/export/?run_id=<id>) phục vụ lưu trữ ngoại tuyến và mở trực tiếp trên Excel/Google Sheets.**"]
    ]
    create_styled_table(doc, m6_headers, m6_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    # Module 7: Dashboard
    doc.add_heading("Module 7: Dashboard Báo Cáo & Phân Tích Thống Kê (Dashboard & Analytics)", level=2)
    m7_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m7_data = [
        ["FR-7.1", "Thẻ chỉ số tổng quan (KPI Cards)", "Project Member", "Must Have", "Hiển thị tổng số dự án, tổng test cases, tổng phiên chạy TestRun, tỷ lệ Pass Rate trung bình của hệ thống."],
        ["FR-7.2", "Biểu đồ trạng thái thực thi", "Project Member", "Must Have", "Biểu đồ Donut Chart phân tích tỷ lệ: Passed vs Failed vs Error trong phiên chạy gần nhất."],
        ["FR-7.3", "Biểu đồ phân bổ mức độ nghiêm trọng", "Project Member", "Must Have", "Biểu đồ Bar Chart phân loại kịch bản theo Severity (Critical, High, Medium, Low)."],
        ["FR-7.4", "Biểu đồ xu hướng chất lượng", "Project Member", "Must Have", "Biểu đồ đường Line Chart thể hiện diễn biến tỷ lệ kiểm thử thành công qua 10 phiên TestRun gần nhất."],
        ["FR-7.5", "Chỉ số hiệu quả AI (AI Acceptance)", "Project Member", "Must Have", "Thống kê tỷ lệ AI Acceptance Rate (Số kịch bản AI sinh được QA duyệt / Tổng số kịch bản AI sinh)."]
    ]
    create_styled_table(doc, m7_headers, m7_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    # Module 8: Settings
    doc.add_heading("Module 8: Quản Trị Hệ Thống & Giám Sát Hạ Tầng (Settings & Admin)", level=2)
    m8_headers = ["Mã Yêu Cầu", "Tên chức năng", "Vai trò", "Mức ưu tiên", "Mô tả chi tiết yêu cầu kỹ thuật"]
    m8_data = [
        ["FR-8.1", "Trang quản trị Django Admin", "Admin", "Must Have", "Cung cấp trang quản trị bảo mật cho Quản trị viên (Admin) quản lý User, UserProfile, Group, Permissions."],
        ["**FR-8.2**", "**Giám sát trạng thái hạ tầng**", "**Admin**", "**Must Have**", "**Trang Settings hiển thị tình trạng kết nối thời gian thực của ThreadPoolExecutor Workers (giới hạn luồng, timeout), Hàng đợi & Trạng thái CSDL, Playwright Engine, Gemini AI (chính gemini-3.5-flash-lite kèm chuỗi mô hình dự phòng) và CSDL bền vững MySQL 8.0.**"],
        ["FR-8.3", "Bảo mật cấu hình & SSRF Whitelist", "Admin", "Must Have", "Khóa API Gemini, FERNET_KEY và Secret Key lưu an toàn trong file .env; **chốt cấu hình SSRF Whitelist (SSRF_ALLOWED_HOSTS) tập trung tại settings.py và biến môi trường .env do Admin quản trị hạ tầng thiết lập; màn hình Settings chỉ hiển thị danh sách này ở chế độ chỉ đọc (read-only) để giám sát an toàn mạng (chỉ khai báo hostname nội bộ nghiệp vụ như web-demo-app.internal; TUYỆT ĐỐI không đưa localhost/127.0.0.1 hay website công khai vào whitelist).**"]
    ]
    create_styled_table(doc, m8_headers, m8_data, [Inches(1.0), Inches(1.6), Inches(1.0), Inches(0.9), Inches(2.4)])

    # Section 4: Yêu cầu phi chức năng
    doc.add_heading("4. Yêu cầu phi chức năng (Non-Functional Requirements – Định lượng cụ thể)", level=1)
    p = doc.add_paragraph()
    p.add_run("Các yêu cầu phi chức năng được định lượng bằng các chỉ số kỹ thuật cụ thể:")
    nfr_headers = ["Mã NFR", "Nhóm yêu cầu", "Chỉ số định lượng & Tiêu chuẩn kỹ thuật"]
    nfr_data = [
        ["NFR-1", "Hiệu năng phản hồi Web View", "Thời gian phản hồi của các request HTTP thông thường (Tạo dự án, Tạo kịch bản, Gửi yêu cầu chạy test) đạt dưới 200ms nhờ cơ chế chuyển xử lý nặng sang Worker nền."],
        ["NFR-2", "Giới hạn quét phần tử DOM", "Số lượng phần tử tương tác trích xuất tối đa trong một lần quét: 30 elements; lọc bỏ các script, style và phần tử ẩn."],
        ["NFR-3", "Kiểm soát Timeout từng bước", "Timeout tối đa cho mỗi thao tác TestStep (click, fill, wait_for_selector): 10 giây; quá 10s tự động đánh dấu FAILED và chụp ảnh lỗi."],
        ["NFR-4", "Kiểm soát Timeout từng kịch bản", "Timeout tối đa cho toàn bộ một kịch bản TestCase: 45 giây; ngăn ngừa vòng lặp vô tận."],
        ["NFR-5", "Kiểm soát Timeout toàn phiên chạy", "Timeout tối đa cho toàn bộ một phiên chạy TestRun: 300 giây (5 phút); nếu quá giờ tự động dừng worker an toàn."],
        ["**NFR-6**", "**Khả năng chạy song song**", "**ThreadPoolExecutor giới hạn tối đa 4 luồng thực thi TestRun và 2 luồng sinh AI song song với BrowserContext cô lập; các phiên cùng dự án xếp hàng tuần tự FIFO trong CSDL (FR-5.8).**"],
        ["**NFR-7**", "**Thời gian AI sinh kịch bản**", "**Luồng chuẩn (1 lượt gọi Gemini 3.5 Flash-Lite thành công, không retry): thời gian trích xuất DOM, gọi API và lưu CSDL đạt trung bình 12–18 giây, tối đa <= 25 giây. Trường hợp lỗi JSON Schema kích hoạt tự sửa Retry tối đa 2 lần hoặc tự động chuyển sang mô hình dự phòng theo thứ tự (gemini-3.5-flash-lite -> gemini-2.5-flash-lite -> gemini-2.5-flash -> gemini-2.0-flash, timeout 35s/lần gọi); tổng timeout tối đa của AI Job <= 180 giây.**"],
        ["NFR-8", "Phòng chống SSRF & Whitelist", "Chặn các request trỏ tới IP loopback (127.0.0.1, ::1), IP private subnet RFC 1918 (10.x, 172.16-31.x, 192.168.x) và cloud metadata (169.254.169.254). **Cấu hình SSRF Whitelist tập trung tại settings.py / .env, chỉ khai báo hostname nội bộ nghiệp vụ (web-demo-app.internal), TUYỆT ĐỐI KHÔNG chứa localhost/127.0.0.1; kiểm tra an toàn trước khi lưu dự án, trước mỗi lần chạy, trước mỗi bước navigate và sau chuyển hướng (page.route + page.url).**"],
        ["NFR-9", "Kiểm soát Schema AI nghiêm ngặt", "Dữ liệu từ Gemini API phải vượt qua bộ kiểm tra Pydantic JSON Schema Validator; cơ chế Retry tối đa 2 lần kèm feedback lỗi trước khi chuyển mô hình dự phòng hoặc ghi thất bại vào CSDL."],
        ["**NFR-10**", "**CSDL Bền vững (TiDB Cloud Starter)**", "**Sử dụng duy nhất CSDL bền vững TiDB Cloud Starter (tương thích MySQL 8.0 qua DATABASE_URL với TLS VERIFY_IDENTITY, cổng 4000), bảo đảm toàn vẹn tham chiếu khóa ngoại ACID và không mất dữ liệu khi máy chủ khởi động lại.**"]
    ]
    create_styled_table(doc, nfr_headers, nfr_data, [Inches(1.1), Inches(1.8), Inches(3.8)])

    # Section 5: Danh mục URL & Endpoints
    doc.add_heading("5. Danh mục Chi tiết Danh sách URL & API Endpoints", level=1)
    p = doc.add_paragraph()
    p.add_run("Bảng ma trận đặc tả toàn bộ các địa chỉ URL Web Views và RESTful API Endpoints của NexusAI:")
    
    url_headers = ["Phương thức", "Đường dẫn URL Endpoint", "Tên View / Handler", "Phân quyền", "Mô tả nghiệp vụ"]
    url_data = [
        ["GET", "/auth/", "auth_view", "Public", "Hiển thị trang đăng nhập hệ thống"],
        ["POST", "/auth/", "auth_view", "Public", "Xử lý xác thực tài khoản (username/email) và khởi tạo session"],
        ["GET/POST", "/logout/", "logout_view", "Authenticated", "Hủy phiên làm việc và đăng xuất"],
        ["GET", "/dashboard/", "dashboard_view", "Authenticated", "Bảng điều khiển trung tâm và thẻ KPI tổng hợp"],
        ["GET/POST", "/projects/", "projects_view", "Authenticated", "Danh sách dự án và tạo mới dự án kiểm thử (người tạo là Owner; kiểm tra SSRF URL)"],
        ["GET", "/projects/<id>/", "project_detail_view", "Project Member", "Xem chi tiết dự án, danh sách test case và thành viên"],
        ["POST", "/projects/<id>/update/", "update_project_view", "Project Owner / QA Lead", "Cập nhật thông tin dự án, URL website mục tiêu (lọc SSRF), tài khoản test mã hóa AES-256"],
        ["POST", "/projects/<id>/members/add/", "add_project_member_view", "Project Owner / QA Lead", "Thêm người dùng vào dự án và phân quyền ProjectMember"],
        ["POST/PUT", "/projects/<id>/members/<user_id>/", "update_project_member_role_view", "Project Owner / QA Lead", "Thay đổi vai trò của thành viên trong dự án (FR-2.4)"],
        ["POST", "/projects/<id>/members/<user_id>/remove/", "remove_project_member_view", "Project Owner / QA Lead", "Xóa thành viên khỏi dự án kiểm thử"],
        ["POST", "/projects/<id>/delete/", "delete_project_view", "Project Owner / QA Lead", "Xóa mềm dự án (is_deleted=True, chuyển vào Thùng rác) — Bắt buộc POST"],
        ["POST", "/projects/<id>/restore/", "restore_project_view", "Project Owner / QA Lead", "Khôi phục dự án đã xóa mềm từ Thùng rác — Bắt buộc POST"],
        ["POST", "/projects/<id>/hard-delete/", "hard_delete_project_view", "Owner / System Admin", "Xóa vĩnh viễn dự án khỏi CSDL (ON DELETE CASCADE) — Bắt buộc POST"],
        ["GET", "/testcases/", "testcases_view", "Project Member", "Xem danh sách kịch bản kiểm thử (lọc theo dự án)"],
        ["GET", "/teststep-designer/", "teststep_designer_view", "Project Member", "Giao diện thiết kế/biên tập kịch bản TestCase và các bước TestStep"],
        ["POST", "/api/testcases/<id>/save/", "api_save_testcase_steps", "QA Lead/Eng", "Lưu cấu trúc chuỗi TestStep và Assertion của kịch bản"],
        ["POST", "/testcases/<id>/delete/", "delete_testcase_view", "QA Lead/Eng", "Lưu trữ kịch bản kiểm thử (chuyển sang ARCHIVED theo FR-4.6, bảo toàn AIEvaluationLog)"],
        ["**GET**", "**/ai-generator/ & /ai-review/**", "**ai_generator_view / ai_review_view**", "**QA Lead/Eng**", "**Giao diện Quét DOM sinh test AI và Kiểm duyệt HITL**"],
        ["**POST**", "**/api/quick-scan/**", "**api_quick_scan**", "**QA Lead/Eng**", "**Quét nhanh tối đa 30 phần tử DOM tương tác trên URL mục tiêu (có SSRF Guard)**"],
        ["**POST**", "**/api/ai/scan-and-generate/ (hoặc /api/ai-generate/)**", "**api_ai_generate**", "**QA Lead/Eng**", "**Kiểm tra SSRF, đẩy job quét DOM & sinh test vào ThreadPoolExecutor (lưu CSDL)**"],
        ["**GET**", "**/api/generation-jobs/<id>/status/**", "**api_generation_job_status**", "**Project Member**", "**AJAX tra cứu tiến độ quét DOM và sinh test case từ CSDL**"],
        ["**POST**", "**/api/generation-jobs/<id>/cancel/**", "**api_cancel_ai_job**", "**QA Lead/Eng**", "**Hủy tác vụ AI đang chạy, ghi cancel_requested=True vào CSDL (409 nếu đã kết thúc)**"],
        ["POST", "/api/ai/cases/<id>/approve/ (hoặc /api/approve-case/)", "api_approve_case", "QA Lead / Owner", "Phê duyệt kịch bản DRAFT: Duyệt (Approve), Sửa (Modify), Từ chối (Reject chuyển ARCHIVED)"],
        ["**POST / GET**", "**/api/testcases/<id>/dry-run/ & /api/testcases/<id>/dry-run/status/**", "**api_dry_run_case / status**", "**QA Lead/Eng**", "**Đẩy Dry-run Cấp 4 vào ThreadPoolExecutor (trả 202) và polling trạng thái từ CSDL**"],
        ["**POST**", "**/api/test-runs/create/ (hoặc /api/run-tests/)**", "**api_run_tests**", "**QA Lead/Eng**", "**Kiểm tra SSRF, tạo TestRun (QUEUED/RUNNING), điều phối ThreadPoolExecutor (FR-5.8)**"],
        ["**POST**", "**/api/test-runs/<id>/cancel/**", "**api_cancel_test_run**", "**Owner, QA Lead, QA Eng**", "**Hủy phiên chạy TestRun qua DB cancel_requested=True, trả 409 nếu đã kết thúc (FR-5.7)**"],
        ["**GET**", "**/api/test-runs/<id>/status/**", "**api_test_run_status**", "**Project Member**", "**AJAX Polling tra cứu tiến độ thực thi thời gian thực đọc từ CSDL (0-100%)**"],
        ["GET", "/realtime-runner/ & /history/ & /reports/", "realtime_runner / history / reports", "Project Member", "Thực thi real-time, tra cứu lịch sử TestRun và báo cáo chi tiết TestResult"],
        ["**GET**", "**/media/<path>**", "**serve_protected_media**", "**Authenticated (Member / Admin)**", "**Phục vụ ảnh chụp màn hình lỗi (yêu cầu đăng nhập + kiểm tra quyền dự án; tên file gắn UUID ngẫu nhiên)**"],
        ["**GET**", "**/api/reports/<id>/export-csv/ (hoặc /api/reports/export/)**", "**export_test_report**", "**Project Member**", "**Xuất báo cáo kết quả kiểm thử sang định dạng CSV UTF-8 BOM thay thế Excel/PDF (FR-6.5)**"],
        ["**GET**", "**/api/health/**", "**api_health_check**", "**Public / Admin**", "**Giám sát trạng thái hoạt động thực tế của hạ tầng (DB, ThreadPoolExecutor, Gemini Fallback, Playwright)**"],
        ["GET", "/analytics/", "analytics_view", "Project Member", "Biểu đồ phân tích Pass/Fail, Severity và xu hướng chất lượng"],
        ["GET", "/iam/ & /super-admin/ & /settings/", "iam / super_admin / settings", "Admin", "**Quản trị người dùng hệ thống (/iam/, /super-admin/) và giám sát hạ tầng, SSRF Whitelist chỉ đọc (/settings/)**"]
    ]
    create_styled_table(doc, url_headers, url_data, [Inches(0.9), Inches(2.2), Inches(1.4), Inches(1.1), Inches(2.3)])

    # Section 6: Kế hoạch tự kiểm thử
    doc.add_heading("6. Kế hoạch kiểm thử chính hệ thống NexusAI (Self-Testing & Verification)", level=1)
    p = doc.add_paragraph()
    p.add_run("Hệ thống NexusAI được kiểm thử tự động thông qua bộ Unit Test và Integration Test bao quát các thành phần trọng yếu:")
    test_plan_headers = ["Hạng mục kiểm thử", "Mục tiêu & Phương pháp kiểm chứng", "Công cụ / Bộ Test", "Kết quả kỳ vọng"]
    test_plan_data = [
        ["1. Unit Test Validator JSON Schema", 
         "Kiểm tra bộ xác thực Pydantic với các ca thử nghiệm: thiếu trường bắt buộc, action_type không hợp lệ, assertion sai cú pháp, JSON bị cắt cụt.", 
         "Python unittest / pytest", 
         "Phát hiện và từ chối các phản hồi sai cấu trúc; tự động kích hoạt cơ chế Retry 2 lần kèm thông báo lỗi."],
        ["2. Unit Test Module Chặn SSRF & Whitelist", 
         "Kiểm tra bộ lọc an toàn URL với các địa chỉ độc hại: 127.0.0.1, 10.0.0.1, 192.168.1.1, 169.254.169.254, DNS rebinding và kiểm tra Redirect URL. Đồng thời kiểm tra Whitelist cho phép truy cập Web demo nội bộ.", 
         "Python unittest & mock DNS", 
         "Các URL nội bộ ngoài Whitelist và các chuyển hướng độc hại bị chặn đứng ngay lập tức, trả về HTTP 400 Bad Request; Web demo nội bộ trong Whitelist được truy cập bình thường."],
        ["3. Unit Test Động cơ Assertion", 
         "Kiểm tra độc lập 8 hàm assertion (visible, not_visible, text_equals, text_contains, url_contains, value_equals...) trên trang HTML giả lập.", 
         "Playwright Test Runner / pytest-playwright", 
         "Các hàm assertion bắt đúng trạng thái; khi sai ném đúng AssertionError và chụp ảnh màn hình lưu trữ."],
        ["4. Integration Test ThreadPoolExecutor & DB State", 
         "Kiểm tra vòng đời tác vụ nền: Queued -> Running -> Cancel Signal trong CSDL -> Timeout -> Reconcile khi restart và xếp hàng FIFO FR-5.8.", 
         "Django TestCase & Mock", 
         "Trạng thái & tín hiệu hủy bảo toàn trong CSDL, giới hạn luồng hoạt động đúng, hủy phiên đã kết thúc trả 409 Conflict."]
    ]
    create_styled_table(doc, test_plan_headers, test_plan_data, [Inches(1.8), Inches(2.0), Inches(1.5), Inches(2.1)])

    # Section 7: Phương án triển khai Docker & Render Cloud
    doc.add_heading("7. Phương án triển khai hạ tầng, Docker & Render Cloud", level=1)
    p = doc.add_paragraph()
    p.add_run("Hệ thống NexusAI được đóng gói hoàn chỉnh bằng Docker Compose và cấu hình Render (`render.yaml`) phù hợp cả môi trường Local lẫn Cloud:")
    p.add_run("\n• Cấu trúc 2 Dịch vụ chính (Tối giản, chỉ dùng Web ThreadPoolExecutor + CSDL bền vững):\n")
    p.add_run("  1. Web + ThreadPoolExecutor Service (`nexusai_web`): Chạy máy chủ Django 5.1 qua Gunicorn (`--workers 1 --threads 8 --timeout 120`), tích hợp sẵn Playwright Headless Chromium và ThreadPoolExecutor thực thi nền.\n")
    p.add_run("  2. Database Service Bền vững (`nexusai_db`): ")
    p.add_run("Kết nối trực tiếp TiDB Cloud Starter (tương thích MySQL 8.0, cổng 4000) qua `DATABASE_URL` với TLS VERIFY_IDENTITY (hoặc MySQL 8.0 trong Docker Compose cục bộ).\n").bold = True
    p.add_run("• Lưu ý quan trọng khi cài đặt Playwright Chromium trên máy chủ Linux/Docker: ").bold = True
    p.add_run("Cần bổ sung các thư viện hệ thống cần thiết cho trình duyệt headless bằng lệnh bắt buộc trong Dockerfile: ")
    p.add_run("playwright install --with-deps chromium").bold = True
    p.add_run(" để tránh lỗi thiếu thư viện chia sẻ (libX11, libnss, libgbm...).")

    # Section 8: Tiêu chí nghiệm thu sơ bộ
    doc.add_heading("8. Tiêu chí nghiệm thu sơ bộ (Acceptance Criteria)", level=1)
    doc.add_heading("8.1. Danh mục Tiêu chí nghiệm thu chức năng (AC-01 -> AC-10)", level=2)
    ac_headers = ["Mã AC", "Nội dung tiêu chí nghiệm thu kiểm thử"]
    ac_data = [
        ["AC-01", "Người dùng đăng nhập thành công và được phân quyền chính xác theo **System Role (Admin, User)** và **Project Role (Owner, QA Lead, QA Engineer, Developer, Viewer)**."],
        ["AC-02", "Project Owner có thể thêm/xóa/đổi vai trò thành viên trong dự án thông qua bảng ProjectMember và người dùng chỉ xem được các dự án được cấp quyền."],
        ["AC-03", "Kỹ sư QA tạo được kịch bản TestCase chứa nhiều TestStep tuần tự với đầy đủ **8 loại assertion chuẩn** (**assert_visible, assert_not_visible, assert_text_equals, assert_text_contains, assert_url_contains, assert_url_equals, assert_value_equals, assert_element_count**) và thông điệp lỗi kỳ vọng."],
        ["AC-04", "Khi nhập URL nội bộ trái phép, hệ thống chặn đứng tấn công SSRF ngay lập tức (kể cả sau redirect); đồng thời cho phép truy cập Web demo nội bộ đã được cấu hình trong Whitelist."],
        ["AC-05", "Quá trình quét DOM và gọi Gemini AI được thực hiện bất đồng bộ; phản hồi JSON từ AI được xác thực 100% khớp với JSON Schema quy định; có cơ chế Retry 2 lần khi sai schema."],
        ["AC-06", "Hệ thống hỗ trợ quy trình Human-in-the-Loop để QA phê duyệt kịch bản DRAFT và cung cấp nút 'Duyệt tất cả' để demo nhanh."],
        ["AC-07", "Khi bấm 'Chạy Test', API phản hồi ngay mã 202 trong vòng dưới 200ms; công việc chạy trong ThreadPoolExecutor với trạng thái, timeout và tín hiệu hủy lưu trực tiếp trong CSDL."],
        ["AC-08", "Playwright thực thi tuần tự các TestStep, kiểm tra đúng kết quả assertion; khi có lỗi tự động chụp ảnh màn hình lưu vào media/screenshots."],
        ["AC-09", "Mỗi lần chạy tạo một bản ghi **TestRun** độc lập (trạng thái **QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED**) và các bản ghi con **TestResult** chi tiết (kèm snapshot các bước); bảo toàn toàn bộ lịch sử không bị ghi đè."],
        ["AC-10", "Dashboard hiển thị đầy đủ thẻ KPI, biểu đồ phân bổ Donut, Bar Chart theo mức độ nghiêm trọng và biểu đồ xu hướng chính xác."]
    ]
    create_styled_table(doc, ac_headers, ac_data, [Inches(1.1), Inches(5.6)])

    # Section 8.2: Ma trận truy xuất nguồn gốc (Traceability Matrix) đối chiếu màn hình với FR/NFR
    doc.add_heading("8.2. Ma trận truy xuất nguồn gốc: Đối chiếu Màn hình Giao diện với Yêu cầu Nghiệp vụ (Bảng 7)", level=2)
    p_tm = doc.add_paragraph()
    p_tm.add_run("Bảng ma trận truy xuất nguồn gốc đối chiếu 16 màn hình giao diện hệ thống với các yêu cầu chức năng (FR), phi chức năng (NFR) và vai trò quyền hạn:")

    tm_headers = ["STT", "Màn Hình Giao Diện", "File Mẫu (Template)", "Mã Yêu Cầu SRS", "Chức Năng & Nghiệp Vụ Tương Ứng", "Vai Trò Quyền Hạn"]
    tm_data = [
        ["**01**", "**Đăng nhập hệ thống**", "**auth.html**", "**FR-1.1**, **FR-1.2**\n**NFR-1**", "Xác thực tài khoản người dùng an toàn (Username/Password), quản lý phiên làm việc qua **Django Session** (khớp FR-1.1) và phân quyền truy cập hệ thống.", "**Public / User**"],
        ["**02**", "**Tổng quan (Dashboard)**", "**dashboard.html**", "**FR-7.1**, **FR-7.2**\n**FR-7.4**", "**Hiển thị các thẻ KPI tổng hợp của hệ thống, biểu đồ kết quả phiên gần nhất, phân bổ mức độ nghiêm trọng và đường xu hướng chất lượng; hỗ trợ chế độ xem dữ liệu / rỗng.**", "**Project Member**\n(**Owner, QA, Dev, Viewer**)"],
        ["**03**", "**Quản lý dự án**", "**projects.html**", "**FR-2.1**, **FR-2.2**\n**FR-2.7**", "**Quản lý danh sách không gian dự án kiểm thử, tạo/lọc/tìm kiếm dự án; quản lý Thùng rác xóa mềm (is_deleted=True), khôi phục và xóa vĩnh viễn.**", "**Standard User / Project Member**"],
        ["**04**", "**Chi tiết dự án**", "**project_detail.html**", "**FR-2.2**, **FR-2.3**\n**FR-2.4**, **FR-2.6**", "Cấu hình URL mục tiêu, quản lý thông tin tài khoản kiểm thử mã hóa AES-256 ({{username}}, {{password}}) và phân quyền 5 vai trò thành viên dự án.", "**Project Owner, QA Lead**"],
        ["**05**", "**Quét DOM & Sinh AI**", "**ai_generator.html**", "**FR-4.1**, **FR-4.2**\n**FR-4.3**, **NFR-2**, **NFR-7**", "**Quét DOM trích xuất tối đa 30 phần tử tương tác (loại bỏ thành phần tĩnh/ẩn và phần tử động sau submit), tính độ bao phủ form và gọi Gemini 3.5 Flash-Lite sinh kịch bản JSON Schema.**", "**QA Lead, QA Engineer**"],
        ["**06**", "**Kiểm duyệt kịch bản AI**", "**ai_review.html**", "**FR-4.4**, **FR-4.5**\n**FR-4.6**", "**Thẩm định chất lượng kịch bản AI theo 5 cấp độ và quy trình Human-in-the-Loop theo FR-4.6: cho phép QA Lead/Owner phê duyệt (ACTIVE), chỉnh sửa (Modify) hoặc từ chối chuyển sang ARCHIVED.**", "**QA Lead, Project Owner**"],
        ["**07**", "**Danh sách kịch bản**", "**testcases.html**", "**FR-3.1**, **FR-3.2**\n**FR-3.6**", "**Quản lý danh sách kịch bản kiểm thử đa bước (TestCase), phân loại theo mức độ nghiêm trọng/ưu tiên, gắn thẻ và lọc theo trạng thái DRAFT/ACTIVE/ARCHIVED.**", "**Project Member / QA Lead, QA Eng**"],
        ["**08**", "**Biên tập kịch bản**", "**teststep_designer.html**", "**FR-3.1**, **FR-3.3**\n**FR-3.4**, **FR-3.5**", "Thiết kế chuỗi bước TestStep tuần tự với 8 hành động chuẩn (navigate, click, fill, hover, select_option, press_key, wait_for_selector, scroll) và 8 loại assertion chuẩn; che giấu mật khẩu qua {{password}}.", "**QA Lead, QA Engineer**"],
        ["**09**", "**Thực thi thời gian thực**", "**realtime_runner.html**", "**FR-5.1 -> FR-5.8**\n**NFR-3**, **NFR-5**, **NFR-6**", "**Khởi tạo TestRun chạy bất đồng bộ qua ThreadPoolExecutor, theo dõi tiến độ real-time polling từ CSDL, điều phối chạy đồng thời (FR-5.8), hủy phiên chạy lưu DB (FR-5.7) và chặn chạy khi dự án chưa có kịch bản ACTIVE.**", "**Owner, QA Lead, QA Eng / Member**"],
        ["**10**", "**Lịch sử phiên chạy**", "**history.html**", "**FR-6.1**, **FR-6.3**", "**Lưu vết toàn vẹn lịch sử các phiên chạy TestRun (COMPLETED, FAILED, CANCELLED), hỗ trợ lọc theo trạng thái, tìm kiếm mã phiên và truy xuất báo cáo.**", "**Project Member**"],
        ["**11**", "**Báo cáo chi tiết phiên**", "**reports.html**", "**FR-6.2**, **FR-6.4**\n**FR-6.5**", "**Hiển thị kết quả TestResult từng kịch bản trong phiên chạy, log chi tiết các bước (snapshot), phóng to ảnh chụp lỗi, trace_path và xuất báo cáo CSV (UTF-8 BOM) thay thế Excel/PDF.**", "**Project Member / QA Lead, QA Eng**"],
        ["**12**", "**Thống kê & Báo cáo**", "**analytics.html**", "**FR-7.2**, **FR-7.3**\n**FR-7.4**, **FR-7.5**", "**Thống kê phân bổ trạng thái kịch bản, phân bổ mức độ nghiêm trọng, xu hướng tỷ lệ đạt qua các phiên chạy và chỉ số chấp thuận AI.**", "**Project Member**"],
        ["**13**", "**Quản trị tài khoản**", "**iam.html**", "**FR-1.2**, **FR-8.1**", "**Quản trị tài khoản người dùng hệ thống theo 2 vai trò IAM (Admin, User), kiểm soát trạng thái kích hoạt và quyền truy cập.**", "**Admin**"],
        ["**14**", "**Cài đặt hệ thống**", "**settings.html**", "**FR-8.1**, **FR-8.2**\n**FR-8.3**, **NFR-8**", "**Giám sát tình trạng dịch vụ hạ tầng (ThreadPoolExecutor Workers, Hàng đợi CSDL, Playwright, Gemini 3.5 Flash-Lite + Fallback Models, CSDL bền vững MySQL 8.0) và hiển thị cấu hình SSRF Whitelist (chế độ chỉ đọc từ settings.py/.env).**", "**Admin**"],
        ["**15**", "**Quản trị hệ thống**", "**super_admin.html**", "**FR-1.2**, **FR-8.1**\n**FR-8.2**", "**Bảng điều khiển quản trị tổng thể không gian dự án, tài khoản người dùng và tình trạng vận hành hạ tầng hệ thống.**", "**Admin**"],
        ["**16**", "**Khung giao diện chung**", "**base.html**", "**FR-1.1**, **FR-2.2**", "**Cung cấp thanh điều hướng Sidebar, Header toàn cục với bộ chuyển đổi dự án nhanh, chỉ báo trạng thái động cơ và modal tạo dự án mới.**", "**Tất cả người dùng**"]
    ]
    create_styled_table(doc, tm_headers, tm_data, [Inches(0.45), Inches(1.35), Inches(1.05), Inches(1.05), Inches(2.2), Inches(0.9)])

    # Section 9: Kết luận
    doc.add_heading("9. Kết luận và Kế hoạch tiếp theo", level=1)
    p = doc.add_paragraph()
    p.add_run("Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) đã xác định đầy đủ các yêu cầu chức năng, yêu cầu phi chức năng định lượng, mô hình phân quyền 2 tầng và kiến trúc kiểm định chất lượng kịch bản AI của hệ thống NexusAI:\n")
    p.add_run("• Hoàn thiện đặc tả nghiệp vụ cốt lõi: Thu thập DOM có kiểm soát (tối đa 30 phần tử), sinh kịch bản JSON Schema bằng ")
    p.add_run("Google Gemini 3.5 Flash-Lite kèm chuỗi mô hình dự phòng theo thứ tự (gemini-3.5-flash-lite -> gemini-2.5-flash-lite -> gemini-2.5-flash -> gemini-2.0-flash)").bold = True
    p.add_run(", cơ chế tự phục hồi Retry, thẩm định chất lượng 5 cấp độ (HITL) và ")
    p.add_run("xuất báo cáo CSV (UTF-8 BOM)").bold = True
    p.add_run(".\n")
    p.add_run("• Kiến trúc thực thi bất đồng bộ và an toàn hệ thống: ")
    p.add_run("Điều phối bằng ThreadPoolExecutor với trạng thái, giới hạn luồng đồng thời (Max 4 TestRun / 2 AI Job), timeout và tín hiệu hủy lưu bền vững trong TiDB Cloud Starter (MySQL 8.0 compatible)").bold = True
    p.add_run("; phòng chống SSRF toàn diện và mã hóa tài khoản test bằng Fernet AES-256.\n")
    p.add_run("• Làm cơ sở trực tiếp cho tài liệu Thiết kế Kiến trúc Mức cao (HLD), quá trình cài đặt hệ thống và kế hoạch kiểm thử nghiệm thu toàn diện trên các website mục tiêu.")

    # Lưu file tài liệu SRS: B1_v3_SRS_NexusAI.docx, B1_v4_SRS_NexusAI.docx và B1_v5_SRS_NexusAI.docx
    for target_path in ['d:/ĐATN/NexusAI/docs/B1_v3_SRS_NexusAI.docx', 'd:/ĐATN/NexusAI/docs/B1_v4_SRS_NexusAI.docx', 'd:/ĐATN/NexusAI/docs/B1_v5_SRS_NexusAI.docx']:
        try:
            doc.save(target_path)
            print(f"Successfully built and saved to {target_path}!")
        except PermissionError:
            alt_path = target_path.replace('.docx', '_Updated.docx')
            doc.save(alt_path)
            print(f"Note: {target_path} is opened in Word. Saved to {alt_path} successfully!")

if __name__ == '__main__':
    build_srs_document()
