import os
import json
import re
import time
from playwright.sync_api import sync_playwright
import google.generativeai as genai
from django.conf import settings

import socket
import ipaddress
from urllib.parse import urlparse

def validate_url_security(url, allowed_whitelist=None):
    """
    Kiểm tra an toàn phòng chống tấn công SSRF:
    1. Phân giải DNS và chặn dải IP loopback, private subnet (RFC 1918), link-local và cloud metadata.
    2. Cho phép các hostname/domain nội bộ nằm trong SSRF_WHITELIST_HOSTS (web demo nội bộ).
    """
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        raise ValueError("Chỉ hỗ trợ giao thức HTTP hoặc HTTPS.")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Địa chỉ URL không hợp lệ.")

    # Kiểm tra Whitelist cấu hình trong settings.py / .env (Không bao gồm localhost/127.0.0.1)
    whitelist = allowed_whitelist or getattr(settings, 'SSRF_ALLOWED_HOSTS', None) or getattr(settings, 'SSRF_WHITELIST_HOSTS', ['saucedemo.com', 'demo-web'])
    if hostname in whitelist:
        return True

    try:
        ip_str = socket.gethostbyname(hostname)
        ip = ipaddress.ip_address(ip_str)
        if ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_reserved or ip_str == '169.254.169.254':
            raise ValueError(f"Cảnh báo bảo mật: Địa chỉ IP {ip_str} thuộc mạng nội bộ hoặc metadata, bị chặn bởi bộ lọc SSRF.")
    except socket.gaierror:
        raise ValueError(f"Không thể phân giải tên miền: {hostname}")

    return True


