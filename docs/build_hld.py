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

def add_image_figure(doc, img_path, caption_text, width_inches=6.1):
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.keep_with_next = True
        run = p_img.add_run()
        run.add_picture(img_path, width=Inches(width_inches))
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_cap = p_cap.add_run(caption_text)
        run_cap.font.name = 'Times New Roman'
        run_cap.font.size = Pt(11.0)
        run_cap.font.bold = True
        run_cap.font.italic = True
        run_cap.font.color.rgb = RGBColor(71, 85, 105)
        doc.add_paragraph() # spacing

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
    Thêm Mục lục tự động chuẩn vào đầu tài liệu HLD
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


def build_hld_document():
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
    add_dau_cover_page(doc, "TÀI LIỆU THIẾT KẾ KIẾN TRÚC MỨC CAO (HLD)", 
                       "HIGH-LEVEL DESIGN DOCUMENT – VERSION 5.0")

    # 2. Thêm Mục lục tự động
    hld_toc_items = [
        (1, "1. Mục đích và Phạm vi thiết kế (Purpose & Scope)"),
        (2, "1.1. Mục đích tài liệu"),
        (2, "1.2. Phạm vi thiết kế kiến trúc"),
        (1, "2. Nguyên tắc và Giả định thiết kế kiến trúc"),
        (1, "3. Kiến trúc tổng thể hệ thống (System Architecture Overview)"),
        (1, "4. Thiết kế chi tiết các thành phần chính (Detailed Components)"),
        (2, "4.1. Cơ chế Asynchronous Worker và Giải quyết bài toán Blocking Request"),
        (2, "4.2. Kỹ thuật rút gọn DOM (DOM Pruning) & Thứ tự ưu tiên Selector"),
        (2, "4.3. Đặc tả JSON Schema & Prompt mẫu chuẩn hóa gửi cho Gemini AI"),
        (2, "4.4. Khung đánh giá chất lượng test case do AI sinh (5 Cấp độ & Benchmarks)"),
        (1, "5. Thiết kế Cơ sở dữ liệu Mức cao & Sơ đồ ERD"),
        (1, "6. Thiết kế luồng dữ liệu & Sơ đồ tuần tự (Sequence Diagrams)"),
        (2, "6.1. Luồng 1: Quét DOM và sinh test case bằng AI (kèm nhánh lỗi & Retry)"),
        (2, "6.2. Luồng 2: Khởi chạy kiểm thử bất đồng bộ với Worker nền"),
        (1, "7. Danh mục Danh sách URL & API Endpoints"),
        (1, "8. Công nghệ & Ngôn ngữ Lựa chọn (Tech Stack Rationale)"),
        (1, "9. Thiết kế Bảo mật, Phòng chống SSRF & Quản lý Tài khoản Test"),
        (1, "10. Kế hoạch Kiểm thử Hệ thống, Quy mô Demo & Triển khai Hạ tầng"),
        (2, "10.1. Kế hoạch tự kiểm thử hệ thống (System Self-Testing)"),
        (2, "10.2. Quy mô dữ liệu thử nghiệm phục vụ bảo vệ (Test Data Volume)"),
        (2, "10.3. Phương án đóng gói và Triển khai hạ tầng (Dockerized Architecture)"),
        (1, "11. Kết luận")
    ]
    add_table_of_contents(doc, hld_toc_items)

    # Title Block đầu nội dung
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_t1 = p_title.add_run("TÀI LIỆU THIẾT KẾ KIẾN TRÚC MỨC CAO (HLD)\n")
    run_t1.font.name = 'Times New Roman'
    run_t1.font.size = Pt(16)
    run_t1.font.bold = True
    run_t1.font.color.rgb = RGBColor(15, 23, 42)
    
    run_t2 = p_title.add_run("HIGH-LEVEL DESIGN DOCUMENT\n")
    run_t2.font.name = 'Times New Roman'
    run_t2.font.size = Pt(12.5)
    run_t2.font.bold = True
    run_t2.font.color.rgb = RGBColor(30, 64, 175)
    
    run_t3 = p_title.add_run("ĐỀ TÀI: HỆ THỐNG TỰ ĐỘNG PHÂN TÍCH, SINH VÀ THỰC THI TEST CASE CHO ỨNG DỤNG WEB SỬ DỤNG TRÍ TUỆ NHÂN TẠO (NEXUSAI)")
    run_t3.font.name = 'Times New Roman'
    run_t3.font.size = Pt(10.5)
    run_t3.font.italic = True
    run_t3.font.color.rgb = RGBColor(71, 85, 105)
    
    doc.add_paragraph()
    
    # Document Metadata Table
    meta_headers = ["Thuộc tính", "Nội dung đặc tả thiết kế kiến trúc"]
    meta_data = [
        ["Tên đề tài chính thức", "**Hệ thống tự động phân tích, sinh và thực thi Test Case cho ứng dụng Web sử dụng trí tuệ nhân tạo**"],
        ["Tên thương mại sản phẩm", "NexusAI – Nền tảng kiểm thử giao diện tự động hóa thông minh tích hợp AI"],
        ["Loại tài liệu", "High-Level Design Document (HLD)"],
        ["Kiến trúc hệ thống", "Hệ thống Phân tầng kết hợp ThreadPoolExecutor & Hàng đợi CSDL (Django 5.1 + DB-Backed State/Queue + Worker Threads)"],
        ["Sinh viên thực hiện", "Võ Lan Anh (MSSV: 2251220115, Lớp: 22CT3, Khóa: 2022 – 2026)"],
        ["Giảng viên hướng dẫn", "PGS.TS Trần Mạnh Huy (Khoa Công nghệ Thông tin)"],
        ["Cơ sở đào tạo", "Trường Đại học Kiến trúc Đà Nẵng (DAU)"],
        ["Phiên bản tài liệu", "**5.0**"]
    ]
    create_styled_table(doc, meta_headers, meta_data, [Inches(2.2), Inches(4.5)])
    
    # Section 1
    doc.add_heading("1. Mục đích và Phạm vi thiết kế (Purpose & Scope)", level=1)
    p = doc.add_paragraph()
    p.add_run("1.1. Mục đích: ").bold = True
    p.add_run("Tài liệu HLD xác định kiến trúc tổng thể, các phân tầng hệ thống, thiết kế thành phần, mô hình cơ sở dữ liệu quan hệ chi tiết (ERD), luồng tuần tự xử lý dữ liệu và danh mục API của hệ thống NexusAI. Tài liệu giải quyết triệt để rủi ro nghẽn tài nguyên do chạy Playwright trong request HTTP bằng kiến trúc ")
    p.add_run("Động cơ Worker nền đa luồng ThreadPoolExecutor lưu trạng thái và tín hiệu hủy trực tiếp trong CSDL").bold = True
    p.add_run(", đồng thời chuẩn hóa kịch bản đa bước TestStep, mô hình theo dõi AIGenerationJob và khung đánh giá chất lượng test case do AI sinh.")
    
    p = doc.add_paragraph()
    p.add_run("1.2. Phạm vi: ").bold = True
    p.add_run("Bao phủ toàn bộ kiến trúc từ giao diện người dùng, máy chủ điều phối web Django, hàng đợi tác vụ trong CSDL, ")
    p.add_run("các luồng ThreadPoolExecutor giới hạn đồng thời quản lý Playwright Headless Chromium và Google Gemini 3.5 Flash-Lite (kèm chuỗi mô hình dự phòng), đến tầng lưu trữ bền vững MySQL 8.0.").bold = True

    # Section 2
    doc.add_heading("2. Nguyên tắc và Giả định thiết kế kiến trúc", level=1)
    p = doc.add_paragraph()
    p.add_run("1. ").bold = True
    p.add_run("Nguyên tắc phân tách xử lý nặng (Zero-Blocking Web Architecture): ").bold = True
    p.add_run("Các tác vụ tốn thời gian như cào dữ liệu DOM bằng trình duyệt, phân tích ngữ cảnh qua LLM, và thực thi các bước kiểm thử UI TUYỆT ĐỐI không chạy đồng bộ trong luồng request HTTP. ")
    p.add_run("Toàn bộ xử lý nặng được chuyển sang ThreadPoolExecutor kết hợp Hàng đợi & Trạng thái lưu bền vững trong CSDL MySQL 8.0.\n").bold = True
    p.add_run("2. ").bold = True
    p.add_run("Nguyên tắc toàn vẹn lịch sử (Auditability & Non-destructive History): ").bold = True
    p.add_run("Mọi lần thực thi kiểm thử đều được lưu thành phiên TestRun mới và các bản ghi con TestResult chi tiết (kèm snapshot các bước kiểm thử); không bao giờ ghi đè trạng thái của lần chạy trước.\n")
    p.add_run("3. ").bold = True
    p.add_run("Nguyên tắc phòng thủ đa lớp (Defense-in-Depth): ").bold = True
    p.add_run("Kiểm tra an toàn URL chặn đứng tấn công SSRF với danh sách Whitelist cho web demo và kiểm tra sau chuyển hướng (Redirect Validation); kiểm tra Schema JSON nghiêm ngặt với cơ chế tự sửa (Retry 2 lần) đối với dữ liệu từ AI; phân quyền RBAC ở cả cấp hệ thống (Admin, User) và cấp dự án (ProjectMember: Owner, QA Lead, Dev...).\n")
    p.add_run("4. ").bold = True
    p.add_run("Nguyên tắc kiểm soát chất lượng AI (AI Validation & Human-in-the-Loop): ").bold = True
    p.add_run("Test case do AI sinh phải trải qua khung đánh giá chất lượng 5 cấp độ (Schema, DOM Grounding, Assertion Quality, Dry-run an toàn, QA Review) trước khi lưu vào kho test chính thức.")

    # Section 3: Kiến trúc tổng thể
    doc.add_heading("3. Kiến trúc tổng thể hệ thống (System Architecture Overview)", level=1)
    p = doc.add_paragraph()
    p.add_run("Hệ thống NexusAI được thiết kế theo mô hình ")
    p.add_run("5 Tầng Kiến Trúc Hiện Đại kết hợp Khối Dịch Vụ Bên Ngoài (External Services)").bold = True
    p.add_run(", tích hợp cơ chế Hàng đợi tác vụ (Task Queue) và Động cơ Worker nền chạy ngầm:")

    # Insert Architecture Diagram Image
    add_image_figure(doc, 'docs/images/architecture_diagram.png', 
                     "Hình 1: Sơ đồ kiến trúc phân tầng, Hệ thống Worker nền và Dịch vụ bên ngoài của NexusAI", 6.2)

    arch_headers = ["Tầng Kiến Trúc", "Công nghệ chủ chốt", "Trách nhiệm và Vai trò chức năng"]
    arch_data = [
        ["1. Presentation Layer\n(Giao diện người dùng)", 
         "Django Templates, HTML5, Vanilla JavaScript, Tailwind CSS, Chart.js", 
         "Hiển thị bảng điều khiển Dashboard, quản lý dự án, biên tập kịch bản TestStep, kích hoạt chạy test, hiển thị thanh tiến trình Real-time Polling 0-100% và báo cáo biểu đồ trực quan."],
        ["2. Application & API Layer\n(Máy chủ Web Django)", 
         "Python 3.12, Django 5.1, URL Routers, Views/Controllers, RBAC Decorators", 
         "Tiếp nhận request từ client, kiểm tra xác thực và phân quyền (System Role: Admin, User & Project Role), lọc URL chặn SSRF toàn diện, tạo bản ghi TestRun/AIGenerationJob (status QUEUED) trong CSDL, **đẩy job vào ThreadPoolExecutor và trả về ngay HTTP 202 (<200ms)**."],
        ["**3. DB-Backed Queue & State\n(Hàng đợi & Trạng thái CSDL)**", 
         "**Bảng TestRun & AIGenerationJob (cancel_requested, running_tests, logs_json)**", 
         "**Lưu trữ bền vững hàng đợi tác vụ, tiến độ %, log và tín hiệu hủy trực tiếp trong CSDL (không giữ thuần RAM); tự động đối soát phục hồi phiên gián đoạn khi máy chủ khởi động lại.**"],
        ["**4. Background Worker Engine\n(Động cơ ThreadPoolExecutor)**", 
         "**Python ThreadPoolExecutor (Max 4 TestRun / 2 AI Job), Playwright 1.48, Google Gemini 3.5 Flash-Lite + Fallback Chain**", 
         "**Giới hạn luồng chạy đồng thời kèm Timeout (300s TestRun / 180s AI Job), đọc tín hiệu hủy từ DB, cấp phát BrowserContext cô lập, cào DOM, gọi Gemini AI (chuyển mô hình dự phòng theo thứ tự khi lỗi), xử lý Retry 2 lần Pydantic, thẩm định 5 cấp và ghi nhận TestResult.**"],
        ["**5. Persistence & Storage Layer\n(Tầng dữ liệu bền vững)**", 
         "**TiDB Cloud Starter (tương thích MySQL 8.0 qua DATABASE_URL TLS VERIFY_IDENTITY), Django ORM, Media Storage**", 
         "**Quản lý lưu trữ quan hệ ACID bền vững trên TiDB Cloud Starter; mã hóa tài khoản test bằng Fernet AES-256; lưu trữ ảnh chụp lỗi (Failure Screenshots) và xuất báo cáo CSV (UTF-8 BOM).**"],
        ["6. External Services\n(Hệ thống bên ngoài)", 
         "**Google Gemini 3.5 Flash-Lite API**, Target Websites (Web Demo, SauceDemo, The-Internet, DemoQA)", 
         "Dịch vụ đám mây AI tiếp nhận prompt DOM rút gọn và suy luận JSON test case; Các website mục tiêu được Playwright truy cập để cào cấu trúc DOM và thực thi kiểm thử."]
    ]
    create_styled_table(doc, arch_headers, arch_data, [Inches(1.8), Inches(1.8), Inches(3.4)])

    # Section 4: Thiết kế chi tiết các thành phần chính
    doc.add_heading("4. Thiết kế chi tiết các thành phần chính (Detailed Components)", level=1)
    
    p = doc.add_paragraph()
    p.add_run("4.1. Cơ chế ThreadPoolExecutor & Lưu trạng thái bền vững trên CSDL: ").bold = True
    p.add_run("\nĐể giải quyết triệt để rủi ro nghẽn HTTP Request và tối ưu vận hành trên hạ tầng Render Free Tier (chạy gọn trong một dịch vụ web), hệ thống áp dụng mô hình thực thi đa luồng với ThreadPoolExecutor kết hợp đồng bộ toàn bộ trạng thái vào CSDL:\n")
    p.add_run("• Tầng Web điều phối (Django View): ").bold = True
    p.add_run("Tiếp nhận yêu cầu, xác thực RBAC và lọc SSRF, tạo bản ghi TestRun / AIGenerationJob ở trạng thái QUEUED trong CSDL, đẩy vào ThreadPoolExecutor (giới hạn 4 TestRun / 2 AI Job đồng thời) và phản hồi ngay mã HTTP 202 Accepted (<200ms).\n")
    p.add_run("• Tầng xử lý nền (ThreadPoolExecutor Worker): ").bold = True
    p.add_run("Mỗi luồng thực thi khởi tạo Playwright Chromium Headless với BrowserContext cô lập, áp dụng timeout đa tầng (10s/bước, 300s/TestRun, 180s/AI Job), kiểm tra định kỳ cờ `cancel_requested` trực tiếp từ CSDL và ghi tiến độ/log (`logs_json`, `running_tests`) vào CSDL. Khi máy chủ khởi động lại, hook đối soát xử lý sạch các job `RUNNING`/`CRAWLING` bị gián đoạn.\n")
    p.add_run("• Cơ chế Polling phía Client: ").bold = True
    p.add_run("Giao diện sử dụng AJAX định kỳ mỗi 1.5 giây gọi GET /api/test-runs/<id>/status/ hoặc GET /api/generation-jobs/<id>/status/ đọc từ CSDL để cập nhật tiến độ và hỗ trợ nút Hủy bất cứ lúc nào.\n")
    p.add_run("• Nghiệp vụ điều phối khi có >= 2 TestRun chạy đồng thời (FR-5.8): ").bold = True
    p.add_run("ThreadPoolExecutor giới hạn tối đa 4 TestRun song song với BrowserContext cô lập. Nếu cùng dự án đã có phiên QUEUED hoặc RUNNING, phiên mới lưu trạng thái QUEUED trong CSDL và tự động kích hoạt tuần tự FIFO ngay khi phiên trước kết thúc; nếu thuộc các dự án khác nhau và còn slot luồng rảnh, hệ thống thực thi song song độc lập.").bold = True

    p_dom = doc.add_paragraph()
    p_dom.add_run("4.2. Kỹ thuật rút gọn DOM (DOM Pruning) & Thứ tự ưu tiên Selector:").bold = True
    p_dom.add_run("\nĐể giải quyết bài toán tràn Token và tối ưu chi phí LLM, hệ thống xây dựng quy trình rút gọn DOM 4 bước:\n")
    p_dom.add_run("1. Lọc thẻ tương tác: Chỉ trích xuất các thẻ <button>, <input>, <a>, <select>, <textarea>, [role='button'].\n")
    p_dom.add_run("2. Lược bỏ thẻ rác & ẩn: Loại bỏ các thẻ <script>, <style>, <svg>, <path>, <iframe> và phần tử có display:none / visibility:hidden.\n")
    p_dom.add_run("3. Giới hạn số lượng phần tử: Trích xuất tối đa 30 phần tử tương tác tiêu biểu nhất.\n")
    p_dom.add_run("4. Bảng chấm điểm thứ tự ưu tiên Selector bền vững: ")
    p_dom.add_run("data-testid / data-cy (100đ) > id (90đ) > name (80đ) > role/text (70đ) > class (50đ)").bold = True
    p_dom.add_run(" (ưu tiên thuộc tính chuyên biệt kiểm thử, giảm nguy cơ gãy test khi website đổi giao diện).")

    p_schema = doc.add_paragraph()
    p_schema.add_run("4.3. Đặc tả JSON Schema, Prompt & Few-shot thực tế gửi cho Gemini AI (chép nguyên văn từ services.py):").bold = True
    p_schema.add_run("\nMô hình chính Google Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`) kèm chuỗi dự phòng theo thứ tự (`gemini-3.5-flash-lite` -> `gemini-2.5-flash-lite` -> `gemini-2.5-flash` -> `gemini-2.0-flash`) được cấu hình Prompt nghiêm ngặt, bắt buộc phản hồi đúng mảng JSON Array khớp Pydantic `TestCaseSchema` / `TestStepSchema` (`action_type` strict `Literal` 8 hành động, `assertion_type` strict `Literal` 8 assertion + `\"\"`).")

    p_code = doc.add_paragraph()
    p_code.paragraph_format.left_indent = Inches(0.4)
    r_schema = p_code.add_run(
        "FEW-SHOT VÍ DỤ MẪU TRONG SERVICES.PY:\n"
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
        "]\n"
        "QUY TẮC BẮT BUỘC: (1) KHÔNG XÉ VỤN LUỒNG; (2) TIỀN ĐỀ ĐĂNG NHẬP; (3) BIẾN GIỮ CHỖ {{username}}/{{password}}; (4) SELECTOR THỰC TẾ TRONG DOM ĐÃ CÀO; (5) 6-8 KỊCH BẢN E2E, CHỈ TRẢ VỀ JSON ARRAY."
    )
    r_schema.font.name = 'Consolas'
    r_schema.font.size = Pt(9.5)
    r_schema.font.bold = True
    r_schema.font.color.rgb = RGBColor(30, 64, 175)

    p = doc.add_paragraph()
    p.add_run("4.4. Khung đánh giá chất lượng test case do AI sinh (AI Test Quality Evaluation Framework): ").bold = True
    p.add_run("\nĐể giải quyết vấn đề test case AI sinh thiếu tin cậy hoặc sinh ảo (hallucination), hệ thống xây dựng khung thẩm định 5 cấp độ kết hợp đo lường thực tế:")

    # Insert AI Evaluation Diagram Image
    add_image_figure(doc, 'docs/images/ai_evaluation_framework.png', 
                     "Hình 2: Khung đánh giá chất lượng kịch bản kiểm thử do AI sinh của NexusAI", 6.2)

    ai_rubric_headers = ["Cấp độ thẩm định", "Phương pháp kiểm tra kỹ thuật", "Tiêu chuẩn đạt yêu cầu (Passing Criteria)"]
    ai_rubric_data = [
        ["Level 1: Cú pháp & Schema\n(Syntactic Validity)", 
         "Pydantic Model / JSON Schema Validator", 
         "**Phản hồi từ Gemini 3.5 Flash-Lite (hoặc model dự phòng) phải khớp 100% Pydantic TestCaseSchema / TestStepSchema: đầy đủ các trường name, severity, priority, description, mảng steps (strict Literal 8 action + 8 assertion). Nếu sai cấu trúc, kích hoạt Retry tối đa 2 lần (tổng 3 lần gọi) kèm feedback lỗi để AI tự sửa trước khi chuyển model dự phòng.**"],
        ["Level 2: Độ bám sát DOM\n(DOM Grounding)", 
         "Playwright DOM Selector Matching Engine", 
         "**Quy tắc Level 2 & Quy định trang sau tổng quát: Mọi selector trên URL ban đầu phải thực sự tồn tại trên mảng 30 phần tử DOM đã cào. Các bước đứng sau hành động navigate sang URL mới hoặc click/press_key kèm assertion thay đổi URL sang trang khác với URL đã quét được xem là bối cảnh trang sau, không bắt buộc dò DOM tĩnh trang đầu mà kiểm chứng bằng text/URL.**"],
        ["Level 3: Chất lượng Assertion\n(Assertion Quality)", 
         "Semantic Assertion Density Rule", 
         "Kịch bản bắt buộc phải có ít nhất 1 bước Assertion có ý nghĩa (assert_visible, assert_text_equals, assert_url_contains); loại bỏ các assertion rỗng (assert True). Các bước thuần thao tác (fill, click, scroll) không bắt buộc assertion thừa."],
        ["Level 4: Tính khả thi Dry-run\n(Executability Rate)", 
         "Headless Dry-run Sandbox Execution", 
         "Worker chạy thử nghiệm kịch bản trong môi trường sandbox; ghi nhận kết quả vào trường **dry_run_status trong AIEvaluationLog**. Lưu ý: Dry-run chỉ kích hoạt trên Web demo nội bộ hoặc do QA chủ động nhấn nút chạy thử nghiệm trên giao diện kiểm duyệt, không tự ý chạy thao tác form lên website production bên ngoài."],
        ["Level 5: Phê duyệt Chuyên gia\n(Human-in-the-Loop Review)", 
         "QA Review Dashboard (Approve / Modify / Reject)", 
         "Test case AI sinh được lưu ở trạng thái DRAFT; kỹ sư QA kiểm duyệt trên giao diện (hoặc bấm 'Duyệt tất cả') và quyết định lưu chính thức (ACTIVE). Khi từ chối (Reject), **chuyển kịch bản sang trạng thái ARCHIVED (Lưu vết, không xóa vật lý CASCADE) để bảo toàn bản ghi đánh giá và không làm sai lệch tỷ lệ chấp thuận AI (approved_count / generated_count)**."]
    ]
    create_styled_table(doc, ai_rubric_headers, ai_rubric_data, [Inches(1.8), Inches(2.2), Inches(3.0)])

    # Bảng phương pháp đo lường trên 3 website demo chuẩn hóa
    p_bench = doc.add_paragraph()
    p_bench.add_run("Bảng phương pháp đo lường & Tiêu chí nghiệm thu thực tế trên 3 Website mẫu chuẩn hóa (").bold = True
    p_bench.add_run("Quy mô: 3 website × 10 lần đo = 30 phiên sinh").bold = True
    p_bench.add_run("):\n").bold = True
    p_bench.add_run("Lưu ý phạm vi: ").bold = True
    p_bench.add_run("Web Demo nội bộ (web-demo-app.internal) vận hành trong môi trường Docker Local (không mở trên Render Public). Dự án mẫu DemoQA Automation Practice được giữ làm bài test ngoại lệ giao diện phức tạp và tách khỏi tập 30 lần đo latency do phụ thuộc script/quảng cáo bên ngoài. Số liệu thực nghiệm AI được phân tách theo trường AIGenerationJob.model_name.").bold = True
    bench_headers = ["Website Thử Nghiệm", "Số trang đo", "Số lần đo/website", "Tiêu chuẩn Ground-truth", "Phương pháp đo độ bao phủ DOM", "Kiểm soát thời gian sinh"]
    bench_data = [
        ["1. Web Demo Nội bộ\n(Ecommerce App)", "3 trang (Login, Catalog, Cart)", "**10 lần độc lập (Tổng 10 phiên)**", "**Chỉ số 3: Đo tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (Initial Execution Success Rate - không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).**", "Đếm số element trong test / 30 element DOM (**scanned_elements_json**)", "Timestamp bảng AIGenerationJob (từ **QUEUED** đến **COMPLETED**; **luồng chuẩn <= 25s theo NFR-7, có Retry <= 95s**)"],
        ["2. Saucedemo.com\n(Swag Labs)", "3 trang (Login, Inventory, Checkout)", "**10 lần độc lập (Tổng 10 phiên)**", "**Chỉ số 3: Đo tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (Initial Execution Success Rate - không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).**", "Đếm số element trong test / 30 element DOM (**scanned_elements_json**)", "Timestamp bảng AIGenerationJob (từ **QUEUED** đến **COMPLETED**; **luồng chuẩn <= 25s theo NFR-7, có Retry <= 95s**)"],
        ["3. The-internet.herokuapp.com", "3 trang (Form Auth, Dropdown, Add/Remove)", "**10 lần độc lập (Tổng 10 phiên)**", "**Chỉ số 3: Đo tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (Initial Execution Success Rate - không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).**", "Đếm số element trong test / 30 element DOM (**scanned_elements_json**)", "Timestamp bảng AIGenerationJob (từ **QUEUED** đến **COMPLETED**; **luồng chuẩn <= 25s theo NFR-7, có Retry <= 95s**)"]
    ]
    create_styled_table(doc, bench_headers, bench_data, [Inches(1.8), Inches(1.1), Inches(1.1), Inches(1.2), Inches(1.2), Inches(1.2)])

    # Section 5: Thiết kế Cơ sở dữ liệu Mức cao & Sơ đồ ERD
    doc.add_heading("5. Thiết kế Cơ sở dữ liệu Mức cao & Sơ đồ ERD", level=1)
    p = doc.add_paragraph()
    p.add_run("Mô hình cơ sở dữ liệu quan hệ của NexusAI được chuẩn hóa ở dạng chuẩn 3NF trên hệ quản trị cơ sở dữ liệu ")
    p.add_run("TiDB Cloud Starter (tương thích MySQL 8.0, kết nối qua DATABASE_URL với TLS VERIFY_IDENTITY)").bold = True
    p.add_run(", bao gồm 10 thực thể dữ liệu cốt lõi đáp ứng toàn diện các yêu cầu nghiệp vụ kiểm thử tự động: ")
    p.add_run("User, UserProfile, Project, ProjectMember, TestCase, TestStep, TestRun, TestResult, AIGenerationJob và AIEvaluationLog").bold = True
    p.add_run(":")

    # Insert ERD Diagram Image
    add_image_figure(doc, 'docs/images/erd_diagram.png', 
                     "Hình 3: Sơ đồ Thực thể Quan hệ Cơ sở Dữ liệu (ERD) hoàn chỉnh của NexusAI (Bổ sung 3 liên kết: Project 1-N AIGenerationJob, User 1-N TestRun, User 1-N AIEvaluationLog)", 6.1)

    p = doc.add_paragraph()
    p.add_run("Bảng đặc tả chi tiết các thực thể dữ liệu trong hệ thống:")

    erd_headers = ["Tên Bảng / Thực thể", "Các trường thuộc tính chính", "Khóa ngoại & Quan hệ", "Ý nghĩa và Mục đích lưu trữ"]
    erd_data = [
        ["User\n(auth_user)", 
         "id (PK), username, email, password, is_active, date_joined", 
         "1:1 với UserProfile\n1:N với Project (Owner)\n**1:N với AIGenerationJob (created_by)**\n**1:N với TestRun (triggered_by)**\n**1:N với AIEvaluationLog (reviewer_id)**", 
         "Bảng người dùng mặc định của Django; lưu trữ thông tin xác thực an toàn; **liên kết 1-N với TestRun và AIEvaluationLog**."],
        ["UserProfile", 
         "id (PK), user_id (FK), role (**admin, user**), created_at", 
         "1:1 với User (CASCADE)", 
         "Lưu vai trò hệ thống (System RBAC): **Administrator hoặc Standard User (Admin, User)**."],
        ["Project", 
         "id (PK), name, url, description, test_credentials (AES-256), is_deleted (BOOL), **tc_seq_counter (INT)**, owner_id (FK), created_at, updated_at", 
         "N:1 với User (Owner)\n1:N với ProjectMember (CASCADE)\n1:N với TestCase (CASCADE)\n1:N với TestRun (CASCADE)\n**1:N với AIGenerationJob (CASCADE)**", 
         "Dự án kiểm thử phần mềm; chứa URL website mục tiêu, credentials mã hóa AES-256, cờ xóa mềm is_deleted và **bộ đếm tc_seq_counter cấp mã TC-xxx đơn điệu cho dự án**."],
        ["ProjectMember", 
         "id (PK), project_id (FK), user_id (FK), role (**OWNER, QA_LEAD, QA_ENGINEER, DEVELOPER, VIEWER**), joined_at", 
         "N:1 với Project (CASCADE)\nN:1 với User (CASCADE)\nUNIQUE(project, user)", 
         "Thực thể liên kết thành viên dự án và phân quyền nhóm (Project-level RBAC) gồm **5 vai trò: Owner, QA Lead, QA Engineer, Developer, Viewer**."],
        ["TestCase", 
         "id (PK), project_id (FK), **project_seq (INT)**, **code (VARCHAR, 'TC-001')**, **generation_job_id (FK -> AIGenerationJob, nullable)**, name, description, severity (CRITICAL, HIGH, MEDIUM, LOW), priority (P1, P2, P3), is_ai_generated, status (ACTIVE, DRAFT, **ARCHIVED**), created_at", 
         "N:1 với Project (CASCADE)\n**UNIQUE(project, project_seq)**\n**N:1 với AIGenerationJob (SET_NULL)**\n1:N với TestStep, TestResult, AIEvaluationLog", 
         "Kịch bản kiểm thử tổng thể; **lưu cố định project_seq và code (TC-xxx) theo từng dự án (không đổi khi dự án khác thêm/xóa và không tái sử dụng số đã xóa)**; liên kết với AIGenerationJob qua **generation_job_id**. **Xử lý trạng thái Từ chối (Reject): chuyển kịch bản sang trạng thái ARCHIVED (Lưu vết, không xóa vật lý CASCADE) để bảo toàn bản ghi đánh giá và không làm sai lệch tỷ lệ chấp thuận AI (approved_count / generated_count)**."],
        ["TestStep", 
         "id (PK), test_case_id (FK), step_order (INT), action_type (**navigate, click, fill, hover, select_option, press_key, wait_for_selector, scroll**), target_selector, input_value, assertion_type (**assert_visible, assert_not_visible, assert_text_equals, assert_text_contains, assert_url_contains, assert_url_equals, assert_value_equals, assert_element_count**), expected_value, expected_error_message, description", 
         "N:1 với TestCase (CASCADE)\nORDER BY step_order", 
         "Bước thực thi chi tiết trong kịch bản; lưu **đủ 8 hành động chuẩn**, **đủ 8 loại assertion chuẩn** và thông điệp lỗi kỳ vọng."],
        ["AIGenerationJob", 
         "id (PK), project_id (FK), target_url, status (**QUEUED, CRAWLING, GENERATING, COMPLETED, FAILED, CANCELLED**), **cancel_requested (BOOL)**, **model_name (VARCHAR)**, prompt_tokens, completion_tokens, duration, **thống nhất bộ đếm: generated_count, approved_count, rejected_count**, **scanned_elements_json (JSON danh sách tối đa 30 phần tử DOM đã quét)**, created_by_id (FK), created_at", 
         "**N:1 với Project (CASCADE)**\n**N:1 với User (created_by_id, SET_NULL)**\n**1:N với TestCase (generation_job_id)**", 
         "Theo dõi phiên sinh test bằng AI: URL, số token tiêu thụ, mô hình thực tế, **mảng phần tử DOM đã quét (scanned_elements_json)**, thời gian chạy, trạng thái & tín hiệu hủy lưu CSDL, **thống nhất bộ đếm: generated_count, approved_count, rejected_count**."],
        ["TestRun", 
         "id (PK), project_id (FK), run_code (VARCHAR, UNIQUE), **trigger_type (MANUAL | API)**, status (**QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED**), total_tests, passed_tests, failed_tests, error_tests, **running_tests (INT)**, **cancel_requested (BOOL)**, duration, **triggered_by_id (FK -> User.id)**, started_at, completed_at", 
         "N:1 với Project (CASCADE)\n**N:1 với User (triggered_by_id, SET_NULL)**\n1:N với TestResult", 
         "Phiên thực thi kiểm thử tổng thể; **liên kết User (1-N) TestRun qua triggered_by_id**; lưu siêu dữ liệu, trạng thái & tín hiệu hủy phiên chạy ngầm trong CSDL (**hỗ trợ kích hoạt MANUAL và API**)."],
        ["TestResult", 
         "id (PK), test_run_id (FK), test_case_id (FK), status (**PASSED, FAILED, ERROR**), duration, error_message, failed_step_number, screenshot_path, **trace_path (lưu đường dẫn trace thực thi Playwright)**, step_results_log (JSON snapshot), executed_at", 
         "N:1 với TestRun (CASCADE)\nN:1 với TestCase (SET_NULL)", 
         "Kết quả chi tiết của từng TestCase trong phiên chạy; lưu snapshot các bước tại thời điểm chạy, ảnh chụp màn hình lỗi và **đường dẫn file trace (trace_path)**."],
        ["AIEvaluationLog", 
         "id (PK), test_case_id (FK), schema_valid (BOOL), dom_grounded (BOOL), assertion_valid (BOOL), **dry_run_status (NOT_RUN, PASSED, FAILED - lưu trạng thái kiểm tra chạy thử Level 4)**, quality_score (FLOAT 0-100), validation_details (JSON), review_status (APPROVED, MODIFIED, REJECTED), **reviewer_id (FK -> User.id)**, created_at", 
         "N:1 với TestCase (CASCADE)\n**N:1 với User (reviewer_id, SET_NULL)**", 
         "Nhật ký đánh giá chất lượng test case AI sinh; **liên kết User (1-N) AIEvaluationLog qua reviewer_id**; lưu điểm chất lượng, **trạng thái dry-run (dry_run_status)**, chi tiết kiểm định và người duyệt."]
    ]
    create_styled_table(doc, erd_headers, erd_data, [Inches(1.5), Inches(2.3), Inches(1.5), Inches(2.0)])

    p_del = doc.add_paragraph()
    p_del.add_run("Quy tắc xử lý xóa dự án (Project Deletion Policy):").bold = True
    p_del.add_run("\n• Xóa mềm (Soft Delete - Mặc định): Trường is_deleted được gán True. ")
    p_del.add_run("Dự án bị ẩn khỏi giao diện chung và chuyển vào Thùng rác (giữ nguyên TestCase, TestRun, TestResult) để Project Owner tự chọn Khôi phục (POST /projects/<id>/restore/) hoặc Xóa vĩnh viễn (POST /projects/<id>/hard-delete/).\n").bold = True
    p_del.add_run("• Xóa vĩnh viễn (Hard Delete): Chỉ cho phép Admin / Project Owner thực hiện tường minh qua POST /projects/<id>/hard-delete/ để xóa vĩnh viễn khỏi CSDL với cơ chế ON DELETE CASCADE và dọn dẹp các tệp ảnh chụp lỗi trên ổ cứng.")

    # Section 6: Thiết kế luồng dữ liệu & Sơ đồ tuần tự
    doc.add_heading("6. Thiết kế luồng dữ liệu & Sơ đồ tuần tự (Sequence Diagrams)", level=1)
    p = doc.add_paragraph()
    p.add_run("Các tương tác giữa Người dùng, Máy chủ Web Django, Hàng đợi CSDL, ThreadPoolExecutor, Playwright Engine và CSDL bền vững được thể hiện trực quan qua các sơ đồ tuần tự:")

    # Insert Sequence Diagram Image
    add_image_figure(doc, 'docs/images/sequence_diagrams.png', 
                     "Hình 4: Sơ đồ tuần tự Luồng Quét DOM & Sinh Test AI kèm Fallback Model/Hủy (trái) và Luồng Chạy Test ThreadPoolExecutor, Đồng Thời & Hủy DB (phải)", 6.4)

    p = doc.add_paragraph()
    p.add_run("6.1. Luồng 1: Quét DOM và sinh test case bằng AI (kèm Fallback Model, Retry & Hủy): ").bold = True
    p.add_run("\n1. Người dùng gửi yêu cầu: POST /api/ai-generate/ kèm URL mục tiêu, project_id và async=true.\n")
    p.add_run("2. Django API kiểm tra quyền truy cập và thực hiện lọc an toàn chống tấn công SSRF.\n")
    p.add_run("   [Nhánh lỗi SSRF]: Nếu URL trỏ về IP nội bộ ngoài Whitelist, trả về ngay HTTP 400 Bad Request, dừng quy trình.\n")
    p.add_run("3. Django tạo bản ghi AIGenerationJob trạng thái ")
    p.add_run("QUEUED (cancel_requested=False)").bold = True
    p.add_run(", đẩy vào ThreadPoolExecutor (tối đa 2 AI Job, timeout 180s), trả về ngay HTTP 202 kèm job_id.\n")
    p.add_run("4. Luồng Worker kiểm tra `cancel_requested`, chuyển job sang ")
    p.add_run("CRAWLING").bold = True
    p.add_run(", mở Playwright Chromium headless, truy cập URL (chặn điều hướng SSRF bằng `page.route` và kiểm tra `page.url`) và trích xuất danh sách tối đa 30 phần tử tương tác (lưu vào ")
    p.add_run("scanned_elements_json").bold = True
    p.add_run(").\n")
    p.add_run("5. Worker chuyển job sang ")
    p.add_run("GENERATING").bold = True
    p.add_run(", gọi chuỗi mô hình ")
    p.add_run("gemini-3.5-flash-lite -> gemini-2.5-flash-lite -> gemini-2.5-flash -> gemini-2.0-flash").bold = True
    p.add_run(" kèm System Prompt quy định chặt chẽ JSON Schema (timeout 35s/lần gọi).\n")
    p.add_run("6. AI phản hồi mảng JSON; Worker kích hoạt bộ kiểm định Pydantic JSON Schema:\n")
    p.add_run("   [Nhánh lỗi Schema & Retry / Fallback]: Nếu JSON sai cấu trúc, Worker tự động Retry tối đa 2 lần kèm thông báo lỗi để AI tự sửa. Nếu gặp lỗi 404/429/503/504/Timeout, tự động chuyển sang mô hình dự phòng kế tiếp theo thứ tự.\n")
    p.add_run("   [Nhánh Hủy / Timeout > 180s / Lỗi toàn chuỗi]: Nếu nhận `POST /api/generation-jobs/<id>/cancel/` hoặc vượt timeout 180s hoặc hết chuỗi dự phòng, cập nhật AIGenerationJob sang CANCELLED hoặc FAILED kèm error_message.\n")
    p.add_run("7. Thẩm định Cấp độ 2 DOM Grounding: Đối chiếu chính xác selector trên trang ban đầu; ")
    p.add_run("các bước đứng sau hành động navigate sang URL khác hoặc click/press_key kèm assertion thay đổi URL so với trang đã quét được xem là bối cảnh trang mới.\n").bold = True
    p.add_run("8. Worker lưu các kịch bản đạt chuẩn vào Database với trạng thái DRAFT (kèm ")
    p.add_run("generation_job_id").bold = True
    p.add_run("), lưu chính xác tên mô hình đã dùng vào `model_name`, cập nhật AIGenerationJob (token, duration, ")
    p.add_run("generated_count, approved_count, rejected_count").bold = True
    p.add_run(") sang ")
    p.add_run("COMPLETED").bold = True
    p.add_run(".\n")
    p.add_run("9. Client gọi AJAX Polling `/api/generation-jobs/<id>/status/` và hiển thị kịch bản DRAFT để QA phê duyệt.")

    p = doc.add_paragraph()
    p.add_run("6.2. Luồng 2: Khởi chạy kiểm thử bất đồng bộ, chạy đồng thời & hủy phiên với ThreadPoolExecutor: ").bold = True
    p.add_run("\n1. Người dùng bấm 'Chạy Kiểm Thử': Gửi request POST /api/test-runs/create/ kèm project_id (liên kết ")
    p.add_run("User (1-N) TestRun qua triggered_by_id").bold = True
    p.add_run("); hệ thống kiểm tra dự án phải có ít nhất 1 kịch bản ACTIVE.\n")
    p.add_run("2. Django API khởi tạo bản ghi TestRun ở trạng thái QUEUED trong CSDL, đẩy tác vụ vào ThreadPoolExecutor (Max 4 luồng). ")
    p.add_run("Nếu cùng dự án đang có phiên QUEUED/RUNNING thì xếp hàng FIFO trong CSDL và tự động chạy kế tiếp khi phiên trước kết thúc; nếu khác dự án và còn slot luồng rảnh thì chạy song song độc lập (FR-5.8).\n").bold = True
    p.add_run("3. Django trả về ngay HTTP 202 Accepted kèm run_id và run_code cho Frontend (<200ms).\n")
    p.add_run("4. Luồng ThreadPoolExecutor cập nhật TestRun sang RUNNING trong CSDL (cùng `running_tests` và `logs_json`).\n")
    p.add_run("5. Mỗi luồng TestRun mở duy nhất 1 phiên Playwright Chromium cô lập, duyệt tuần tự từng TestCase theo FR-5.4 (không mở pool luồng con lồng nhau bên trong 1 TestRun để tránh quá tải RAM Render) và lần lượt chạy từng TestStep.\n").bold = True
    p.add_run("6. Với mỗi TestStep, Playwright thực hiện kiểm tra SSRF trước navigate, chạy action (")
    p.add_run("navigate").bold = True
    p.add_run(", click, fill, hover, select_option, press_key, wait_for_selector, scroll) và kiểm tra điều kiện assertion.\n")
    p.add_run("7. [Nhánh lỗi bước / timeout 10s]: Worker chụp ảnh màn hình lưu vào media/screenshots và ghi nhận TestResult (FAILED/ERROR), tiếp tục chạy kịch bản kế tiếp.\n")
    p.add_run("   [Nhánh hủy phiên FR-5.7]: Khi nhận POST /api/test-runs/<id>/cancel/, nếu phiên đang QUEUED thì hủy ngay sang CANCELLED và đánh ERROR các ca; nếu phiên đang RUNNING thì API chỉ ghi `cancel_requested=True` vào CSDL (trả 409 nếu đã kết thúc) để Worker đọc cờ dừng chạy, tự ghi ERROR cho ca còn lại và chuyển CANCELLED.\n").bold = True
    p.add_run("8. Worker tạo đầy đủ các bản ghi TestResult, cập nhật TestRun sang COMPLETED (hoặc FAILED nếu lỗi hạ tầng/timeout > 300s) và tự kích hoạt phiên QUEUED tiếp theo cùng dự án.\n")
    p.add_run("9. Frontend Polling liên tục mỗi 1.5s cập nhật thanh tiến trình (0-100%) đọc từ CSDL và hiển thị báo cáo CSV/Web.")

    # Section 7: Danh mục API & URL Endpoints
    doc.add_heading("7. Danh mục Danh sách URL & API Endpoints", level=1)
    p = doc.add_paragraph()
    p.add_run("Bảng ma trận đặc tả kỹ thuật chi tiết toàn bộ các đường dẫn URL và RESTful API Endpoints của NexusAI:")

    api_headers = ["Phương thức", "Đường dẫn URL Endpoint", "Tên Handler", "Quyền hạn", "Payload / Tham số", "Mô tả chức năng"]
    api_data = [
        ["GET", "/auth/", "auth_view", "Public", "None", "Giao diện đăng nhập hệ thống"],
        ["POST", "/auth/", "auth_view", "Public", "email/username, password", "Xác thực và tạo session đăng nhập"],
        ["GET/POST", "/logout/", "logout_view", "Authenticated", "None", "Hủy session và đăng xuất"],
        ["GET", "/dashboard/", "dashboard_view", "Authenticated", "None", "Hiển thị trang Dashboard và các thẻ KPI"],
        ["GET/POST", "/projects/", "projects_view", "Authenticated", "None", "Danh sách dự án và tạo mới dự án (người tạo là Owner; kiểm tra SSRF URL)"],
        ["GET", "/projects/<id>/", "project_detail_view", "Project Member", "id (URL)", "Xem chi tiết dự án và danh sách kịch bản"],
        ["POST", "/projects/<id>/update/", "update_project_view", "Project Owner / QA Lead", "name, url, cred_username, cred_password", "Cập nhật thông tin dự án, URL website (lọc SSRF), tài khoản test mã hóa AES-256"],
        ["POST", "/projects/<id>/members/add/", "add_project_member_view", "Project Owner / QA Lead", "user_id, role", "Thêm thành viên vào dự án (ProjectMember)"],
        ["POST/PUT", "/projects/<id>/members/<user_id>/", "update_project_member_role_view", "Project Owner / QA Lead", "role (OWNER, QA_LEAD...)", "Thay đổi vai trò của thành viên trong dự án (FR-2.4)"],
        ["POST", "/projects/<id>/members/<user_id>/remove/", "remove_project_member_view", "Project Owner / QA Lead", "id, user_id (URL)", "Xóa thành viên khỏi dự án (QA Lead không được gỡ OWNER)"],
        ["POST", "/projects/<id>/delete/", "delete_project_view", "Project Owner / QA Lead", "id (URL)", "Xóa mềm dự án (is_deleted=True, chuyển vào Thùng rác) — Bắt buộc POST"],
        ["POST", "/projects/<id>/restore/", "restore_project_view", "Project Owner / QA Lead", "id (URL)", "Khôi phục dự án đã xóa mềm từ Thùng rác — Bắt buộc POST"],
        ["POST", "/projects/<id>/hard-delete/", "hard_delete_project_view", "Owner / System Admin", "id (URL)", "Xóa vĩnh viễn dự án khỏi CSDL (ON DELETE CASCADE) — Bắt buộc POST"],
        ["GET", "/testcases/", "testcases_view", "Project Member", "project (query param)", "Xem bảng test case có lọc theo dự án"],
        ["GET", "/teststep-designer/", "teststep_designer_view", "Project Member", "tc_id (query param)", "Thiết kế và biên tập chuỗi TestStep tuần tự"],
        ["POST", "/api/testcases/<id>/save/", "api_save_testcase_steps", "QA Lead/Eng", "{ name, severity, steps }", "Lưu TestCase và danh sách TestStep"],
        ["POST", "/testcases/<id>/delete/", "delete_testcase_view", "QA Lead/Eng", "id (URL)", "Lưu trữ kịch bản sang ARCHIVED theo FR-4.6 (không xóa cứng)"],
        ["**GET**", "**/ai-generator/ & /ai-review/**", "**ai_generator / ai_review**", "**QA Lead/Eng**", "None", "**Giao diện Quét DOM sinh test AI và Kiểm duyệt kịch bản HITL**"],
        ["**POST**", "**/api/quick-scan/**", "**api_quick_scan**", "**QA Lead/Eng**", "{ url }", "**Quét nhanh tối đa 30 phần tử DOM tương tác trên URL mục tiêu (có SSRF Guard)**"],
        ["**POST**", "**/api/ai/scan-and-generate/ (hoặc /api/ai-generate/)**", "**api_ai_generate**", "**QA Lead/Eng**", "{ url, project_id }", "**Chặn SSRF, luôn tạo AIGenerationJob (QUEUED), đẩy vào ThreadPoolExecutor và trả ngay HTTP 202**"],
        ["**GET**", "**/api/generation-jobs/<id>/status/**", "**api_generation_job_status**", "**Project Member**", "job_id (URL)", "**AJAX kiểm tra tiến độ quét DOM và sinh test AI từ CSDL**"],
        ["**POST**", "**/api/generation-jobs/<id>/cancel/**", "**api_cancel_ai_job**", "**QA Lead/Eng**", "job_id (URL)", "**Hủy tác vụ sinh AI (lưu cancel_requested=True vào CSDL, 409 nếu đã xong)**"],
        ["POST", "/api/ai/cases/<id>/approve/ (hoặc /api/approve-case/)", "api_approve_case", "QA Lead / Owner", "{ action: approve/modify/reject }", "Phê duyệt kịch bản DRAFT do AI sinh"],
        ["**POST / GET**", "**/api/testcases/<id>/dry-run/ & /dry-run/status/**", "**api_dry_run_case / status**", "**QA Lead/Eng**", "id (URL)", "**Đẩy Dry-run Cấp 4 Playwright vào ThreadPoolExecutor (trả 202) và polling trạng thái từ CSDL**"],
        ["**POST**", "**/api/test-runs/create/ (hoặc /api/run-tests/)**", "**api_run_tests**", "**QA Lead/Eng**", "{ project_id, url }", "**Kiểm tra SSRF, tạo TestRun (QUEUED), đẩy job chạy vào ThreadPoolExecutor**"],
        ["**GET**", "**/api/test-runs/<id>/status/**", "**api_test_run_status**", "**Project Member**", "id (URL)", "**AJAX Polling tiến độ thực thi TestRun đọc từ CSDL (0-100%)**"],
        ["**POST**", "**/api/test-runs/<id>/cancel/**", "**api_cancel_test_run**", "**Owner, QA Lead, QA Eng**", "id (URL)", "**Hủy phiên chạy (FR-5.7): QUEUED hủy ngay CANCELLED; RUNNING chỉ đặt cancel_requested=True để worker hoàn tất & chuyển CANCELLED (409 nếu đã xong)**"],
        ["GET", "/realtime-runner/ & /history/ & /reports/", "realtime_runner / history / reports", "Project Member", "run_id (query)", "Thực thi real-time, lịch sử TestRun và báo cáo chi tiết TestResult"],
        ["**GET**", "**/media/<path>**", "**serve_protected_media**", "**Authenticated (Member / Admin)**", "path (URL)", "**Phục vụ ảnh chụp màn hình lỗi có xác thực đăng nhập + quyền dự án (tên file gắn token UUID ngẫu nhiên)**"],
        ["**GET**", "**/api/reports/<id>/export-csv/ (hoặc /api/reports/export/)**", "**export_test_report**", "**Project Member**", "{ run_id }", "**Xuất báo cáo kết quả kiểm thử sang CSV UTF-8 BOM thay thế Excel/PDF (FR-6.5)**"],
        ["**GET**", "**/api/health/**", "**api_health_check**", "**Public / Admin**", "None", "**Kiểm tra trạng thái thực tế của TiDB Cloud Starter (MySQL 8.0), ThreadPoolExecutor, Gemini Fallback và Playwright**"],
        ["GET", "/analytics/", "analytics_view", "Project Member", "None", "Bảng thống kê Pass/Fail và biểu đồ xu hướng"],
        ["GET", "/iam/ & /super-admin/ & /settings/", "iam / super_admin / settings", "Admin", "None", "**Quản trị người dùng (/iam/, /super-admin/) và giám sát hạ tầng, SSRF Whitelist chỉ đọc (/settings/)**"]
    ]
    create_styled_table(doc, api_headers, api_data, [Inches(0.8), Inches(2.0), Inches(1.3), Inches(1.0), Inches(1.6), Inches(2.0)])

    # Section 7.2: Ma trận đối chiếu Màn hình Giao diện Hệ thống với Yêu cầu Nghiệp vụ
    doc.add_heading("7.2. Bảng đối chiếu Màn hình Giao diện Hệ thống với Yêu cầu Nghiệp vụ (Bảng 4)", level=2)
    p_tm = doc.add_paragraph()
    p_tm.add_run("Bảng ma trận truy xuất nguồn gốc kỹ thuật chi tiết đối chiếu 16 màn hình giao diện hệ thống với các yêu cầu chức năng (FR) và phi chức năng (NFR), liên kết trực tiếp với các đường dẫn URL và thành phần kiến trúc tương ứng:")

    tm_headers = ["STT", "Màn Hình Giao Diện", "File Mẫu (Template)", "Mã Yêu Cầu SRS", "Chức Năng & Nghiệp Vụ Tương Ứng", "Vai Trò Quyền Hạn"]
    tm_data = [
        ["**01**", "**Đăng nhập hệ thống**", "**auth.html**", "**FR-1.1**, **FR-1.2**\n**NFR-1**", "Xác thực tài khoản người dùng an toàn (Username/Password), cấp phiên làm việc qua **Django Session**, kiểm tra quyền truy cập hệ thống; **không lưu lộ mật khẩu**.", "**Tất cả người dùng**"],
        ["**02**", "**Tổng quan (Dashboard)**", "**dashboard.html**", "**FR-7.1**, **FR-7.2**\n**FR-7.4**", "Hiển thị các chỉ số tổng hợp KPI dự án (số dự án, kịch bản kiểm thử, phiên thực thi, tỷ lệ đạt), biểu đồ phân bổ kết quả và xu hướng chất lượng kiểm thử.", "**Thành viên dự án**\n(**Owner, QA, Dev, Viewer**)"],
        ["**03**", "**Quản lý dự án**", "**projects.html**", "**FR-2.1**, **FR-2.2**\n**FR-2.4**", "Danh sách các không gian dự án kiểm thử, hỗ trợ phân trang, lọc và tìm kiếm; **khu vực thùng rác lưu trữ dự án xóa mềm (is_deleted=True) và thao tác khôi phục hoặc xóa vĩnh viễn.**", "**Thành viên dự án**"],
        ["**04**", "**Chi tiết dự án**", "**project_detail.html**", "**FR-2.2**, **FR-2.3**\n**FR-8.3**", "Cấu hình URL mục tiêu, quản lý thông tin xác thực kiểm thử mã hóa AES-256 (placeholder **{{username}}**, **{{password}}**), phân quyền **5 vai trò thành viên (Owner, QA Lead, QA Engineer, Developer, Viewer)**.", "**Owner, QA Lead**"],
        ["**05**", "**Quét DOM & Sinh AI**", "**ai_generator.html**", "**FR-4.1**, **FR-4.2**\n**FR-4.3**, **NFR-7**", "Quét cấu trúc DOM trang web mục tiêu (**tối đa 30 phần tử tương tác thực tế** khớp chỉ tiêu NFR-2); gửi prompt chuẩn hóa đến **Google Gemini 3.5 Flash-Lite** để sinh kịch bản kiểm thử JSON Schema trong thời gian quy định.", "**QA Lead, QA Engineer**"],
        ["**06**", "**Kiểm duyệt kịch bản AI**", "**ai_review.html**", "**FR-4.4**, **FR-4.5**, **FR-4.6**", "Quy trình kiểm định chất lượng kịch bản 5 cấp độ (Schema, DOM Grounding, Assertion, Dry-run sandbox, Human-in-the-Loop review theo **FR-4.6**); hỗ trợ QA Lead phê duyệt, chỉnh sửa hoặc từ chối kịch bản.", "**QA Lead (Toàn quyền duyệt)**"],
        ["**07**", "**Danh sách kịch bản**", "**testcases.html**", "**FR-3.1**, **FR-3.2**\n**FR-3.6**", "Quản lý danh sách các kịch bản kiểm thử đa bước hoàn chỉnh đúng chuẩn few-shot; phân loại theo 4 mức độ nghiêm trọng (Severity: Critical, High, Medium, Low), gắn thẻ chức năng, lọc theo trạng thái (Active, Draft, Archived).", "**QA Lead, QA Engineer**"],
        ["**08**", "**Biên tập kịch bản**", "**teststep_designer.html**", "**FR-3.1**, **FR-3.3**\n**FR-3.4**, **FR-3.5**", "Biên tập chuỗi TestStep tuần tự với **đúng 8 hành động chuẩn (navigate, click, fill, hover, select_option, press_key, wait_for_selector, scroll)** và **đúng 8 loại assertion chuẩn (assert_visible, assert_not_visible, assert_text_equals, assert_text_contains, assert_url_contains, assert_url_equals, assert_value_equals, assert_element_count)**. Che giấu mật khẩu an toàn qua **biến {{password}}**.", "**QA Lead, QA Engineer**"],
        ["**09**", "**Thực thi thời gian thực**", "**realtime_runner.html**", "**FR-5.1 -> FR-5.8**\n**NFR-3**, **NFR-5**, **NFR-6**", "Khởi tạo và theo dõi tiến độ phiên chạy thời gian thực; điều phối worker chạy song song và **xử lý đồng thời (FR-5.8)**; hỗ trợ hủy phiên (**FR-5.7 CANCELLED**); cơ chế phòng vệ chặn thực thi khi dự án chưa có kịch bản hoạt động.", "**Owner, QA Lead, QA Eng / Member**"],
        ["**10**", "**Lịch sử phiên chạy**", "**history.html**", "**FR-6.1**, **FR-6.3**", "Lịch sử chi tiết các phiên kiểm thử; hiển thị trạng thái thực tế (**Completed, Failed, Cancelled**); hỗ trợ lọc theo thời gian, trạng thái và người kích hoạt.", "**Thành viên dự án**"],
        ["**11**", "**Báo cáo chi tiết phiên**", "**reports.html**", "**FR-6.2**, **FR-6.4**\n**FR-6.5**", "Báo cáo chi tiết từng kịch bản trong phiên; hiển thị log các bước thực thi TestStep, thời lượng, thông báo lỗi, **trace_path** và ảnh chụp màn hình bằng chứng sự cố tự động.", "**Thành viên dự án**"],
        ["**12**", "**Thống kê & Báo cáo**", "**analytics.html**", "**FR-7.2**, **FR-7.3**\n**FR-7.4**, **FR-7.5**", "Báo cáo phân tích chất lượng kiểm thử tổng hợp; biểu đồ phân bổ trạng thái kịch bản, phân loại mức độ nghiêm trọng, xu hướng tỷ lệ đạt và tỷ lệ chấp thuận AI.", "**Thành viên dự án**"],
        ["**13**", "**Quản trị tài khoản**", "**iam.html**", "**FR-1.2**, **FR-8.1**", "Quản lý danh sách tài khoản người dùng theo vai trò hệ thống (Admin, User), kiểm soát trạng thái kích hoạt và thiết lập quyền truy cập.", "**Admin**"],
        ["**14**", "**Cài đặt hệ thống**", "**settings.html**", "**FR-8.1**, **FR-8.2**\n**FR-8.3**, **NFR-8**", "**Giám sát trạng thái sẵn sàng của các dịch vụ hạ tầng (ThreadPoolExecutor Workers, Hàng đợi CSDL, Playwright Engine, Gemini 3.5 Flash-Lite + Fallback Models, CSDL bền vững MySQL 8.0); hiển thị danh sách SSRF Whitelist ở chế độ chỉ đọc từ settings.py / .env.**", "**Admin**"],
        ["**15**", "**Quản trị hệ thống**", "**super_admin.html**", "**FR-1.2**, **FR-8.1**\n**FR-8.2**", "Bảng điều khiển quản trị tập trung dành cho Quản trị viên hệ thống: quản lý toàn bộ các không gian dự án, tài khoản người dùng và thông số vận hành tổng thể.", "**Admin**"],
        ["**16**", "**Khung giao diện chung**", "**base.html**", "**FR-1.1**, **FR-2.2**", "Khung điều hướng chung gồm thanh Sidebar, Header toàn cục với bộ chuyển đổi dự án nhanh, chỉ báo môi trường kiểm thử và modal thao tác tạo dự án chuẩn hóa.", "**Tất cả người dùng**"]
    ]
    create_styled_table(doc, tm_headers, tm_data, [Inches(0.45), Inches(1.35), Inches(1.05), Inches(1.05), Inches(2.2), Inches(0.9)])

    # Section 8: Công nghệ & Ngôn ngữ
    doc.add_heading("8. Công nghệ & Ngôn ngữ Lựa chọn (Tech Stack Rationale)", level=1)
    tech_headers = ["Thành phần kiến trúc", "Công nghệ lựa chọn", "Lý do học thuật & Điểm mạnh đồ án"]
    tech_data = [
        ["Ngôn ngữ cốt lõi", "Python 3.12", "Ngôn ngữ hàng đầu thế giới về Tự động hóa (Automation) và Trí tuệ Nhân tạo (AI), hệ sinh thái thư viện phong phú."],
        ["Web Framework", "Django 5.1", "Kiến trúc hoàn chỉnh (Batteries-Included), tích hợp sẵn ORM mạnh mẽ, trang quản trị Admin, bảo mật CSRF/XSS chuẩn mực."],
        ["**Điều phối nền & Hàng đợi**", "**ThreadPoolExecutor + DB Queue**", "**Giải pháp đa luồng tích hợp gọn nhẹ trên Python, phù hợp hạ tầng Cloud Free Tier; trạng thái, giới hạn đồng thời, timeout và tín hiệu hủy lưu bền vững trong CSDL.**"],
        ["Tự động hóa trình duyệt", "Playwright for Python 1.48", "Thư viện Automation hiện đại của Microsoft; hỗ trợ chạy đa trình duyệt không đầu (Headless Chromium), cô lập Browser Context, ổn định hơn Selenium."],
        ["**Trí tuệ Nhân tạo (AI)**", "**Gemini 3.5 Flash-Lite + Fallback Chain**", "**Mô hình chính gemini-3.5-flash-lite kèm chuỗi dự phòng (2.5-flash-lite -> 2.5-flash -> 2.0-flash) khi gặp lỗi 404/429/503/Timeout; lưu model_name thực tế vào DB.**"],
        ["**Cơ sở dữ liệu bền vững**", "**TiDB Cloud Starter (MySQL 8.0 TLS)**", "**Lưu trữ ACID bền vững duy nhất trên TiDB Cloud Starter (tương thích MySQL 8.0, cổng 4000, TLS VERIFY_IDENTITY).**"],
        ["Giao diện người dùng", "Django Templates + Tailwind CSS", "Render nhanh chóng phía máy chủ, thiết kế Dark Glassmorphism sang trọng, không phụ thuộc build tool Node.js phức tạp."],
        ["Trực quan hóa dữ liệu", "Chart.js", "Vẽ biểu đồ tương tác mượt mà, hiển thị KPI Pass/Fail, phân bổ Severity và xu hướng chất lượng kiểm thử."]
    ]
    create_styled_table(doc, tech_headers, tech_data, [Inches(1.8), Inches(1.8), Inches(3.6)])

    # Section 9: Bảo mật và Độ tin cậy
    doc.add_heading("9. Thiết kế Bảo mật, Phòng chống SSRF & Quản lý Tài khoản Test", level=1)
    p = doc.add_paragraph()
    p.add_run("1. Cơ chế phòng chống SSRF (Server-Side Request Forgery) & Danh sách cho phép (Whitelist): ").bold = True
    p.add_run("Khi người dùng nhập URL mục tiêu, hệ thống thực hiện phân giải DNS trước khi cấp phát Playwright. Mọi địa chỉ thuộc dải loopback (127.0.0.1, ::1), dải private subnet theo RFC 1918 (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16), dải link-local (169.254.0.0/16) và metadata IP (AWS/GCP: 169.254.169.254) đều bị chặn. ")
    p.add_run("Để hỗ trợ Web Demo nội bộ deploy cùng mạng Docker: ").bold = True
    p.add_run("Cấu hình SSRF Whitelist tập trung tại settings.py và biến môi trường .env (SSRF_ALLOWED_HOSTS) do Quản trị viên hạ tầng quản lý, chỉ mở đúng hostname nội bộ nghiệp vụ (web-demo-app.internal; TUYỆT ĐỐI không đưa localhost, 127.0.0.1 hay website công khai vào whitelist); giao diện /settings/ chỉ hiển thị đọc để giám sát an toàn, không cho chỉnh sửa trực tiếp qua UI nhằm tránh rủi ro leo thang lỗ hổng. Đồng thời kích hoạt Redirect Validation kiểm tra lại IP sau mỗi chuyển hướng (page.route + page.url). ").bold = True
    p.add_run("Các website công khai (như SauceDemo, The Internet Herokuapp, DemoQA) được Playwright khởi chạy trong isolated browser context độc lập của Worker kết nối ra internet bên ngoài, hoàn toàn không truy cập tài nguyên mạng nội bộ server; do đó không đưa vào SSRF Whitelist nhằm tuân thủ nghiêm ngặt nguyên tắc Least Privilege.\n").bold = True
    p.add_run("2. Cơ chế kiểm soát Schema JSON, Tự phục hồi (Self-healing Retry) & NFR-7: ").bold = True
    p.add_run("Dữ liệu phản hồi từ Gemini API được phân tích cú pháp theo JSON Schema thông qua Pydantic. ")
    p.add_run("Luồng chuẩn (1 lượt gọi thành công) hoàn tất <= 25 giây theo NFR-7; nếu phát hiện thiếu trường hoặc sai định dạng, Worker tự động Retry tối đa 2 lần (timeout 35s/lần gọi + delay 3s/lần, tổng timeout AI Job <= 180 giây) kèm thông báo lỗi để Gemini tự sửa.\n").bold = True
    p.add_run("3. Quản lý tài khoản kiểm thử bảo mật (Test Credentials Management): ").bold = True
    p.add_run("Thông tin tài khoản test cho web demo nội bộ được lưu trữ an toàn trong trường test_credentials của bảng Project, được mã hóa đối xứng AES-256 (Fernet); trong prompt AI chỉ sử dụng biến giữ chỗ {{username}}, {{password}}; Worker Playwright giải mã và thay thế giá trị thật trong runtime (báo lỗi nếu dự án chưa cấu hình tài khoản test), tuyệt đối không gửi mật khẩu lên Gemini hay in ra log hệ thống. Quy định rõ: (1) Bước fill username được phép ghi trực tiếp giá trị tài khoản công khai (như locked_out_user, performance_glitch_user) để kiểm thử các ca biên đặc thù; (2) Mật khẩu bắt buộc luôn dùng biến {{password}}; (3) Trường test_credentials hỗ trợ cấu trúc JSON từ điển mở rộng đa tài khoản theo vai trò {'standard': {...}, 'locked': {...}} khi dự án cần quản lý nhiều tài khoản test song song.\n")
    p.add_run("4. Cơ chế cô lập phiên trình duyệt (Browser Context Isolation): ").bold = True
    p.add_run("Mỗi phiên TestRun được khởi tạo trong một BrowserContext riêng biệt của Playwright với cookie, cache và storage độc lập, tự động đóng và giải phóng bộ nhớ khi hoàn tất.\n")
    p.add_run("5. Kiểm soát lỗi và Chụp ảnh bằng chứng: ").bold = True
    p.add_run("Áp dụng timeout 10 giây cho từng thao tác phần tử. Khi phát hiện lỗi hoặc không thỏa mãn assertion, Playwright tự động chụp ảnh màn hình lưu vào media/screenshots phục vụ kỹ sư QA và Developer chẩn đoán lỗi.\n")
    p.add_run("6. Tính toán Token & Quota (Google AI Studio Free Tier): ").bold = True
    p.add_run("Để đánh giá tính khả thi tài nguyên, hệ thống hạch toán lượng token tiêu thụ trên mô hình ")
    p.add_run("Gemini 3.5 Flash-Lite (trên kế hoạch đo 30 phiên sinh):\n").bold = True
    p.add_run("• ")
    p.add_run("Ước tính đầu vào (Input Tokens): Prompt chuẩn hóa + 30 phần tử tương tác DOM rút gọn tiêu thụ khoảng 1.300 – 1.500 tokens input/request.\n").bold = True
    p.add_run("• ")
    p.add_run("Ước tính đầu ra (Output Tokens): Mảng JSON test cases đa bước tuân thủ schema tiêu thụ khoảng 800 – 1.200 tokens output/request.\n").bold = True
    p.add_run("• ")
    p.add_run("Tổng token & Tính toán Quota kể cả Retry trên kế hoạch đo 30 phiên: Mỗi request tiêu thụ 2.100 – 2.700 tokens. Với tổng quy mô thực nghiệm thống nhất 30 phiên sinh (3 website × 10 lần đo), trường hợp lý tưởng (không retry) cần 30 requests (~63.000 – 81.000 tokens); kể cả trường hợp xấu nhất mỗi phiên phải retry tối đa 2 lần (3 requests/phiên) cũng chỉ tối đa 90 requests/ngày (~189.000 – 243.000 tokens).\n").bold = True
    p.add_run("• ")
    p.add_run("Đối chiếu giới hạn Free Tier (15 RPM và 1.500 RPD — nguồn Google AI Studio Rate Limits, tra cứu tháng 11/2026): Tổng 90 requests/ngày chỉ chiếm 6% hạn mức ngày (90 / 1.500 RPD). Với cơ chế delay 3 giây giữa các lượt thử lại (khớp time.sleep(3.0) trong services.py) và giãn cách giữa các phiên đo, tốc độ gọi luôn dưới ngưỡng 15 RPM, bảo đảm 100% không vượt quá quota miễn phí.").bold = True

    # Section 10: Kế hoạch kiểm thử, Quy mô Demo & Triển khai
    doc.add_heading("10. Kế hoạch Kiểm thử Hệ thống, Quy mô Demo & Triển khai Hạ tầng", level=1)
    p = doc.add_paragraph()
    p.add_run("10.1. Kế hoạch tự kiểm thử hệ thống (System Self-Testing): ").bold = True
    p.add_run("\nHệ thống NexusAI được thiết kế bộ Unit Test và Integration Test nội bộ bao quát các thành phần cốt lõi:\n")
    p.add_run("• Test Validator Schema: Xác thực khả năng từ chối JSON sai cấu trúc của Pydantic và cơ chế tự động Retry 2 lần.\n")
    p.add_run("• Test SSRF Filter & Whitelist: Xác thực việc chặn các dải IP nội bộ, chặn redirect độc hại, và kiểm tra mở đúng hostname cho Web demo nội bộ.\n")
    p.add_run("• Test Execution Engine: Xác thực 8 loại assertion trên trang HTML kiểm thử giả lập.\n")
    p.add_run("• Test ThreadPoolExecutor & DB State: Xác thực vòng đời QUEUED -> RUNNING -> Cancel Signal trong CSDL (409 nếu đã kết thúc), giới hạn luồng đồng thời, timeout và xếp hàng FIFO FR-5.8.")

    p_vol = doc.add_paragraph()
    p_vol.add_run("10.2. Quy mô dữ liệu minh họa và kiểm thử hệ thống (Test Data Volume): ").bold = True
    p_vol.add_run("\nBộ dữ liệu seed minh họa (demo_seed.json / nexus_ai_seed_mysql.sql) khởi tạo các thông số sau (số liệu đo lường thực nghiệm AI được ghi nhận từ các job quét và chạy thật):\n").bold = True
    p_vol.add_run("• Số lượng không gian dự án (4 dự án hoạt động và 1 dự án lưu trữ thùng rác): Dự án chính SauceDemo E-Commerce Core chứa 25 kịch bản TestCase và 148 phiên chạy TestRun; các dự án còn lại có 0 TestCase / 0 TestRun nhằm kiểm chứng cơ chế chặn thực thi khi dự án chưa có kịch bản ACTIVE.\n").bold = True
    p_vol.add_run("• Số lượng kịch bản kiểm thử: 25 kịch bản TestCase AI sinh (18 kịch bản ACTIVE sẵn sàng thực thi, 6 kịch bản DRAFT chờ duyệt, 1 kịch bản ARCHIVED lưu vết từ chối).\n").bold = True
    p_vol.add_run("• Số lượng phiên chạy thực thi: 148 phiên TestRun thuộc về SauceDemo E-Commerce Core (142 phiên COMPLETED, 4 phiên FAILED do sự cố hạ tầng, 2 phiên CANCELLED theo FR-5.7).\n").bold = True
    p_vol.add_run("• Số lượng tài khoản người dùng: 5 tài khoản mẫu phân quyền theo 2 vai trò IAM hệ thống (1 Admin, 4 User) và 5 vai trò dự án (Owner, QA Lead, QA Engineer, Developer, Viewer).")

    p_dk = doc.add_paragraph()
    p_dk.add_run("10.3. Phương án đóng gói và Triển khai hạ tầng (Docker & Render Cloud): ").bold = True
    p_dk.add_run("\nHệ thống được đóng gói tối giản gồm 2 dịch vụ qua docker-compose.yml và render.yaml:\n")
    p_dk.add_run("1. Web Server + ThreadPoolExecutor + Playwright Chromium (Django 5.1 + Gunicorn `--workers 1 --threads 8`, Port 8000)\n")
    p_dk.add_run("2. ")
    p_dk.add_run("CSDL Bền vững TiDB Cloud Starter (Port 4000 qua DATABASE_URL với TLS VERIFY_IDENTITY)\n").bold = True
    p_dk.add_run("Lưu ý triển khai máy chủ: ").bold = True
    p_dk.add_run("Trong Dockerfile / build.sh bắt buộc chạy lệnh: ")
    p_dk.add_run("playwright install --with-deps chromium").bold = True
    p_dk.add_run(" để cài đặt đầy đủ các thư viện hệ thống cần thiết (libX11, libnss, libgbm) cho nhân Chromium.\n")
    p_dk.add_run("Hạ tầng vận hành & An toàn dữ liệu: ").bold = True
    p_dk.add_run("Khóa FERNET_KEY / AES-256 bảo vệ test_credentials được cấu hình qua biến môi trường .env. Cơ sở dữ liệu MySQL 8.0 bên ngoài bảo toàn toàn bộ dữ liệu sau mỗi lần container khởi động lại.")

    # Section 11: Kết luận
    doc.add_heading("11. Kết luận", level=1)
    p = doc.add_paragraph()
    p.add_run("Tài liệu Thiết kế Kiến trúc Mức cao (HLD) đã xác lập hoàn chỉnh kiến trúc phân tầng, mô hình cơ sở dữ liệu quan hệ chuẩn 3NF và luồng xử lý bất đồng bộ của hệ thống NexusAI:\n")
    p.add_run("• Kiến trúc xử lý bất đồng bộ (Hình 1 & Hình 4): ")
    p.add_run("Tách biệt tầng điều phối Web (Django) khỏi tầng thực thi nền (ThreadPoolExecutor + Playwright), lưu trạng thái và tín hiệu hủy trong CSDL, hỗ trợ giới hạn luồng đồng thời (Max 4 TestRun / 2 AI Job), timeout và nút hủy an toàn (FR-5.7, FR-5.8).\n").bold = True
    p.add_run("• Mô hình dữ liệu quan hệ bền vững (Hình 3 - ERD): ")
    p.add_run("Vận hành duy nhất trên TiDB Cloud Starter (tương thích MySQL 8.0 qua DATABASE_URL TLS VERIFY_IDENTITY) với đầy đủ 10 bảng chuẩn hóa và cơ chế lưu vết từ chối ARCHIVED.\n").bold = True
    p.add_run("• Kiểm soát AI, Xuất báo cáo & Bảo mật: ")
    p.add_run("Sử dụng Google Gemini 3.5 Flash-Lite kèm chuỗi mô hình dự phòng theo thứ tự, kiểm định 5 cấp độ (Hình 2), xuất báo cáo CSV (UTF-8 BOM)").bold = True
    p.add_run(", mã hóa tài khoản test bằng Fernet AES-256 và phòng chống SSRF đa tầng.")

    # Lưu file tài liệu HLD: B1_v5_HLD_NexusAI.docx, B1_v4_HLD_NexusAI.docx, B1_v3_HLD_NexusAI.docx, và B1_v3_HLD_NexusAI_Updated.docx
    for target_path in ['d:/ĐATN/NexusAI/docs/B1_v5_HLD_NexusAI.docx', 'd:/ĐATN/NexusAI/docs/B1_v4_HLD_NexusAI.docx', 'd:/ĐATN/NexusAI/docs/B1_v3_HLD_NexusAI.docx', 'd:/ĐATN/NexusAI/docs/B1_v3_HLD_NexusAI_Updated.docx']:
        try:
            doc.save(target_path)
            print(f"Successfully built and saved to {target_path}!")
        except PermissionError:
            alt_path = target_path.replace('.docx', '_Temp.docx')
            doc.save(alt_path)
            print(f"Note: {target_path} is opened in Word. Saved to {alt_path} successfully!")

if __name__ == '__main__':
    build_hld_document()
