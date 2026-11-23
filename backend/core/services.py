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
Bạn là Chuyên gia QA Automation cấp cao. Hãy phân tích danh sách các phần tử HTML sau được cào từ website: {url}
Các phần tử tương tác (tối đa 30 phần tử đã cào từ DOM):
{json.dumps(extracted_elements, ensure_ascii=False, indent=2)}

Nhiệm vụ: Tự động sinh ra khoảng 6 đến 8 kịch bản kiểm thử E2E đa bước hoàn chỉnh, có ý nghĩa nghiệp vụ trọn gói theo cấu trúc JSON array chuẩn:
[
  {{
    "name": "Tên kịch bản E2E bằng tiếng Việt (Ví dụ: Đăng nhập thành công với tài khoản tiêu chuẩn)",
    "description": "Mô tả chi tiết luồng nghiệp vụ E2E từ đầu đến cuối",
    "severity": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
    "priority": "P1" | "P2" | "P3",
    "steps": [
      {{
        "step_order": 1,
        "action_type": "navigate" | "fill" | "click" | "hover" | "select_option" | "press_key" | "wait_for_selector" | "scroll",
        "target_selector": "CSS selector từ danh sách hoặc URL đích",
        "input_value": "giá trị nếu action là fill (dùng {{{{username}}}} hoặc {{{{password}}}} cho tài khoản test), còn lại để chuỗi rỗng \"\"",
        "assertion_type": "assert_url_equals" | "assert_url_contains" | "assert_text_equals" | "assert_text_contains" | "assert_value_equals" | "assert_visible" | "assert_not_visible" | "assert_element_count" | "",
        "expected_value": "giá trị kỳ vọng kiểm tra (URL, text hoặc chuỗi mong muốn)",
        "expected_error_message": "thông điệp lỗi nếu kiểm tra thất bại",
        "description": "mô tả ngắn cho bước này"
      }}
    ]
  }}
]

QUY TẮC BẮT BUỘC (TUÂN THỦ THEO YÊU CẦU CỦA HỘI ĐỒNG ĐỒ ÁN):
1. KHÔNG XÉ VỤN LUỒNG: Tuyệt đối KHÔNG tách luồng đăng nhập thành 4 kịch bản cụt (nhập username, nhập password, click nút, kiểm tra URL). Phải gộp lại thành một luồng đăng nhập E2E độc lập 4 bước chuẩn few-shot:
   Bước 1: navigate -> {url} (assert_url_equals)
   Bước 2: fill -> selector ô username với {{{{username}}}}
   Bước 3: fill -> selector ô password với {{{{password}}}}
   Bước 4: click -> selector nút login (assert_url_contains: /inventory.html hoặc trang đích)
2. TIỀN ĐỀ ĐĂNG NHẬP: Các kịch bản kiểm thử tính năng sau khi đăng nhập (ví dụ: thêm sản phẩm vào giỏ hàng, xem giỏ hàng, checkout thanh toán, xóa sản phẩm) BẮT BUỘC phải có chuỗi bước đăng nhập hoàn chỉnh ở đầu luồng (bước 1 đến 4). Khi Playwright chạy trên phiên trình duyệt mới sạch (clean browser session) sẽ không bị lỗi do thiếu session/cookie.
3. BẢO MẬT: Tuyệt đối không sinh mật khẩu thật; chỉ dùng biến giữ chỗ {{{{username}}}} và {{{{password}}}}.
4. SELECTOR ƯU TIÊN: data-testid > id > name > class/css. Các selector bước đầu tiên bắt buộc phải nằm trong danh sách phần tử DOM đã cào.
5. SỐ LƯỢNG KỊCH BẢN: Tập trung sinh 6 đến 8 luồng nghiệp vụ E2E thực tế có giá trị nhất (Đăng nhập thành công, Đăng nhập thiếu pass, Đăng nhập tài khoản khóa, Thêm hàng vào giỏ, Checkout đặt hàng, Checkout thiếu zipcode, Xóa hàng khỏi giỏ, Bộ đếm giỏ hàng).

Chỉ trả về DUY NHẤT chuỗi JSON array hợp lệ, không bọc trong backticks markdown, không kèm lời giải thích nào khác.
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