def scrape_and_analyze(url):
    """
    1. Kiểm tra SSRF an toàn
    2. Dùng Playwright mở URL và cào các phần tử tương tác (button, input, a, form...)
    3. Gửi DOM tóm tắt sang Google Gemini 2.5 Flash AI để tự động sinh kịch bản Test Cases
    """
    # 1. Kiểm tra an toàn URL
    validate_url_security(url)

    extracted_elements = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()
        
        # Bắt hook kiểm tra chuyển hướng an toàn (Redirect Validation)
        def on_response(response):
            if response.status in (301, 302, 307, 308):
                location = response.headers.get('location')
                if location:
                    validate_url_security(location)
        page.on("response", on_response)

        try:
            page.goto(url, timeout=30000, wait_until='domcontentloaded')
            page.wait_for_timeout(2000)
            
            # Trích xuất các element tương tác (tối đa 25-30 elements)
            elements = page.query_selector_all('button, input, a, select, textarea, [role="button"]')
            for el in elements[:30]:
                try:
                    tag_name = el.evaluate('el => el.tagName.toLowerCase()')
                    text = el.inner_text().strip() if tag_name != 'input' else ''
                    el_type = el.get_attribute('type') or ''
                    el_id = el.get_attribute('id') or ''
                    el_placeholder = el.get_attribute('placeholder') or ''
                    el_name = el.get_attribute('name') or ''
                    el_testid = el.get_attribute('data-testid') or el.get_attribute('data-cy') or ''
                    
                    # Xác định selector tối ưu theo thứ tự ưu tiên chuẩn hóa
                    selector = ''
                    if el_testid:
                        selector = f"[data-testid='{el_testid}']"
                    elif el_id:
                        selector = f"#{el_id}"
                    elif el_name:
                        selector = f"{tag_name}[name='{el_name}']"
                    elif el_placeholder:
                        selector = f"{tag_name}[placeholder='{el_placeholder}']"
                    elif text:
                        selector = f"{tag_name}:has-text('{text[:20]}')"
                    else:
                        selector = tag_name
                        
                    extracted_elements.append({
                        'tag': tag_name,
                        'type': el_type,
                        'text': text[:40],
                        'placeholder': el_placeholder,
                        'selector': selector
                    })
                except Exception:
                    continue
        finally:
            browser.close()

    # Phân tích bằng Google Gemini 2.5 Flash AI (chuẩn hóa thay thế hoàn toàn Gemini 1.5 Flash đã ngừng cung cấp)
    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    if not api_key:
        raise ValueError("Chưa cấu hình GEMINI_API_KEY trong file .env hoặc settings")
        
    genai.configure(api_key=api_key)
    
    prompt = f"""
Bạn là Chuyên gia QA Automation. Hãy phân tích danh sách các phần tử HTML sau từ website: {url}
Các phần tử (tối đa 30 phần tử tương tác đã cào từ DOM ban đầu):
{json.dumps(extracted_elements, ensure_ascii=False, indent=2)}

Nhiệm vụ: Tạo ra danh sách các test case thực tế (Click button, Nhập input, Kiểm tra form) theo định dạng JSON array chuẩn:
[
  {{
    "name": "Tên kịch bản test ngắn gọn tiếng Việt",
    "selector": "CSS selector từ danh sách",
    "action": "click" hoặc "fill" hoặc "navigate",
    "value": "giá trị nếu action là fill (dùng {{{{username}}}} hoặc {{{{password}}}} nếu là tài khoản/mật khẩu), còn click thì để rỗng",
    "expected": "Kết quả kỳ vọng",
    "severity": "CRITICAL" hoặc "HIGH" hoặc "MEDIUM" hoặc "LOW"
  }}
]
Quy tắc bảo mật: Tuyệt đối không sinh mật khẩu thật; chỉ dùng biến giữ chỗ {{{{username}}}} và {{{{password}}}}.
Quy tắc Level 2 (DOM Grounding) & Ngữ cảnh trang sau:
- Mọi selector ở trang đầu bắt buộc phải nằm trong danh sách phần tử DOM đã cào.
- Các bước đứng sau hành động navigate sang URL mới hoặc click form submit được xem là bối cảnh trang mới, không bắt buộc dò DOM tĩnh mà kiểm tra bằng text/URL (ví dụ: assert_text_contains 'Products', assert_url_contains).
Chỉ trả về DUY NHẤT mã JSON array, không kèm bất kỳ giải thích nào khác.
"""
    # Model chuẩn hóa: Gemini 2.5 Flash (loại bỏ hoàn toàn Gemini 1.5 Flash)
    model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
    model = genai.GenerativeModel(model_name)
    
    # Cơ chế thử lại Retry tối đa 2 lần nếu phản hồi sai JSON (tuân thủ delay 4-5s để không vượt Quota 15 RPM)
    last_error = None
    for attempt in range(2):
        try:
            if attempt > 0:
                time.sleep(4.5)  # Delay an toàn 4.5s tránh vượt giới hạn 15 RPM của Gemini Free Tier
            response = model.generate_content(prompt)
            raw_text = response.text
            match = re.search(r'\[.*\]', raw_text, re.DOTALL)
            if match:
                test_cases_json = json.loads(match.group(0))
                return test_cases_json, extracted_elements
        except Exception as ex:
            last_error = ex
            time.sleep(1)

    raise ValueError(f"AI không trả về định dạng JSON hợp lệ sau 2 lần thử: {last_error}")


def execute_test_cases(url, test_cases):
    """
    Thực thi danh sách test case trên trang bằng Playwright Python
    """
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        try:
            page.goto(url, timeout=30000, wait_until='domcontentloaded')
            page.wait_for_timeout(1000)
            
            for tc in test_cases:
                start_time = time.time()
                selector = tc.get('selector', '')
                action = tc.get('action', 'click')
                val = tc.get('value', '')
                
                try:
                    page.wait_for_selector(selector, timeout=5000)
                    if action == 'fill':
                        page.fill(selector, str(val))
                    elif action == 'click':
                        page.click(selector)
                    
                    page.wait_for_timeout(500)
                    duration = round(time.time() - start_time, 2)
                    results.append({
                        **tc,
                        'status': 'PASSED',
                        'duration': duration,
                        'error': None
                    })
                except Exception as ex:
                    duration = round(time.time() - start_time, 2)
                    results.append({
                        **tc,
                        'status': 'FAILED',
                        'duration': duration,
                        'error': str(ex)[:150]
                    })
        finally:
            browser.close()
            
    return results
