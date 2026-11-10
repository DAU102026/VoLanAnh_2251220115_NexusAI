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

def add_image_figure(doc, img_path, caption_text, width_inches=6.2):
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_img.add_run()
        run.add_picture(img_path, width=Inches(width_inches))
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_cap = p_cap.add_run(caption_text)
        run_cap.font.name = 'Times New Roman'
        run_cap.font.size = Pt(11.5)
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

    r_topic_name = p_topic.add_run("XÂY DỰNG HỆ THỐNG TỰ ĐỘNG PHÂN TÍCH, SINH VÀ\nTHỰC THI TEST CASE CHO ỨNG DỤNG WEB\nSỬ DỤNG TRÍ TUỆ NHÂN TẠO\n")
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
        ("Giảng viên hướng dẫn", ":", "Hội đồng Giảng viên Hướng dẫn ĐATN - Khoa CNTT"),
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
                       "HIGH-LEVEL DESIGN DOCUMENT – VERSION 2.1")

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
    
    run_t3 = p_title.add_run("ĐỀ TÀI: XÂY DỰNG HỆ THỐNG TỰ ĐỘNG PHÂN TÍCH, SINH VÀ THỰC THI TEST CASE CHO ỨNG DỤNG WEB SỬ DỤNG TRÍ TUỆ NHÂN TẠO (NEXUSAI)\n(Phiên bản nâng cấp 2.1: Tiếp thu và giải quyết toàn diện nhận xét Lần 2 của GVHD)")
    run_t3.font.name = 'Times New Roman'
    run_t3.font.size = Pt(10.5)
    run_t3.font.italic = True
    run_t3.font.color.rgb = RGBColor(71, 85, 105)
    
    doc.add_paragraph()
    
    # Document Metadata Table
    meta_headers = ["Thuộc tính", "Nội dung đặc tả thiết kế kiến trúc"]
    meta_data = [
        ["Tên đề tài chính thức", "Xây dựng hệ thống tự động phân tích, sinh và thực thi Test Case cho ứng dụng Web sử dụng trí tuệ nhân tạo"],
        ["Tên thương mại sản phẩm", "NexusAI – Nền tảng kiểm thử giao diện tự động hóa thông minh tích hợp AI"],
        ["Loại tài liệu", "High-Level Design Document (HLD)"],
        ["Kiến trúc hệ thống", "Hệ thống Phân tầng kết hợp Hàng đợi tác vụ bất đồng bộ (Django 5.1 + Celery & Redis Task Broker + Worker Engine)"],
        ["Sinh viên thực hiện", "Võ Lan Anh (MSSV: 2251220115, Lớp: 22CT3, Khóa: 2022 – 2026)"],
        ["Giảng viên hướng dẫn", "Hội đồng Giảng viên Hướng dẫn ĐATN - Khoa Công nghệ Thông tin"],
        ["Cơ sở đào tạo", "Trường Đại học Kiến trúc Đà Nẵng (DAU)"],
        ["Phiên bản tài liệu", "2.1 (Hoàn thiện toàn diện: Bìa chuẩn tên đăng ký, Mục lục tự động, Khắc phục câu từ AI/Express, Sơ đồ Kiến trúc phân tách External Services & Worker đọc CSDL, Sơ đồ ERD chuẩn hóa bảng AIGenerationJob, Bỏ số đo bịa thay bằng phương pháp đo lường, Bổ sung SSRF Whitelist, Redirect Validation, Quy mô demo và Chi tiết vận hành)"]
    ]
    create_styled_table(doc, meta_headers, meta_data, [Inches(2.2), Inches(4.5)])
    
    # Section 1
    doc.add_heading("1. Mục đích và Phạm vi thiết kế (Purpose & Scope)", level=1)
    p = doc.add_paragraph()
    p.add_run("1.1. Mục đích: ").bold = True
    p.add_run("Tài liệu HLD xác định kiến trúc tổng thể, các phân tầng hệ thống, thiết kế thành phần, mô hình cơ sở dữ liệu quan hệ chi tiết (ERD), luồng tuần tự xử lý dữ liệu và danh mục API của hệ thống NexusAI. Tài liệu giải quyết triệt để rủi ro nghẽn tài nguyên do chạy Playwright trong request HTTP bằng kiến trúc ")
    p.add_run("Worker nền bất đồng bộ (Celery + Redis Broker)").bold = True
    p.add_run(", đồng thời chuẩn hóa kịch bản đa bước TestStep, mô hình theo dõi AIGenerationJob và khung đánh giá chất lượng test case do AI sinh.")
    
    p = doc.add_paragraph()
    p.add_run("1.2. Phạm vi: ").bold = True
    p.add_run("Bao phủ toàn bộ kiến trúc từ giao diện người dùng, máy chủ điều phối web Django, hàng đợi tác vụ Redis, các tiến trình Celery Background Workers độc lập quản lý Playwright Headless Chromium và Google Gemini AI, đến tầng lưu trữ quan hệ MySQL 8.0.")

    # Section 2
    doc.add_heading("2. Nguyên tắc và Giả định thiết kế kiến trúc", level=1)
    p = doc.add_paragraph()
    p.add_run("1. ").bold = True
    p.add_run("Nguyên tắc phân tách xử lý nặng (Zero-Blocking Web Architecture): ").bold = True
    p.add_run("Các tác vụ tốn thời gian như cào dữ liệu DOM bằng trình duyệt, phân tích ngữ cảnh qua LLM, và thực thi các bước kiểm thử UI TUYỆT ĐỐI không chạy đồng bộ trong luồng request HTTP. Toàn bộ xử lý nặng được chuyển sang Background Worker thông qua Message Broker.\n")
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
         "Tiếp nhận request từ client, kiểm tra xác thực và phân quyền (System Role: Admin, User & Project Role), lọc URL chặn SSRF (kèm Whitelist web demo và kiểm tra redirect), tiếp nhận lệnh chạy test, tạo bản ghi TestRun (status QUEUED), đẩy job vào Redis Broker và trả về ngay HTTP 202 (<100ms)."],
        ["3. Task Broker & Queue Layer\n(Hàng đợi tác vụ)", 
         "Redis In-Memory Broker 7.x, Celery Task Queue", 
         "Đóng vai trò Message Broker lưu trữ hàng đợi tác vụ (scan_and_generate_queue, test_execution_queue); điều phối phân phát job cho các Worker tiến trình nền một cách tin cậy."],
        ["4. Background Worker Engine\n(Động cơ Worker nền)", 
         "Celery Background Workers, Playwright for Python 1.48 (Headless Chromium), **Google Gemini 2.5 Flash Pipeline**", 
         "Tiêu thụ job từ Redis, cấp phát Browser Context độc lập, cào DOM trang web, gửi prompt sang Gemini AI, xử lý Retry 2 lần nếu sai Schema, thẩm định chất lượng kịch bản, đọc TestCase/TestStep từ CSDL, tuần tự thực thi từng TestStep, đối chiếu Assertion, chụp ảnh screenshot bằng chứng và ghi nhận TestResult."],
        ["5. Persistence & Storage Layer\n(Tầng dữ liệu & Lưu trữ)", 
         "MySQL 8.0 RDBMS, Django ORM, Local File System / Media Storage", 
         "Quản lý lưu trữ quan hệ có cấu trúc: Users, UserProfile (Admin, User), Project (test_credentials, is_deleted), ProjectMember (5 vai trò), TestCase (**generation_job_id**), TestStep (**chuẩn hóa hành động navigate**), AIGenerationJob (theo dõi token, **scanned_elements_json / extracted_dom**, thời gian, **thống nhất bộ đếm generated_count, approved_count, rejected_count**), TestRun (**User 1-N TestRun qua triggered_by_id**), TestResult (lưu snapshot các bước, **trace_path**), AIEvaluationLog (**dry_run_status**, **User 1-N AIEvaluationLog qua reviewer_id**); **lưu vết từ chối bằng ARCHIVED**; lưu trữ file ảnh chụp màn hình lỗi (Failure Screenshots) và trace logs."],
        ["6. External Services\n(Hệ thống bên ngoài)", 
         "**Google Gemini 2.5 Flash API**, Target Websites (Web Demo, SauceDemo, The-Internet, DemoQA)", 
         "Dịch vụ đám mây AI tiếp nhận prompt DOM rút gọn và suy luận JSON test case; Các website mục tiêu được Playwright truy cập để cào cấu trúc DOM và thực thi kiểm thử."]
    ]
    create_styled_table(doc, arch_headers, arch_data, [Inches(1.8), Inches(1.8), Inches(3.4)])

    # Section 4: Thiết kế chi tiết các thành phần chính
    doc.add_heading("4. Thiết kế chi tiết các thành phần chính (Detailed Components)", level=1)
    
    p = doc.add_paragraph()
    p.add_run("4.1. Cơ chế Asynchronous Worker và Giải quyết bài toán Blocking Request: ").bold = True
    p.add_run("\nTrong phiên bản ban đầu, Playwright được gọi trực tiếp bên trong View của Django. Khi thực thi kiểm thử 10-20 kịch bản hoặc cào trang web phức tạp, request HTTP bị treo trong 30-120 giây, gây ra:\n")
    p.add_run("• Lỗi HTTP Gateway Timeout (504 Timeout) từ phía Client.\n")
    p.add_run("• Chiếm dụng toàn bộ thread của web server, làm sập hệ thống khi có nhiều người dùng đồng thời.\n")
    p.add_run("• Xung đột kỹ thuật: Playwright Sync API không tương thích với luồng Async View của Django.\n")
    p.add_run("Giải pháp trong phiên bản 2.1: ").bold = True
    p.add_run("Áp dụng mô hình Celery Worker + Redis Queue. Web View chỉ thực hiện kiểm tra nghiệp vụ trong 50ms, tạo phiên TestRun trạng thái QUEUED, đẩy task ID vào Redis và phản hồi ngay mã HTTP 202 Accepted. Việc khởi tạo Chromium và chạy kịch bản hoàn toàn diễn ra trong Celery Worker độc lập. Client sử dụng cơ chế Polling định kỳ mỗi 1.5 giây đến API GET /api/test-runs/<id>/status/ để cập nhật tiến độ mượt mà.")

    p_dom = doc.add_paragraph()
    p_dom.add_run("4.2. Kỹ thuật rút gọn DOM (DOM Pruning) & Thứ tự ưu tiên Selector:").bold = True
    p_dom.add_run("\nĐể giải quyết bài toán tràn Token và tối ưu chi phí LLM, hệ thống xây dựng quy trình rút gọn DOM 4 bước:\n")
    p_dom.add_run("1. Lọc thẻ tương tác: Chỉ trích xuất các thẻ <button>, <input>, <a>, <select>, <textarea>, [role='button'].\n")
    p_dom.add_run("2. Lược bỏ thẻ rác & ẩn: Loại bỏ các thẻ <script>, <style>, <svg>, <path>, <iframe> và phần tử có display:none / visibility:hidden.\n")
    p_dom.add_run("3. Giới hạn số lượng phần tử: Trích xuất tối đa 30 phần tử tương tác tiêu biểu nhất.\n")
    p_dom.add_run("4. Bảng chấm điểm thứ tự ưu tiên Selector bền vững: ")
    p_dom.add_run("data-testid / data-cy (100đ) > id (90đ) > name (80đ) > role/text (70đ) > class (50đ)").bold = True
    p_dom.add_run(" (thống nhất tuyệt đối giữa bảng đặc tả SRS, tài liệu HLD và Hình 2, ưu tiên thuộc tính chuyên biệt kiểm thử, giảm nguy cơ gãy test khi website đổi giao diện).")

    p_schema = doc.add_paragraph()
    p_schema.add_run("4.3. Đặc tả JSON Schema & Prompt mẫu chuẩn hóa gửi cho Gemini AI:").bold = True
    p_schema.add_run("\nMô hình Google Gemini 2.5 Flash được cấu hình System Instruction nghiêm ngặt, bắt buộc phản hồi theo JSON Schema chuẩn (hỗ trợ đủ 8 action_type gồm scroll; các trường assertion_type và expected_value là tùy chọn/nullable; input_value sử dụng biến giữ chỗ {{username}} và {{password}} để bảo vệ thông tin đăng nhập):")

    p_code = doc.add_paragraph()
    p_code.paragraph_format.left_indent = Inches(0.4)
    r_schema = p_code.add_run(
        "{\n"
        '  "title": "string",\n'
        '  "description": "string",\n'
        '  "severity": "CRITICAL | HIGH | MEDIUM | LOW",\n'
        '  "priority": "P1 | P2 | P3",\n'
        '  "steps": [\n'
        '    {\n'
        '      "step_order": 1,\n'
        '      "action_type": "navigate | click | fill | hover | select_option | press_key | wait_for_selector | scroll",\n'
        '      "target_selector": "string (theo thứ tự ưu tiên data-testid > id > name > text)",\n'
        '      "input_value": "string (sử dụng {{username}} hoặc {{password}} nếu là thông tin tài khoản)",\n'
        '      "assertion_type": "assert_visible | assert_text_equals | assert_url_contains... | null",\n'
        '      "expected_value": "string | null",\n'
        '      "expected_error_message": "string | null",\n'
        '      "description": "string"\n'
        '    }\n'
        '  ]\n'
        "}"
    )
    r_schema.font.name = 'Consolas'
    r_schema.font.size = Pt(10)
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
         "Phản hồi từ **Gemini 2.5 Flash** phải khớp với JSON Schema quy định: đầy đủ các trường title, severity, priority, mảng steps. Nếu sai cấu trúc, kích hoạt cơ chế Retry tối đa 2 lần kèm feedback lỗi để AI tự sửa trước khi ghi log từ chối."],
        ["Level 2: Độ bám sát DOM\n(DOM Grounding)", 
         "Playwright DOM Selector Matching Engine", 
         "**Quy tắc Level 2 & Quy định trang sau: Mọi selector trên URL ban đầu phải thực sự tồn tại trên mảng 30 phần tử DOM đã cào. Các bước đứng sau hành động navigate sang URL mới hoặc click form submit được xem là bối cảnh trang mới, không bắt buộc dò DOM tĩnh mà kiểm tra bằng text/URL (ví dụ: assert_text_contains 'Products', assert_url_contains).**"],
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
    p_bench.add_run("):").bold = True
    bench_headers = ["Website Thử Nghiệm", "Số trang đo", "Số lần sinh/trang", "Tiêu chuẩn Ground-truth", "Phương pháp đo độ bao phủ DOM", "Kiểm soát thời gian sinh"]
    bench_data = [
        ["1. Web Demo Nội bộ\n(Ecommerce App)", "3 trang (Login, Catalog, Cart)", "**10 lần độc lập (Tổng 10 phiên)**", "**Chỉ số 3: Đo tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (Initial Execution Success Rate - không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).**", "Đếm số element trong test / 30 element DOM (**scanned_elements_json**)", "Timestamp bảng AIGenerationJob (từ **PENDING** đến **COMPLETED**; Target 12-18s)"],
        ["2. Saucedemo.com\n(Swag Labs)", "3 trang (Login, Inventory, Checkout)", "**10 lần độc lập (Tổng 10 phiên)**", "**Chỉ số 3: Đo tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (Initial Execution Success Rate - không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).**", "Đếm số element trong test / 30 element DOM (**scanned_elements_json**)", "Timestamp bảng AIGenerationJob (từ **PENDING** đến **COMPLETED**; Target 12-18s)"],
        ["3. The-internet.herokuapp.com", "3 trang (Form Auth, Dropdown, Add/Remove)", "**10 lần độc lập (Tổng 10 phiên)**", "**Chỉ số 3: Đo tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (Initial Execution Success Rate - không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).**", "Đếm số element trong test / 30 element DOM (**scanned_elements_json**)", "Timestamp bảng AIGenerationJob (từ **PENDING** đến **COMPLETED**; Target 12-18s)"]
    ]
    create_styled_table(doc, bench_headers, bench_data, [Inches(1.8), Inches(1.1), Inches(1.1), Inches(1.2), Inches(1.2), Inches(1.2)])

    # Section 5: Thiết kế Cơ sở dữ liệu Mức cao & Sơ đồ ERD
    doc.add_heading("5. Thiết kế Cơ sở dữ liệu Mức cao & Sơ đồ ERD", level=1)
    p = doc.add_paragraph()
    p.add_run("Mô hình cơ sở dữ liệu quan hệ của NexusAI được chuẩn hóa ở dạng chuẩn 3NF trên hệ quản trị cơ sở dữ liệu ")
    p.add_run("MySQL 8.0").bold = True
    p.add_run(", giải quyết hoàn toàn các yêu cầu bổ sung của GVHD về: ")
    p.add_run("TestStep, Assertion, TestRun, TestResult, ProjectMember, AIEvaluationLog, AIGenerationJob").bold = True
    p.add_run(":")

    # Insert ERD Diagram Image
    add_image_figure(doc, 'docs/images/erd_diagram.png', 
                     "Hình 3: Sơ đồ Thực thể Quan hệ Cơ sở Dữ liệu (ERD) hoàn chỉnh của NexusAI (Bổ sung 3 liên kết: Project 1-N AIGenerationJob, User 1-N TestRun, User 1-N AIEvaluationLog)", 6.2)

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
         "id (PK), name, url, description, test_credentials (AES-256), is_deleted (BOOL), owner_id (FK), created_at, updated_at", 
         "N:1 với User (Owner)\n1:N với ProjectMember (CASCADE)\n1:N với TestCase (CASCADE)\n1:N với TestRun (CASCADE)\n**1:N với AIGenerationJob (CASCADE)**", 
         "Dự án kiểm thử phần mềm; chứa URL website mục tiêu, credentials mã hóa AES-256 và cờ xóa mềm is_deleted."],
        ["ProjectMember", 
         "id (PK), project_id (FK), user_id (FK), role (**OWNER, QA_LEAD, QA_ENGINEER, DEVELOPER, VIEWER**), joined_at", 
         "N:1 với Project (CASCADE)\nN:1 với User (CASCADE)\nUNIQUE(project, user)", 
         "Thực thể liên kết thành viên dự án và phân quyền nhóm (Project-level RBAC) gồm **5 vai trò: Owner, QA Lead, QA Engineer, Developer, Viewer**."],
        ["TestCase", 
         "id (PK), project_id (FK), **generation_job_id (FK -> AIGenerationJob, nullable)**, name, description, severity (CRITICAL, HIGH, MEDIUM, LOW), priority (P1, P2, P3), is_ai_generated, status (ACTIVE, DRAFT, **ARCHIVED**), created_at", 
         "N:1 với Project (CASCADE)\n**N:1 với AIGenerationJob (SET_NULL)**\n1:N với TestStep, TestResult, AIEvaluationLog", 
         "Kịch bản kiểm thử tổng thể; liên kết với AIGenerationJob qua **generation_job_id** để biết nguồn gốc sinh. **Xử lý trạng thái Từ chối (Reject): chuyển kịch bản sang trạng thái ARCHIVED (Lưu vết, không xóa vật lý CASCADE) để bảo toàn bản ghi đánh giá và không làm sai lệch tỷ lệ chấp thuận AI (approved_count / generated_count)**."],
        ["TestStep", 
         "id (PK), test_case_id (FK), step_order (INT), action_type (**navigate, click, fill, hover, select_option, press_key, wait_for_selector, scroll**), target_selector, input_value, assertion_type (**assert_visible, assert_not_visible, assert_text_equals, assert_text_contains, assert_url_contains, assert_url_equals, assert_value_equals, assert_element_count**), expected_value, expected_error_message, description", 
         "N:1 với TestCase (CASCADE)\nORDER BY step_order", 
         "Bước thực thi chi tiết trong kịch bản; lưu **đủ 8 hành động chuẩn (dùng từ đầy đủ navigate, bỏ nav)**, **đủ 8 loại assertion chuẩn** và thông điệp lỗi kỳ vọng."],
        ["AIGenerationJob", 
         "id (PK), project_id (FK), target_url, status (**PENDING, CRAWLING, GENERATING, COMPLETED, FAILED**), prompt_tokens, completion_tokens, duration, **thống nhất bộ đếm: generated_count, approved_count, rejected_count**, **scanned_elements_json (JSON danh sách 30 phần tử DOM đã quét)**, created_by_id (FK), created_at", 
         "**N:1 với Project (CASCADE)**\n**N:1 với User (created_by_id, SET_NULL)**\n**1:N với TestCase (generation_job_id)**", 
         "Theo dõi phiên sinh test bằng AI: URL, số token tiêu thụ, **mảng 30 phần tử DOM đã quét (scanned_elements_json)**, thời gian chạy, **thống nhất bộ đếm: generated_count, approved_count, rejected_count**."],
        ["TestRun", 
         "id (PK), project_id (FK), run_code (VARCHAR, UNIQUE), trigger_type (MANUAL), status (**QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED**), total_tests, passed_tests, failed_tests, error_tests, duration, **triggered_by_id (FK -> User.id)**, started_at, completed_at", 
         "N:1 với Project (CASCADE)\n**N:1 với User (triggered_by_id, SET_NULL)**\n1:N với TestResult", 
         "Phiên thực thi kiểm thử tổng thể; **liên kết User (1-N) TestRun qua triggered_by_id**; lưu siêu dữ liệu và trạng thái phiên chạy ngầm kích hoạt thủ công."],
        ["TestResult", 
         "id (PK), test_run_id (FK), test_case_id (FK), status (PASSED, FAILED, ERROR), duration, error_message, failed_step_number, screenshot_path, **trace_path (lưu đường dẫn trace/video thực thi Playwright)**, step_results_log (JSON snapshot), executed_at", 
         "N:1 với TestRun (CASCADE)\nN:1 với TestCase (SET_NULL)", 
         "Kết quả chi tiết của từng TestCase trong phiên chạy; lưu snapshot các bước tại thời điểm chạy, ảnh chụp màn hình lỗi và **đường dẫn file trace/video thực thi (trace_path)**."],
        ["AIEvaluationLog", 
         "id (PK), test_case_id (FK), schema_valid (BOOL), dom_grounded (BOOL), assertion_valid (BOOL), **dry_run_status (NOT_RUN, PASSED, FAILED - lưu trạng thái kiểm tra chạy thử Level 4)**, quality_score (FLOAT 0-100), validation_details (JSON), review_status (APPROVED, MODIFIED, REJECTED), **reviewer_id (FK -> User.id)**, created_at", 
         "N:1 với TestCase (CASCADE)\n**N:1 với User (reviewer_id, SET_NULL)**", 
         "Nhật ký đánh giá chất lượng test case AI sinh; **liên kết User (1-N) AIEvaluationLog qua reviewer_id**; lưu điểm chất lượng, **trạng thái dry-run (dry_run_status)**, chi tiết kiểm định và người duyệt."]
    ]
    create_styled_table(doc, erd_headers, erd_data, [Inches(1.5), Inches(2.3), Inches(1.5), Inches(2.0)])

    p_del = doc.add_paragraph()
    p_del.add_run("Quy tắc xử lý xóa dự án (Project Deletion Policy):").bold = True
    p_del.add_run("\n• Xóa mềm (Soft Delete - Mặc định): Trường is_deleted được gán True. Dự án bị ẩn khỏi giao diện chung nhưng toàn bộ TestCase, TestRun, TestResult được bảo toàn phục vụ kiểm toán trong 30 ngày (cho phép khôi phục qua API restore).\n")
    p_del.add_run("• Xóa vĩnh viễn (Hard Delete): Sau 30 ngày xóa mềm, Celery Beat task chạy lúc 00:00 hàng ngày sẽ tự động xóa vĩnh viễn (Hard Delete) khỏi CSDL với cơ chế ON DELETE CASCADE và dọn dẹp các tệp ảnh chụp lỗi trên ổ cứng.")

    # Section 6: Thiết kế luồng dữ liệu & Sơ đồ tuần tự
    doc.add_heading("6. Thiết kế luồng dữ liệu & Sơ đồ tuần tự (Sequence Diagrams)", level=1)
    p = doc.add_paragraph()
    p.add_run("Các tương tác giữa Người dùng, Máy chủ Web Django, Hàng đợi Redis, Worker nền, Playwright Engine và Cơ sở dữ liệu được thể hiện trực quan qua các sơ đồ tuần tự:")

    # Insert Sequence Diagram Image
    add_image_figure(doc, 'docs/images/sequence_diagrams.png', 
                     "Hình 4: Sơ đồ tuần tự Luồng Quét DOM & Sinh Test bằng AI (trái) và Luồng Chạy Test Worker nền (phải)", 6.4)

    p = doc.add_paragraph()
    p.add_run("6.1. Luồng 1: Quét DOM và sinh test case bằng AI (kèm nhánh xử lý lỗi & Retry): ").bold = True
    p.add_run("\n1. Người dùng gửi yêu cầu: POST /api/ai/scan-and-generate/ kèm URL mục tiêu và project_id.\n")
    p.add_run("2. Django API kiểm tra quyền truy cập và thực hiện lọc an toàn chống tấn công SSRF (kiểm tra hostname theo SSRF Whitelist).\n")
    p.add_run("   [Nhánh lỗi SSRF]: Nếu URL trỏ về IP nội bộ ngoài Whitelist, trả về ngay HTTP 400 Bad Request, dừng quy trình.\n")
    p.add_run("3. Django tạo bản ghi AIGenerationJob trạng thái ")
    p.add_run("PENDING").bold = True
    p.add_run(", đẩy job scan_and_generate_task vào Redis Queue, trả về ngay HTTP 202 kèm task_id.\n")
    p.add_run("4. Celery Worker nhận job, chuyển job sang ")
    p.add_run("CRAWLING").bold = True
    p.add_run(", mở Playwright Chromium headless, truy cập URL (kiểm tra an toàn redirect) và trích xuất danh sách 30 phần tử tương tác (lưu vào ")
    p.add_run("scanned_elements_json").bold = True
    p.add_run(").\n")
    p.add_run("5. Worker chuyển job sang ")
    p.add_run("GENERATING").bold = True
    p.add_run(", gửi cấu trúc DOM sang ")
    p.add_run("Google Gemini 2.5 Flash API").bold = True
    p.add_run(" kèm System Prompt quy định chặt chẽ JSON Schema (timeout 30s).\n")
    p.add_run("6. AI phản hồi mảng JSON; Worker kích hoạt bộ kiểm định Pydantic JSON Schema:\n")
    p.add_run("   [Nhánh lỗi Schema & Retry]: Nếu JSON sai cấu trúc, Worker tự động gọi lại Gemini (Retry tối đa 2 lần, ")
    p.add_run("delay 4–5s").bold = True
    p.add_run(") kèm thông điệp lỗi để AI tự sửa.\n")
    p.add_run("   [Nhánh lỗi Quota / 429]: Nếu gặp Rate Limit, cập nhật AIGenerationJob sang FAILED kèm thông điệp thân thiện.\n")
    p.add_run("7. Thẩm định Cấp độ 2 DOM Grounding: Đối chiếu selector trên trang ban đầu; ")
    p.add_run("các bước trang sau (sau navigate hoặc click submit) được xem là bối cảnh trang mới, kiểm tra bằng text/URL (ví dụ: assert_text_contains 'Products', assert_url_contains).\n").bold = True
    p.add_run("8. Worker lưu các kịch bản đạt chuẩn vào Database với trạng thái DRAFT (kèm ")
    p.add_run("generation_job_id").bold = True
    p.add_run("), cập nhật AIGenerationJob (token, duration, ")
    p.add_run("thống nhất bộ đếm: generated_count, approved_count, rejected_count").bold = True
    p.add_run(") sang ")
    p.add_run("COMPLETED").bold = True
    p.add_run(".\n")
    p.add_run("9. Client gọi AJAX Polling kiểm tra tiến độ và hiển thị kịch bản DRAFT để QA phê duyệt.")

    p = doc.add_paragraph()
    p.add_run("6.2. Luồng 2: Khởi chạy kiểm thử bất đồng bộ với Worker nền: ").bold = True
    p.add_run("\n1. Người dùng bấm 'Chạy Kiểm Thử': Gửi request POST /api/test-runs/create/ kèm project_id (liên kết ")
    p.add_run("User (1-N) TestRun qua triggered_by_id").bold = True
    p.add_run(").\n")
    p.add_run("2. Django API khởi tạo bản ghi TestRun ở trạng thái QUEUED, đẩy job execute_test_run_task vào Redis.\n")
    p.add_run("3. Django trả về ngay HTTP 202 Accepted kèm run_id và run_code cho Frontend (<100ms).\n")
    p.add_run("4. Celery Worker tiêu thụ job từ Redis, cập nhật trạng thái TestRun sang RUNNING.\n")
    p.add_run("5. Worker mở phiên Playwright Chromium cô lập, đọc TestCase và TestStep từ CSDL và tuần tự chạy từng bước.\n")
    p.add_run("6. Với mỗi TestStep, Playwright thực hiện action (")
    p.add_run("navigate").bold = True
    p.add_run(", click, fill, hover, select_option, press_key, wait_for_selector, scroll) và kiểm tra điều kiện assertion.\n")
    p.add_run("7. Nếu xảy ra lỗi hoặc timeout 10s: Worker chụp ảnh màn hình lưu vào media/screenshots và ghi nhận thông điệp lỗi chi tiết.\n")
    p.add_run("8. Worker tạo bản ghi TestResult chi tiết cho từng TestCase (lưu snapshot các bước đã chạy, ảnh chụp màn hình lỗi và ")
    p.add_run("đường dẫn trace/video thực thi Playwright trace_path").bold = True
    p.add_run(") và cập nhật TestRun sang COMPLETED.\n")
    p.add_run("9. Frontend Polling liên tục cập nhật thanh tiến trình (0-100%) và tự động chuyển sang trang báo cáo khi hoàn tất.")

    # Section 7: Danh mục API & URL Endpoints
    doc.add_heading("7. Danh mục Danh sách URL & API Endpoints", level=1)
    p = doc.add_paragraph()
    p.add_run("Bảng ma trận đặc tả kỹ thuật chi tiết toàn bộ các đường dẫn URL và RESTful API Endpoints của NexusAI:")

    api_headers = ["Phương thức", "Đường dẫn URL Endpoint", "Tên Handler", "Quyền hạn", "Payload / Tham số", "Mô tả chức năng"]
    api_data = [
        ["GET", "/login/", "login_view", "Public", "None", "Giao diện đăng nhập hệ thống"],
        ["POST", "/login/", "login_view", "Public", "username, password", "Xác thực và tạo session đăng nhập"],
        ["GET/POST", "/logout/", "logout_view", "Authenticated", "None", "Hủy session và đăng xuất"],
        ["GET", "/dashboard/", "dashboard_view", "Authenticated", "None", "Hiển thị trang Dashboard và các thẻ KPI"],
        ["GET", "/projects/", "projects_view", "Authenticated", "None", "Danh sách dự án của người dùng"],
        ["POST", "/projects/create/", "create_project_view", "Standard User", "name, url, description", "Tạo dự án kiểm thử mới (người tạo là Owner)"],
        ["GET", "/projects/<id>/", "project_detail_view", "Project Member", "id (URL)", "Xem chi tiết dự án và danh sách kịch bản"],
        ["PUT/POST", "/projects/<id>/", "update_project_view", "Project Owner", "name, url, test_credentials", "Cập nhật thông tin dự án, URL website, tài khoản test (Hỗ trợ PUT qua AJAX Fetch hoặc POST cho HTML Form)"],
        ["POST", "/projects/<id>/members/add/", "add_project_member", "Project Owner", "user_id, role", "Thêm thành viên vào dự án (ProjectMember)"],
        ["PUT/POST", "/projects/<id>/members/<user_id>/", "update_project_member_role", "Project Owner", "role (OWNER, QA_LEAD...)", "Thay đổi vai trò của thành viên trong dự án (FR-2.4) (Hỗ trợ PUT qua AJAX Fetch hoặc POST cho Form)"],
        ["POST", "/projects/<id>/members/<uid>/remove/", "remove_project_member", "Project Owner", "id, uid (URL)", "Xóa thành viên khỏi dự án"],
        ["POST", "/projects/<id>/delete/", "delete_project_view", "Project Owner", "id (URL)", "Xóa dự án (hỗ trợ xóa mềm 30 ngày / xóa cứng cascade)"],
        ["POST", "/projects/<id>/restore/", "restore_project_view", "Project Owner", "id (URL)", "Khôi phục dự án đã xóa mềm trong hạn 30 ngày"],
        ["GET", "/testcases/", "testcases_view", "Project Member", "project (query param)", "Xem bảng test case có lọc theo dự án"],
        ["POST", "/testcases/create/", "create_testcase_view", "QA Lead/Eng", "{ project_id, name, steps... }", "Tạo test case thủ công kèm TestStep (nhận project_id)"],
        ["GET/POST", "/testcases/<id>/edit/", "edit_testcase_view", "QA Lead/Eng", "JSON test case + steps", "Sửa test case và danh sách TestStep"],
        ["POST", "/testcases/<id>/delete/", "delete_testcase_view", "QA Lead/Eng", "id (URL)", "Xóa test case khỏi cơ sở dữ liệu"],
        ["POST", "/api/ai/scan-and-generate/", "api_ai_generate", "QA Lead/Eng", "{ url, project_id }", "Chặn SSRF Whitelist, đẩy job quét DOM & sinh test vào Celery"],
        ["GET", "/api/ai/tasks/<task_id>/status/", "api_ai_task_status", "QA Lead/Eng", "task_id (URL)", "AJAX kiểm tra tiến độ quét DOM và sinh test AI"],
        ["POST", "/api/ai/testcases/<id>/review/", "api_review_ai_testcase", "QA Lead", "{ action: approve/modify/reject }", "Phê duyệt kịch bản DRAFT do AI sinh"],
        ["POST", "/api/ai/projects/<id>/approve-all/", "api_approve_all_testcases", "QA Lead", "{ project_id }", "Duyệt nhanh tất cả kịch bản DRAFT để demo"],
        ["POST", "/api/test-runs/create/", "api_create_test_run", "QA Lead/Eng", "{ project_id }", "Tạo TestRun (QUEUED), đẩy job chạy vào Redis"],
        ["GET", "/api/test-runs/<id>/status/", "api_test_run_status", "Project Member", "id (URL)", "AJAX Polling tiến độ thực thi TestRun (0-100%)"],
        ["GET", "/test-runs/<id>/", "test_run_detail_view", "Project Member", "id (URL)", "Trang báo cáo chi tiết phiên TestRun"],
        ["GET", "/test-results/<id>/screenshot/", "serve_screenshot", "Project Member", "id (URL)", "Xem ảnh chụp màn hình bằng chứng lỗi"],
        ["GET", "/api/reports/export/", "export_test_report", "QA Lead/Eng", "{ run_id, format }", "Xuất báo cáo kết quả kiểm thử sang Excel/PDF (FR-6.5)"],
        ["GET", "/analytics/", "analytics_view", "Project Member", "None", "Bảng thống kê Pass/Fail và biểu đồ xu hướng"],
        ["GET", "/settings/", "settings_view", "Admin", "None", "Giám sát trạng thái hạ tầng, cấu hình SSRF Whitelist"]
    ]
    create_styled_table(doc, api_headers, api_data, [Inches(0.8), Inches(2.0), Inches(1.3), Inches(1.0), Inches(1.6), Inches(2.0)])

    # Section 7.2: Ma trận đối chiếu Màn hình Giao diện Hệ thống với Yêu cầu Nghiệp vụ
    doc.add_heading("7.2. Bảng đối chiếu Màn hình Giao diện Hệ thống với Yêu cầu Nghiệp vụ (Traceability Matrix)", level=2)
    p_tm = doc.add_paragraph()
    p_tm.add_run("Bảng ma trận truy xuất nguồn gốc kỹ thuật chi tiết đối chiếu 16 màn hình giao diện hệ thống với các yêu cầu chức năng (FR) và phi chức năng (NFR), liên kết trực tiếp với các đường dẫn URL và thành phần kiến trúc tương ứng:")

    tm_headers = ["STT", "Màn Hình Giao Diện", "File Mẫu (Template)", "Mã Yêu Cầu SRS", "Chức Năng & Nghiệp Vụ Tương Ứng", "Vai Trò Quyền Hạn"]
    tm_data = [
        ["**01**", "**Đăng nhập hệ thống**", "**auth.html**", "**FR-1.1**, **FR-1.2**\n**NFR-1**", "Xác thực tài khoản an toàn (Username/Password), cấp phiên làm việc JWT/Session, kiểm tra quyền truy cập hệ thống; **không lưu lộ mật khẩu**.", "**Tất cả người dùng**"],
        ["**02**", "**Tổng quan (Dashboard)**", "**dashboard.html**", "**FR-7.1**, **FR-7.2**\n**FR-7.4**", "**5 thẻ KPI thống nhất (4 Dự án, 25 TestCases: 18 Active / 6 Draft / 1 Archived, 148 Phiên chạy TestRun: 142 Completed, 4 Failed sự cố, 2 Cancelled; Pass rate 92.4%, Tỷ lệ duyệt AI 72.0% tương ứng 18/25 kịch bản)**, Biểu đồ kết quả 18 kịch bản trong 1 phiên chuẩn và Biểu đồ xu hướng 10 phiên (Đạt TB 92.4%). Hỗ trợ xem [Dữ liệu] / [Rỗng]. **File 02_TongQuan_dashboard.html xuất mã HTML hoàn chỉnh, không lộ cú pháp template Django ({% extends %}).**", "**Thành viên dự án**\n(**Owner, QA, Dev, Viewer**)"],
        ["**03**", "**Quản lý dự án**", "**projects.html**", "**FR-2.1**, **FR-2.2**\n**FR-2.4**", "Danh sách **4 không gian dự án** hoạt động, phân trang, lọc; Tab Thùng rác lưu trữ 30 ngày (xóa mềm) và xóa vĩnh viễn (xóa cứng). **Chế độ xem Rỗng (03_QuanLyDuAn_projects_Empty.html) làm sạch hoàn toàn dữ liệu, hiển thị placeholder thực sự.**", "**Thành viên dự án**"],
        ["**04**", "**Chi tiết dự án**", "**project_detail.html**", "**FR-2.2**, **FR-2.3**\n**FR-8.3**", "Cấu hình URL mục tiêu, biến thông tin xác thực test **{{username}}** và **{{password}}** mã hóa AES-256, phân quyền **5 vai trò thành viên (Owner, QA Lead, QA Engineer, Developer, Viewer)**.", "**Owner, QA Lead**"],
        ["**05**", "**Quét DOM & Sinh AI**", "**ai_generator.html**", "**FR-4.1**, **FR-4.2**\n**FR-4.3**, **NFR-7**", "Quét cấu trúc DOM trang web mục tiêu (**đúng 30 phần tử tương tác thực tế khớp chỉ tiêu NFR-2**, đã loại bỏ logo tĩnh và thông báo ẩn); tính toán **độ bao phủ tương tác đạt 100% (5/5 phần tử tương tác cốt lõi)**; gọi **Google Gemini 2.5 Flash** sinh TestCase JSON Schema trong **<= 25s (NFR-7 đạt 18.4s)**.", "**QA Lead, QA Engineer**"],
        ["**06**", "**Kiểm duyệt kịch bản AI**", "**ai_review.html**", "**FR-4.4**, **FR-4.5**\n**HITL Standard**", "**Quy trình kiểm định 5 cấp độ (Schema, DOM Grounding, Assertion Coverage, Dry-run, QA Duyệt)**. **Hiển thị đầy đủ 25 thẻ kịch bản (18 Active, 6 Draft, 1 Archived, Tỷ lệ duyệt đạt 72.0%). Đa dạng hóa thông số kiểm định; tích hợp 2 thẻ trượt (Cấp 2 lỗi selector và Cấp 4 FAILED do Dry-run timeout) minh chứng bộ lọc AI; ẩn nút Phê duyệt trên thẻ Active/Archived.** Làm sạch file rỗng 06_KiemDuyet_ai_review_Empty.html.", "**QA Lead (Toàn quyền duyệt)**"],
        ["**07**", "**Danh sách kịch bản**", "**testcases.html**", "**FR-3.1**, **FR-3.2**\n**FR-3.6**", "Quản lý **25 TestCase (18 ACTIVE, 6 DRAFT, 1 ARCHIVED)**. **Gộp luồng TC-001..TC-005 thành 6–8 kịch bản đa bước hoàn chỉnh đúng chuẩn few-shot (navigate -> fill username -> fill password -> click -> assert_url_contains)**. Phân loại theo 4 mức độ nghiêm trọng (Severity: Critical, High, Medium, Low), gắn thẻ chức năng, lọc trạng thái ALL/ACTIVE/DRAFT/ARCHIVED.", "**QA Lead, QA Engineer**"],
        ["**08**", "**Biên tập kịch bản**", "**teststep_designer.html**", "**FR-3.1**, **FR-3.3**\n**FR-3.4**, **FR-3.5**", "Chuỗi TestStep tuần tự với **đúng 8 hành động chuẩn (navigate, click, fill, hover, select_option, press_key, wait_for_selector, scroll)** và **đúng 8 loại assertion chuẩn (assert_visible, assert_not_visible, assert_text_equals, assert_text_contains, assert_url_contains, assert_url_equals, assert_value_equals, assert_element_count)**. Che dấu mật khẩu an toàn qua **biến {{password}}**.", "**QA Lead, QA Engineer**"],
        ["**09**", "**Thực thi thời gian thực**", "**realtime_runner.html**", "**FR-5.1 -> FR-5.7**\n**NFR-3**, **NFR-5**", "Khởi tạo TestRun với **đúng 18 kịch bản ACTIVE trong 1 phiên chạy chuẩn**, điều phối **4 worker Playwright Chromium song song**, Web Polling 1.5s, Timeout 10s/bước (NFR-3), **Hủy phiên chạy (CANCELLED)**. **Cơ chế phòng vệ: Popup chặn thực thi khi dự án có 0 kịch bản ACTIVE.**", "**Thành viên dự án**"],
        ["**10**", "**Lịch sử phiên chạy**", "**history.html**", "**FR-6.1**, **FR-6.3**", "Lịch sử toàn vẹn **148 phiên chạy TestRun (không ghi đè)**; **phân định trạng thái thực tế: 142 phiên COMPLETED (kể cả có test con FAIL), 4 phiên FAILED do lỗi hạ tầng, 2 phiên CANCELLED do người dùng bấm dừng; thẻ 'Phiên sự cố' hiển thị khớp đúng 4 phiên**. Làm sạch file rỗng 10_LichSu_history_Empty.html.", "**Thành viên dự án**"],
        ["**11**", "**Báo cáo chi tiết phiên**", "**reports.html**", "**FR-6.2**, **FR-6.4**\n**FR-6.5**", "Báo cáo trực quan kết quả **18 kịch bản ACTIVE trong 1 phiên chạy chuẩn (Pass Rate 92.4%)**, snapshot dữ liệu từng bước TestStep Log, thời lượng và ảnh chụp màn hình bằng chứng lỗi tự động khi gặp sự cố.", "**Thành viên dự án**"],
        ["**12**", "**Thống kê & Báo cáo**", "**analytics.html**", "**FR-7.2**, **FR-7.3**\n**FR-7.4**", "Phân tích phân bổ trạng thái (**25 TestCases: 18 Active / 6 Draft / 1 Archived trên 4 dự án**), phân bổ theo 4 mức Severity, và biểu đồ đường xu hướng 10 phiên (**Đạt TB 92.4%**). Hỗ trợ [Dữ liệu] / [Rỗng].", "**Thành viên dự án**"],
        ["**13**", "**Quản trị tài khoản**", "**iam.html**", "**FR-1.2**\n**Admin Role**", "Quản trị 5 tài khoản người dùng hệ thống theo **2 vai trò IAM (1 Admin, 4 User)**, kiểm soát trạng thái kích hoạt, hỗ trợ chế độ xem [Dữ liệu] và [Rỗng].", "**Admin**"],
        ["**14**", "**Cài đặt hệ thống**", "**settings.html**", "**FR-8.1**, **FR-8.2**\n**FR-8.3**, **NFR-8**", "Giám sát **6 dịch vụ hạ tầng thời gian thực (Redis Broker 7.2, Celery 4/4 Workers, Playwright Engine, Gemini 2.5 Flash API, MariaDB CSDL, SSRF Guard)**. **SSRF Whitelist chỉ khai báo hostname nội bộ cần thiết (web-demo-app.internal, localhost, 127.0.0.1); các trang công khai (SauceDemo, DemoQA) chạy trong isolated browser context nên được loại khỏi SSRF Whitelist kèm giải thích an toàn mạng.**", "**Admin**"],
        ["**15**", "**Quản trị hệ thống**", "**super_admin.html**", "**FR-1.2**, **FR-8.1**\n**FR-8.2**", "Bảng điều khiển Super Admin quản lý **4 không gian dự án toàn hệ thống**, giám sát tài nguyên hạ tầng CPU/RAM/Celery, hỗ trợ chuyển đổi linh hoạt chế độ xem [Dữ liệu] và [Rỗng].", "**Admin**"],
        ["**16**", "**Khung giao diện chung**", "**base.html**", "**FR-1.1**, **FR-2.2**", "Thanh Sidebar điều hướng, Header toàn cục với bộ chọn dự án nhanh, chỉ báo môi trường kiểm thử và modal tạo dự án mới chuẩn hóa (**đã loại bỏ Firefox/WebKit, Viewport mobile, Timeout 30s ngoài SRS**).", "**Tất cả người dùng**"]
    ]
    create_styled_table(doc, tm_headers, tm_data, [Inches(0.45), Inches(1.35), Inches(1.05), Inches(1.05), Inches(2.2), Inches(0.9)])

    p_screens = doc.add_paragraph()
    p_screens.add_run("• Đồng bộ hóa 25 ảnh chụp màn hình PNG: Chụp lại toàn bộ 25 ảnh giao diện từ bộ file HTML đã chuẩn hóa, đồng bộ 100% dữ liệu thống kê, tên dự án và tỷ lệ kiểm duyệt giữa phiên bản ảnh tĩnh và giao diện web.\n").bold = True
    p_screens.add_run("• Làm sạch giao diện rỗng (_Empty): Toàn bộ 6 cặp màn hình rỗng (03, 06, 10, 12, 13, 15) và màn 02_Empty được cấu hình hiển thị trạng thái rỗng thực tế (bộ đếm = 0, ẩn thẻ dữ liệu, hiển thị placeholder hướng dẫn người dùng).\n").bold = True
    p_screens.add_run("• Chuẩn hóa tên tệp và biến nhập liệu: Đổi tên file giao diện di động thành 17_DanhSach_KiemThu_Mobile.html (dấu gạch dưới, không khoảng trắng); chuẩn hóa các ô nhập liệu kịch bản bằng biến chuẩn {{username}}, {{password}}.\n").bold = True

    # Section 8: Công nghệ & Ngôn ngữ
    doc.add_heading("8. Công nghệ & Ngôn ngữ Lựa chọn (Tech Stack Rationale)", level=1)
    tech_headers = ["Thành phần kiến trúc", "Công nghệ lựa chọn", "Lý do học thuật & Điểm mạnh đồ án"]
    tech_data = [
        ["Ngôn ngữ cốt lõi", "Python 3.12", "Ngôn ngữ hàng đầu thế giới về Tự động hóa (Automation) và Trí tuệ Nhân tạo (AI), hệ sinh thái thư viện phong phú."],
        ["Web Framework", "Django 5.1", "Kiến trúc hoàn chỉnh (Batteries-Included), tích hợp sẵn ORM mạnh mẽ, trang quản trị Admin, bảo mật CSRF/XSS chuẩn mực."],
        ["Message Broker & Task Queue", "Redis 7.x + Celery 5.4", "Tiêu chuẩn công nghiệp hàng đầu cho hệ thống xử lý bất đồng bộ trong Python; tách biệt hoàn toàn tải trình duyệt khỏi máy chủ web."],
        ["Tự động hóa trình duyệt", "Playwright for Python 1.48", "Thư viện Automation hiện đại của Microsoft; hỗ trợ chạy đa trình duyệt không đầu (Headless Chromium), cô lập Browser Context, ổn định hơn Selenium."],
        ["Trí tuệ Nhân tạo (AI)", "Google Gemini 2.5 Flash", "Mô hình ngôn ngữ lớn hiện hành tốc độ cao của Google, cửa sổ ngữ cảnh lớn (1M tokens), khả năng hiểu cấu trúc HTML/DOM vượt trội, xuất JSON Schema chuẩn, gói Free Tier tối ưu cho nghiên cứu và thực nghiệm."],
        ["Cơ sở dữ liệu", "MySQL 8.0 RDBMS", "Hệ quản trị CSDL quan hệ chuẩn công nghiệp, bảo đảm tính toàn vẹn khóa ngoại (ACID), tương thích mượt mà qua Django ORM."],
        ["Giao diện người dùng", "Django Templates + Tailwind CSS", "Render nhanh chóng phía máy chủ, thiết kế Dark Glassmorphism sang trọng, không phụ thuộc build tool Node.js phức tạp."],
        ["Trực quan hóa dữ liệu", "Chart.js", "Vẽ biểu đồ tương tác mượt mà, hiển thị KPI Pass/Fail, phân bổ Severity và xu hướng chất lượng kiểm thử."]
    ]
    create_styled_table(doc, tech_headers, tech_data, [Inches(1.8), Inches(1.8), Inches(3.6)])

    # Section 9: Bảo mật và Độ tin cậy
    doc.add_heading("9. Thiết kế Bảo mật, Phòng chống SSRF & Quản lý Tài khoản Test", level=1)
    p = doc.add_paragraph()
    p.add_run("1. Cơ chế phòng chống SSRF (Server-Side Request Forgery) & Danh sách cho phép (Whitelist): ").bold = True
    p.add_run("Khi người dùng nhập URL mục tiêu, hệ thống thực hiện phân giải DNS trước khi cấp phát Playwright. Mọi địa chỉ thuộc dải loopback (127.0.0.1, ::1), dải private subnet theo RFC 1918 (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16), dải link-local (169.254.0.0/16) và metadata IP (AWS/GCP: 169.254.169.254) đều bị chặn. ")
    p.add_run("Để hỗ trợ Web Demo nội bộ deploy cùng máy chủ/mạng Docker: ").bold = True
    p.add_run("Hệ thống tích hợp SSRF Whitelist do Quản trị viên (Admin) cấu hình trong settings.py / biến môi trường, chỉ mở đúng hostname/port của Web Demo nội bộ (như web-demo-app.internal, localhost, 127.0.0.1). Đồng thời, hệ thống kích hoạt hook kiểm tra an toàn sau mỗi chuyển hướng (Redirect Validation), lập tức ngắt kết nối nếu phát hiện redirect về địa chỉ IP nội bộ ngoài danh sách. ")
    p.add_run("Luận cứ an toàn mạng: Các website công khai (như SauceDemo, The Internet Herokuapp, DemoQA) được Playwright khởi chạy trong isolated browser context độc lập của Worker kết nối ra internet bên ngoài, hoàn toàn không truy cập tài nguyên mạng nội bộ server; do đó không cần và không được đưa vào SSRF Whitelist nhằm tuân thủ nghiêm ngặt nguyên tắc Least Privilege.\n").bold = True
    p.add_run("2. Cơ chế kiểm soát Schema JSON & Tự phục hồi (Self-healing Retry): ").bold = True
    p.add_run("Dữ liệu phản hồi từ Gemini API được phân tích cú pháp theo JSON Schema thông qua Pydantic. Nếu phát hiện thiếu trường hoặc sai định dạng, hệ thống tự động gửi yêu cầu Retry tối đa 2 lần kèm thông báo lỗi chi tiết để Gemini tự sửa lỗi, giảm thiểu tỷ lệ thất bại của job.\n")
    p.add_run("3. Quản lý tài khoản kiểm thử bảo mật (Test Credentials Management): ").bold = True
    p.add_run("Thông tin tài khoản test cho web demo nội bộ được lưu trữ an toàn trong trường test_credentials của bảng Project, được mã hóa đối xứng AES-256; trong prompt AI chỉ sử dụng biến giữ chỗ {{username}}, {{password}}; Worker Playwright giải mã và thay thế giá trị thật trong runtime, tuyệt đối không gửi mật khẩu lên Gemini hay in ra log hệ thống.\n")
    p.add_run("4. Cơ chế cô lập phiên trình duyệt (Browser Context Isolation): ").bold = True
    p.add_run("Mỗi phiên TestRun được khởi tạo trong một BrowserContext riêng biệt của Playwright với cookie, cache và storage độc lập, tự động đóng và giải phóng bộ nhớ khi hoàn tất.\n")
    p.add_run("5. Kiểm soát lỗi và Chụp ảnh bằng chứng: ").bold = True
    p.add_run("Áp dụng timeout 10 giây cho từng thao tác phần tử. Khi phát hiện lỗi hoặc không thỏa mãn assertion, Playwright tự động chụp ảnh màn hình lưu vào media/screenshots phục vụ kỹ sư QA và Developer chẩn đoán lỗi.\n")
    p.add_run("6. Tính toán Token & Quota (Google AI Studio Free Tier): ").bold = True
    p.add_run("Để chứng minh tính khả thi kinh tế và kỹ thuật, hệ thống hạch toán chi tiết lượng token tiêu thụ trên mô hình ")
    p.add_run("Gemini 2.5 Flash (chuẩn hóa thay thế hoàn toàn Gemini 1.5 Flash đã ngừng cung cấp):\n").bold = True
    p.add_run("• ")
    p.add_run("Ước tính đầu vào (Input Tokens): Prompt chuẩn hóa + 30 phần tử tương tác DOM rút gọn tiêu thụ khoảng 1.300 – 1.500 tokens input/request.\n").bold = True
    p.add_run("• ")
    p.add_run("Ước tính đầu ra (Output Tokens): Mảng JSON test cases đa bước tuân thủ schema tiêu thụ khoảng 800 – 1.200 tokens output/request.\n").bold = True
    p.add_run("• ")
    p.add_run("Tổng token tiêu thụ: Khoảng 2.100 – 2.700 tokens/request. Với tổng quy mô thực nghiệm chuẩn hóa 30 phiên sinh đo lường độc lập (3 website × 10 lần đo = 30 phiên), tổng lượng token tiêu thụ chỉ dao động khoảng 63.000 – 81.000 tokens (kể cả mở rộng đến 120 phiên cũng chỉ tiêu thụ ~270.000 tokens).\n").bold = True
    p.add_run("• ")
    p.add_run("Đánh giá Quota & Giới hạn Free Tier: Gói miễn phí của Google AI Studio áp dụng giới hạn 15 RPM (Requests Per Minute) và 1.500 RPD (Requests Per Day). Với kế hoạch đo khoảng 30–120 phiên, hệ thống chỉ cần đặt độ trễ (delay) từ 4–5 giây giữa các request là hoàn toàn không bao giờ vượt quá giới hạn RPM hoặc RPD. Hệ thống vận hành ổn định 100% trong hạn mức miễn phí mà không phát sinh chi phí.").bold = True

    # Section 10: Kế hoạch kiểm thử, Quy mô Demo & Triển khai
    doc.add_heading("10. Kế hoạch Kiểm thử Hệ thống, Quy mô Demo & Triển khai Hạ tầng", level=1)
    p = doc.add_paragraph()
    p.add_run("10.1. Kế hoạch tự kiểm thử hệ thống (System Self-Testing): ").bold = True
    p.add_run("\nHệ thống NexusAI được thiết kế bộ Unit Test và Integration Test nội bộ bao quát các thành phần cốt lõi:\n")
    p.add_run("• Test Validator Schema: Xác thực khả năng từ chối JSON sai cấu trúc của Pydantic và cơ chế tự động Retry 2 lần.\n")
    p.add_run("• Test SSRF Filter & Whitelist: Xác thực việc chặn các dải IP nội bộ, chặn redirect độc hại, và kiểm tra mở đúng hostname cho Web demo nội bộ.\n")
    p.add_run("• Test Execution Engine: Xác thực 8 loại assertion trên trang HTML kiểm thử giả lập.\n")
    p.add_run("• Test Celery Queue: Xác thực vòng đời đẩy/nhận job qua Redis Message Broker và khả năng xếp hàng an toàn khi có nhiều phiên chạy đồng thời.")

    p_vol = doc.add_paragraph()
    p_vol.add_run("10.2. Quy mô dữ liệu thử nghiệm phục vụ bảo vệ đồ án (Test Data Volume): ").bold = True
    p_vol.add_run("\nĐể đảm bảo tính thuyết phục và kiểm thử đầy đủ các tính năng trong buổi bảo vệ trước Hội đồng, hệ thống thiết lập bộ dữ liệu thử nghiệm mẫu:\n")
    p_vol.add_run("• Số lượng tài khoản người dùng: 5 – 10 người dùng thuộc các vai trò khác nhau (Admin, Project Owner, QA Lead, QA Engineer, Developer, Viewer).\n")
    p_vol.add_run("• Số lượng dự án kiểm thử: 3 – 5 dự án (bao gồm Web Demo nội bộ, SauceDemo, The Internet Herokuapp, DemoQA).\n")
    p_vol.add_run("• Số lượng kịch bản kiểm thử: 50 – 100 kịch bản TestCase đa bước (bao gồm kịch bản tích cực, tiêu cực và kiểm tra biên).\n")
    p_vol.add_run("• Số lượng phiên chạy thực thi: 20 – 30 phiên TestRun độc lập để minh chứng cho các biểu đồ xu hướng chất lượng trên Dashboard.")

    p_dk = doc.add_paragraph()
    p_dk.add_run("10.3. Phương án đóng gói và Triển khai hạ tầng (Dockerized Architecture): ").bold = True
    p_dk.add_run("\nToàn bộ hệ thống được đóng gói thành cụm 4 Docker Containers qua docker-compose.yml:\n")
    p_dk.add_run("1. Web Server (Django 5.1 + Gunicorn, Port 8000)\n")
    p_dk.add_run("2. Celery Worker (Playwright Chromium Execution Engine)\n")
    p_dk.add_run("3. Redis Message Broker (Port 6379)\n")
    p_dk.add_run("4. MySQL 8.0 Database (Port 3306)\n")
    p_dk.add_run("Lưu ý triển khai máy chủ: ").bold = True
    p_dk.add_run("Trong Dockerfile của Celery Worker, bắt buộc chạy lệnh: ")
    p_dk.add_run("playwright install --with-deps chromium").bold = True
    p_dk.add_run(" để cài đặt đầy đủ các thư viện hệ thống cần thiết (libX11, libnss, libgbm) cho nhân Chromium.\n")
    p_dk.add_run("Hạ tầng vận hành & An toàn dữ liệu: ").bold = True
    p_dk.add_run("Hệ thống triển khai trên máy chủ Linux Ubuntu 22.04 LTS (4 vCPU, 8GB RAM, 50GB SSD). Khóa AES-256 bảo vệ test_credentials được lưu trong biến môi trường .env. Cơ sở dữ liệu MySQL được sao lưu tự động (mysqldump cron) lúc 02:00 sáng hàng ngày. Tệp ảnh chụp lỗi (Failure Screenshots) cũ quá 60 ngày được cron job quét và dọn dẹp định kỳ để tránh đầy ổ cứng.")

    # Section 11: Kết luận
    doc.add_heading("11. Kết luận", level=1)
    p = doc.add_paragraph()
    p.add_run("Tài liệu HLD phiên bản 2.1 đã hoàn thiện toàn diện thiết kế kiến trúc kỹ thuật của hệ thống NexusAI theo các góp ý của Giảng viên hướng dẫn trong đợt đánh giá Lần 2:\n")
    p.add_run("• Sửa đúng tên đề tài đăng ký chính thức trên trang bìa; thêm mục lục tự động cho tài liệu.\n")
    p.add_run("• Rà soát và loại bỏ các từ ngữ tuyệt đối, sửa câu từ do AI viết (xóa chữ 'Express' tại mục 4.1).\n")
    p.add_run("• Cập nhật Sơ đồ Kiến trúc phân tầng (Hình 1): Tách khối External Services (Gemini API & Target Website) và bổ sung mũi tên Worker đọc TestCase từ CSDL.\n")
    p.add_run("• ")
    p.add_run("Cập nhật Sơ đồ Thực thể Quan hệ (Hình 3 - ERD): Bổ sung 3 liên kết bắt buộc: Project (1-N) AIGenerationJob, User (1-N) TestRun, và User (1-N) AIEvaluationLog; chuẩn hóa các trường generation_job_id, trace_path, dry_run_status, scanned_elements_json, trạng thái PENDING -> CRAWLING -> GENERATING -> COMPLETED -> FAILED, thống nhất bộ đếm generated_count, approved_count, rejected_count, và lưu vết từ chối bằng ARCHIVED.\n").bold = True
    p.add_run("• ")
    p.add_run("Cập nhật Khung đánh giá AI (Hình 2): Sửa Few-shot Bước 4 (thay wait_for_selector bằng assert_text_contains 'Products'), quy định ngữ cảnh trang sau kiểm tra bằng text/URL; thống nhất quy mô thực nghiệm 3 website × 10 lần đo = 30 phiên sinh; định nghĩa lại Chỉ số 3 đo lường tỷ lệ kịch bản cú pháp hợp lệ và chạy thành công bước đầu (không dùng test viết tay làm ground-truth; test viết tay chỉ dùng cho Chỉ số 6).\n").bold = True
    p.add_run("• ")
    p.add_run("Cập nhật cấu hình Gemini 2.5 Flash: Loại bỏ hoàn toàn Gemini 1.5 Flash đã ngừng cung cấp; ước tính 2.100–2.700 tokens/request; kiểm soát quota 15 RPM, 1.500 RPD với cơ chế delay 4–5 giây giữa các request.\n").bold = True
    p.add_run("• Bổ sung SSRF Whitelist cho Web demo nội bộ và kiểm tra redirect an toàn; bảo mật mật khẩu trong prompt bằng placeholder {{username}}, {{password}}.\n")
    p.add_run("• Bổ sung đầy đủ các API Endpoint còn thiếu và quy mô dữ liệu thử nghiệm phục vụ bảo vệ.\n")
    p.add_run("• ")
    p.add_run("Đồng bộ hóa 148 phiên chạy TestRun: Phân bổ trạng thái thực tế 142 phiên COMPLETED, 4 phiên FAILED do sự cố hạ tầng, 2 phiên CANCELLED do người dùng dừng; thẻ 'Phiên sự cố' và bảng phiên gần nhất hiển thị khớp chính xác 4 phiên FAILED.\n").bold = True
    p.add_run("• ")
    p.add_run("Làm sạch triệt để 6 cặp màn hình rỗng (03, 06, 10, 12, 13, 15) và màn 02_Empty: hiển thị giao diện rỗng thực tế với placeholder và bộ đếm 0 dữ liệu; xuất mã HTML hoàn chỉnh cho 02_TongQuan_dashboard.html (không để lộ cú pháp Django); đổi tên file di động chuẩn 17_DanhSach_KiemThu_Mobile.html.\n").bold = True
    p.add_run("• ")
    p.add_run("Khớp số liệu kiểm duyệt và lọc chất lượng AI: 25 kịch bản (18 Active, 6 Draft, 1 Archived, tỷ lệ duyệt đạt chính xác 72.0%); thiết kế 2 thẻ trượt (Cấp 2 lỗi selector và Cấp 4 Dry-run timeout); ẩn nút Phê duyệt trên thẻ Active/Archived.\n").bold = True
    p.add_run("• ")
    p.add_run("Chuẩn hóa kịch bản mẫu TC-001..TC-005 thành luồng E2E đa bước hoàn chỉnh đúng chuẩn few-shot; giới hạn 30 phần tử tương tác thực tế khi quét DOM (NFR-2); SSRF Whitelist chỉ khai báo hostname nội bộ cần thiết; đồng bộ hóa 25 ảnh chụp màn hình PNG từ bộ file HTML chuẩn hóa.").bold = True

    # Lưu file tài liệu HLD: B1_v3_HLD_NexusAI.docx
    target_path = 'd:/ĐATN/NexusAI/docs/B1_v3_HLD_NexusAI.docx'
    try:
        doc.save(target_path)
        print(f"Successfully built and saved to {target_path}!")
    except PermissionError:
        alt_path = target_path.replace('.docx', '_Updated.docx')
        doc.save(alt_path)
        print(f"Note: {target_path} is opened in Word. Saved to {alt_path} successfully!")

if __name__ == '__main__':
    build_hld_document()