def execute_test_cases(url, test_cases, credentials=None):
    """
    Thực thi danh sách test case trên trang bằng Playwright Python:
    - Hỗ trợ cả kịch bản đa bước (multi-step E2E flow với danh sách 'steps') và kịch bản đơn bước tương thích ngược.
    - Tự động nạp tài khoản kiểm thử cho biến giữ chỗ {{username}} và {{password}}.
    - Đầy đủ 8 hành động chuẩn (navigate, fill, click, hover, select_option, press_key, wait_for_selector, scroll).
    - Đầy đủ 8 loại assertion chuẩn theo FR-3.4.
    """
    results = []
    creds = credentials or {'username': 'standard_user', 'password': 'secret_sauce'}
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        for tc in test_cases:
            tc_id = tc.get('id')
            tc_name = tc.get('name', 'Kịch bản kiểm thử')
            steps = tc.get('steps', [])
            start_time = time.time()
            
            # Mỗi kịch bản E2E được thực thi trong một Browser Context sạch độc lập (Clean Session)
            context = browser.new_context(viewport={'width': 1280, 'height': 800})
            page = context.new_page()
            
            tc_status = 'PASSED'
            error_message = None
            step_logs = []
            
            try:
                if steps:
                    # THỰC THI CHUỖI ĐA BƯỚC (MULTI-STEP E2E)
                    for step in steps:
                        s_order = step.get('step_order', 1)
                        action = step.get('action_type', 'click')
                        target = step.get('target_selector', '') or ''
                        val = step.get('input_value', '') or ''
                        assertion = step.get('assertion_type', '') or ''
                        expected = step.get('expected_value', '') or ''
                        step_desc = step.get('description', '') or action
                        
                        # Thay thế biến giữ chỗ tài khoản test
                        if '{{username}}' in str(val):
                            val = str(val).replace('{{username}}', creds.get('username', 'standard_user'))
                        if '{{password}}' in str(val):
                            val = str(val).replace('{{password}}', creds.get('password', 'secret_sauce'))
                        
                        s_start = time.time()
                        
                        # 1. Thực thi Hành Động (Action)
                        if action == 'navigate':
                            dest_url = target if target.startswith('http') else url
                            page.goto(dest_url, timeout=15000, wait_until='domcontentloaded')
                        elif action == 'fill':
                            page.wait_for_selector(target, timeout=8000)
                            page.fill(target, str(val))
                        elif action == 'click':
                            page.wait_for_selector(target, timeout=8000)
                            page.click(target)
                        elif action == 'hover':
                            page.wait_for_selector(target, timeout=8000)
                            page.hover(target)
                        elif action == 'select_option':
                            page.wait_for_selector(target, timeout=8000)
                            page.select_option(target, str(val))
                        elif action == 'press_key':
                            page.keyboard.press(str(val) or 'Enter')
                        elif action == 'wait_for_selector':
                            page.wait_for_selector(target, timeout=10000)
                        elif action == 'scroll':
                            page.evaluate("window.scrollBy(0, 400)")
                        
                        page.wait_for_timeout(250)
                        
                        # 2. Kiểm Tra Điều Kiện Assertion (nếu có)
                        if assertion:
                            if assertion == 'assert_url_equals':
                                if page.url != expected and not page.url.endswith(expected):
                                    raise AssertionError(f"URL không khớp tuyệt đối: kỳ vọng '{expected}', thực tế '{page.url}'")
                            elif assertion == 'assert_url_contains':
                                if expected not in page.url:
                                    raise AssertionError(f"URL không chứa chuỗi '{expected}': thực tế '{page.url}'")
                            elif assertion == 'assert_text_equals':
                                page.wait_for_selector(target, timeout=5000)
                                actual_txt = page.inner_text(target).strip()
                                if actual_txt != expected.strip():
                                    raise AssertionError(f"Văn bản phần tử không khớp: kỳ vọng '{expected}', thực tế '{actual_txt}'")
                            elif assertion == 'assert_text_contains':
                                actual_txt = page.inner_text(target).strip() if target else page.content()
                                if expected.strip() not in actual_txt:
                                    raise AssertionError(f"Không tìm thấy đoạn text '{expected}' trong phần tử {target}")
                            elif assertion == 'assert_value_equals':
                                page.wait_for_selector(target, timeout=5000)
                                actual_val = page.input_value(target)
                                if actual_val != expected:
                                    raise AssertionError(f"Giá trị ô nhập không khớp: kỳ vọng '{expected}', thực tế '{actual_val}'")
                            elif assertion in ('assert_visible', 'assert_element_visible'):
                                if not page.is_visible(target):
                                    raise AssertionError(f"Phần tử {target} không hiển thị trên giao diện")
                            elif assertion == 'assert_not_visible':
                                if page.is_visible(target):
                                    raise AssertionError(f"Phần tử {target} vẫn còn hiển thị (kỳ vọng ẩn)")
                            elif assertion == 'assert_element_count':
                                count = len(page.query_selector_all(target))
                                if str(count) != str(expected):
                                    raise AssertionError(f"Số lượng phần tử không khớp: kỳ vọng {expected}, thực tế {count}")
                        
                        s_dur = round(time.time() - s_start, 2)
                        step_logs.append({
                            'step_order': s_order,
                            'action': action,
                            'target': target,
                            'status': 'PASSED',
                            'duration': s_dur,
                            'description': step_desc
                        })
                else:
                    # THỰC THI ĐƠN BƯỚC TƯƠNG THÍCH NGƯỢC (LEGACY SINGLE-STEP)
                    page.goto(url, timeout=20000, wait_until='domcontentloaded')
                    selector = tc.get('selector', 'body')
                    action = tc.get('action', 'click')
                    val = tc.get('value', '')
                    if '{{username}}' in str(val):
                        val = str(val).replace('{{username}}', creds.get('username', 'standard_user'))
                    if '{{password}}' in str(val):
                        val = str(val).replace('{{password}}', creds.get('password', 'secret_sauce'))
                        
                    if selector and selector != 'body':
                        page.wait_for_selector(selector, timeout=8000)
                    if action == 'fill':
                        page.fill(selector, str(val))
                    elif action == 'click':
                        page.click(selector)
            except Exception as ex:
                tc_status = 'FAILED'
                error_message = str(ex)[:200]
            finally:
                context.close()
                
            duration = round(time.time() - start_time, 2)
            results.append({
                'id': tc_id,
                'name': tc_name,
                'status': tc_status,
                'duration': duration,
                'error': error_message,
                'step_logs': step_logs,
                'step_count': len(steps) if steps else 1
            })
            
        browser.close()
            
    return results
