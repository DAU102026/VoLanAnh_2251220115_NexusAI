import os
import json
import re
import time
import socket
import ipaddress
from pathlib import Path
from urllib.parse import urlparse, urljoin
from playwright.sync_api import sync_playwright
import google.generativeai as genai
from django.conf import settings
from django.core import signing

def decrypt_project_credentials(encoded_str):
    """Giải mã an toàn thông tin tài khoản test lưu trong Project.test_credentials."""
    default_creds = {'username': 'standard_user', 'password': 'secret_sauce'}
    if not encoded_str:
        return default_creds
    try:
        data = signing.loads(encoded_str, salt='nexusai-project-creds')
        if isinstance(data, dict) and data.get('username'):
            return {
                'username': data.get('username', 'standard_user'),
                'password': data.get('password', 'secret_sauce'),
            }
    except Exception:
        try:
            data = json.loads(encoded_str)
            if isinstance(data, dict) and data.get('username'):
                return {
                    'username': data.get('username', 'standard_user'),
                    'password': data.get('password', 'secret_sauce'),
                }
        except Exception:
            pass
    return default_creds


def encrypt_project_credentials(username, password, existing_encoded=''):
    """Mã hóa chữ ký bảo toàn thông tin tài khoản test khi lưu vào DB."""
    prev = decrypt_project_credentials(existing_encoded)
    payload = {
        'username': (username or '').strip() or prev.get('username', 'standard_user'),
        'password': (password or '').strip() or prev.get('password', 'secret_sauce'),
    }
    return signing.dumps(payload, salt='nexusai-project-creds')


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
    3. Gửi DOM tóm tắt sang Google Gemini 3.5 Flash-Lite AI để tự động sinh kịch bản Test Cases
    """
    # 1. Kiểm tra an toàn URL
    validate_url_security(url)

    extracted_elements = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()
        
        # Bắt hook kiểm tra chuyển hướng an toàn trên document chính (Redirect Validation)
        def on_response(response):
            if response.status in (301, 302, 307, 308) and response.request.resource_type == 'document':
                location = response.headers.get('location')
                if location:
                    resolved = urljoin(response.url, location)
                    validate_url_security(resolved)
        page.on("response", on_response)

        try:
            page.goto(url, timeout=30000, wait_until='domcontentloaded')
            page.wait_for_timeout(2000)
            
            # Trích xuất & tinh gọn DOM (DOM Pruning) theo thứ tự ưu tiên, loại bỏ phần tử ẩn/rỗng (tối đa 30 phần tử)
            raw_controls = page.query_selector_all('input, textarea, select, button, [role="button"]')
            raw_links = page.query_selector_all('a')
            seen_selectors = set()
            for el in (raw_controls + raw_links):
                if len(extracted_elements) >= 30:
                    break
                try:
                    if not el.is_visible():
                        continue
                    tag_name = el.evaluate('el => el.tagName.toLowerCase()')
                    el_type = (el.get_attribute('type') or '').lower()
                    if tag_name == 'input' and el_type == 'hidden':
                        continue
                    text = el.inner_text().strip() if tag_name != 'input' else ''
                    el_id = el.get_attribute('id') or ''
                    el_placeholder = el.get_attribute('placeholder') or ''
                    el_name = el.get_attribute('name') or ''
                    el_data_testid = el.get_attribute('data-testid') or ''
                    el_data_test = el.get_attribute('data-test') or ''
                    el_data_cy = el.get_attribute('data-cy') or ''
                    el_class = (el.get_attribute('class') or '').lower()
                    if tag_name == 'a' and ('skip' in el_class or 'skip to' in text.lower()):
                        continue

                    # Xác định selector tối ưu theo thứ tự ưu tiên chuẩn hóa
                    selector = ''
                    if el_data_testid:
                        selector = f"[data-testid='{el_data_testid}']"
                    elif el_data_test:
                        selector = f"[data-test='{el_data_test}']"
                    elif el_data_cy:
                        selector = f"[data-cy='{el_data_cy}']"
                    elif el_id:
                        selector = f"#{el_id}"
                    elif el_name:
                        selector = f"{tag_name}[name='{el_name}']"
                    elif el_placeholder:
                        selector = f"{tag_name}[placeholder='{el_placeholder}']"
                    elif text:
                        clean_txt = text.split('\n')[0].strip()[:24].replace("'", "")
                        if not clean_txt:
                            continue
                        selector = f"{tag_name}:has-text('{clean_txt}')"
                    else:
                        continue  # Bỏ qua phần tử vô danh không có selector đặc hiệu

                    if selector in seen_selectors:
                        continue
                    seen_selectors.add(selector)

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

    # Phân tích bằng Google Gemini 3.5 Flash-Lite AI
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
1. KHÔNG XÉ VỤN LUỒNG: Tuyệt đối KHÔNG tách một luồng nghiệp vụ thành các kịch bản đơn lẻ 1 bước. Với trang có form đăng nhập/nhập liệu, gộp thành luồng E2E đầy đủ:
   Bước 1: navigate -> {url} (assertion_type: "assert_url_contains" hoặc "assert_url_equals", KHÔNG dùng "assert_visible" với target là URL)
   Bước 2..N-1: điền/chọn các trường từ danh sách DOM đã cào
   Bước N: click nút submit / điều hướng
   Bước kiểm chứng (nếu kiểm tra nội dung trang mới hoặc thông báo lỗi): dùng action_type "navigate" với target_selector "" hoặc "wait_for_selector" cho vùng nội dung, tránh gắn "assert_text_contains" trực tiếp lên target là nút bấm.
2. TIỀN ĐỀ ĐĂNG NHẬP: Nếu kịch bản kiểm thử tính năng sau khi đăng nhập (giỏ hàng, profile, checkout...), BẮT BUỘC phải có chuỗi bước đăng nhập hoàn chỉnh ở đầu luồng để chạy được trên clean browser session.
3. BẢO MẬT: Tuyệt đối không sinh mật khẩu thật; với trang đăng nhập tiêu chuẩn, dùng biến giữ chỗ {{{{username}}}} và {{{{password}}}}.
4. SELECTOR ƯU TIÊN & ĐỘ BAO PHỦ: Bắt buộc dùng đúng selector từ danh sách phần tử DOM đã cào cho các bước trên trang gốc (ưu tiên data-test/data-testid > id > name > css), đồng thời bao phủ đa dạng các phần tử tương tác hiện có trên trang.
5. SỐ LƯỢNG KỊCH BẢN: Sinh 6 đến 8 luồng nghiệp vụ E2E thực tế phù hợp đúng với website {url} và các phần tử DOM đã quét (gồm luồng thành công chính và các luồng biên/lỗi hợp lệ).

Chỉ trả về DUY NHẤT chuỗi JSON array hợp lệ, không bọc trong backticks markdown, không kèm lời giải thích nào khác.
"""
    # Model chuẩn hóa: ưu tiên cấu hình từ .env/SRS; tự động fallback nhanh khi model 404/429/504
    primary_model = getattr(settings, 'GEMINI_MODEL', '') or os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')
    candidate_models = [primary_model]
    for fb in ('gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3-flash-preview', 'gemini-flash-latest'):
        if fb not in candidate_models:
            candidate_models.append(fb)

    last_error = None
    for m_name in candidate_models:
        model = genai.GenerativeModel(m_name)
        for attempt in range(2):
            try:
                if attempt > 0:
                    time.sleep(4.5)  # Delay an toàn 4.5s tránh vượt giới hạn 15 RPM của Gemini Free Tier
                response = model.generate_content(prompt, request_options={'timeout': 30})
                raw_text = response.text
                usage = getattr(response, 'usage_metadata', None)
                p_tok = getattr(usage, 'prompt_token_count', 0) if usage else max(1, len(prompt) // 4)
                c_tok = getattr(usage, 'candidates_token_count', 0) if usage else max(1, len(raw_text or '') // 4)
                t_tok = getattr(usage, 'total_token_count', 0) if usage else (p_tok + c_tok)
                match = re.search(r'\[.*\]', raw_text, re.DOTALL)
                if match:
                    test_cases_json = json.loads(match.group(0))
                    token_usage = {
                        'model': m_name,
                        'prompt_tokens': int(p_tok or 0),
                        'completion_tokens': int(c_tok or 0),
                        'total_tokens': int(t_tok or (int(p_tok or 0) + int(c_tok or 0))),
                    }
                    return test_cases_json, extracted_elements, token_usage
            except Exception as ex:
                last_error = ex
                err_txt = str(ex).lower()
                if any(k in err_txt for k in ('404', 'no longer available', 'not found', '429', 'quota exceeded', 'rate limit', '504', 'deadline', 'timed out')):
                    break  # Chuyển ngay sang model fallback khả dụng thay vì retry cùng model lỗi/hết quota/timeout
                time.sleep(1)

    raise ValueError(f"AI không trả về định dạng JSON hợp lệ sau 2 lần thử: {last_error}")


_VALID_ACTIONS = {'navigate', 'fill', 'click', 'hover', 'select_option', 'press_key', 'wait_for_selector', 'scroll'}
_VALID_ASSERTIONS = {
    'assert_visible', 'assert_not_visible', 'assert_text_equals', 'assert_text_contains',
    'assert_url_contains', 'assert_url_equals', 'assert_value_equals', 'assert_element_count',
    'assert_element_visible',
}


def _normalize_selector_token(sel):
    return re.sub(r'\s+', '', (sel or '').replace("'", '"').strip().lower())


def evaluate_generated_testcase(tc_data, steps_data, scanned_elements=None, url='', run_dry_run=False, credentials=None):
    """
    Thực thi bộ kiểm định 5 cấp (Cấp 1 Schema, Cấp 2 DOM Grounding, Cấp 3 Assertions, Cấp 4 Dry-run)
    để ghi kết quả chuẩn xác vào AIEvaluationLog thay cho dữ liệu ánh xạ tĩnh.
    """
    steps = steps_data or []
    step_count = len(steps)

    # Cấp 1: JSON Schema
    has_name = bool((tc_data.get('name') or '').strip())
    valid_sev = (tc_data.get('severity') or 'MEDIUM') in {'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'}
    steps_ok = step_count > 0 and all(
        (s.get('action_type') or s.get('action') or '') in _VALID_ACTIONS for s in steps
    )
    schema_valid = bool(has_name and valid_sev and steps_ok)

    # Chuẩn hóa tập selector có trên trang đã quét
    scanned_tokens = set()
    scanned_idents = set()
    for el in (scanned_elements or []):
        if isinstance(el, dict):
            for key in ('selector', 'id', 'name', 'data_test', 'data_testid', 'placeholder', 'class'):
                val = el.get(key)
                if val:
                    norm = _normalize_selector_token(str(val))
                    scanned_tokens.add(norm)
                    if key in ('id', 'name', 'data_test', 'data_testid', 'placeholder'):
                        scanned_idents.add(re.sub(r'[^a-z0-9]', '', norm))
                    if key == 'id' and not norm.startswith('#'):
                        scanned_tokens.add('#' + norm)
                    if key == 'class':
                        for cls in norm.split():
                            scanned_tokens.add('.' + cls.lstrip('.'))
                    if key == 'name':
                        scanned_tokens.add(f'[name="{norm}"]')
                        scanned_tokens.add(f'input[name="{norm}"]')
                    if key in ('data_test', 'data_testid', 'placeholder'):
                        scanned_tokens.add(f'[data-test="{norm}"]')
                        scanned_tokens.add(f'[data-testid="{norm}"]')
        elif isinstance(el, str):
            scanned_tokens.add(_normalize_selector_token(el))

    # Cấp 2: DOM Grounding (chỉ kiểm tra selector trên trang gốc đã quét, trước bước điều hướng/submit sang trang sau)
    on_scanned_page = True
    checked_selectors = []
    matched_selectors = 0
    failed_selectors = []
    next_page_steps = 0
    dynamic_steps = 0

    for s in steps:
        action = (s.get('action_type') or s.get('action') or 'click').strip()
        target = (s.get('target_selector') or s.get('selector') or '').strip()
        desc_lower = (s.get('description') or '').lower()
        assertion = (s.get('assertion_type') or '').strip()

        if action == 'navigate':
            continue

        # Bước đóng/kiểm tra popup động trên cùng trang (vd nút dấu X error-button) không nằm trên DOM ban đầu
        if 'đóng thông báo' in desc_lower or 'error-button' in target.lower() or ('[data-test="error"]' in target.lower() and action != 'click'):
            dynamic_steps += 1
            continue

        if not on_scanned_page:
            next_page_steps += 1
            continue

        if target:
            checked_selectors.append(target)
            norm_t = _normalize_selector_token(target)
            attr_m = re.search(r'\[(?:data-test|data-testid|id|name)=["\']([^"\']+)["\']\]', norm_t)
            target_ident = re.sub(r'[^a-z0-9]', '', attr_m.group(1) if attr_m else norm_t.lstrip('#.'))
            matched = (
                not scanned_tokens
                or norm_t in scanned_tokens
                or (target_ident and target_ident in scanned_idents)
                or any(norm_t in tok or tok in norm_t for tok in scanned_tokens if len(tok) > 3)
            )
            if matched:
                matched_selectors += 1
            else:
                failed_selectors.append(target)

        # Sau bước click điều hướng (submit form đăng nhập, sang trang giỏ hàng...) các bước sau thuộc trang khác
        if action in ('click', 'press_key') and (
            'url' in assertion or 'login' in target.lower() or 'submit' in target.lower() or 'đăng nhập' in desc_lower
        ):
            on_scanned_page = False

    checked_total = len(checked_selectors)
    dom_grounded = len(failed_selectors) == 0
    if checked_total == 0:
        cap2_desc = f"0/0 selector (chuyển URL), {next_page_steps} bước ở trang sau"
    elif failed_selectors:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét (FAILED: {failed_selectors[0]}), {next_page_steps} bước ở trang sau"
    elif dynamic_steps > 0:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét, {dynamic_steps} bước động đóng lỗi"
    elif next_page_steps > 0:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét, {next_page_steps} bước ở trang sau (không kiểm Cấp 2)"
    else:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét, 0 bước ở trang sau"

    # Cấp 3: Assertion validity
    assertion_count = sum(1 for s in steps if (s.get('assertion_type') or '').strip() in _VALID_ASSERTIONS)
    assertion_valid = assertion_count > 0

    # Cấp 4: Optional Dry-run
    dry_run_status = 'NOT_RUN'
    dry_run_duration = 0.0
    dry_run_error = ''
    if run_dry_run and url:
        dry_res = execute_test_cases(url, [{
            'id': tc_data.get('id', 0),
            'name': tc_data.get('name', 'Dry-run'),
            'steps': steps,
        }], credentials=credentials)
        if dry_res:
            r0 = dry_res[0]
            dry_run_status = 'PASSED' if r0.get('status') == 'PASSED' else 'FAILED'
            dry_run_duration = r0.get('duration', 0.0)
            dry_run_error = r0.get('error') or ''

    # Tổng hợp điểm chất lượng
    score = 0.0
    score += 25.0 if schema_valid else 0.0
    score += 35.0 if dom_grounded else max(5.0, 20.0 * (matched_selectors / checked_total)) if checked_total else 35.0
    score += 25.0 if assertion_valid else 0.0
    score += 15.0 if dry_run_status == 'PASSED' else (10.0 if dry_run_status == 'NOT_RUN' else 0.0)

    return {
        'schema_valid': schema_valid,
        'dom_grounded': dom_grounded,
        'assertion_valid': assertion_valid,
        'dry_run_status': dry_run_status,
        'quality_score': round(score, 1),
        'validation_details': {
            'cap2_desc': cap2_desc,
            'cap2_failed': not dom_grounded,
            'matched_selectors': matched_selectors,
            'selector_count': checked_total,
            'next_page_steps': next_page_steps,
            'dynamic_steps': dynamic_steps,
            'failed_selectors': failed_selectors,
            'assertion_count': assertion_count,
            'step_count': step_count,
            'dry_run_duration': dry_run_duration,
            'dry_run_error': dry_run_error,
        },
    }


def _run_case_on_browser(browser, url, tc, creds, run_id=None, cancel_event=None):
    """Thực thi một kịch bản E2E đơn lẻ trong Browser Context độc lập, chụp ảnh khi lỗi."""
    tc_id = tc.get('id')
    tc_name = tc.get('name', 'Kịch bản kiểm thử')
    steps = tc.get('steps', [])
    start_time = time.time()

    context = browser.new_context(viewport={'width': 1280, 'height': 800})
    page = context.new_page()

    tc_status = 'PASSED'
    error_message = ''
    failed_step_number = None
    screenshot_rel_path = ''
    step_logs = []

    try:
        if steps:
            for step in steps:
                if cancel_event and cancel_event.is_set():
                    tc_status = 'ERROR'
                    error_message = 'Phiên chạy đã bị hủy bởi người dùng (FR-5.7).'
                    break

                s_order = step.get('step_order', 1)
                action = step.get('action_type', 'click')
                target = step.get('target_selector', '') or ''
                val = step.get('input_value', '') or ''
                assertion = step.get('assertion_type', '') or ''
                expected = step.get('expected_value', '') or ''
                step_desc = step.get('description', '') or action

                if '{{username}}' in str(val):
                    val = str(val).replace('{{username}}', creds.get('username', 'standard_user'))
                if '{{password}}' in str(val):
                    val = str(val).replace('{{password}}', creds.get('password', 'secret_sauce'))
                if '{{username}}' in str(expected):
                    expected = str(expected).replace('{{username}}', creds.get('username', 'standard_user'))
                if '{{password}}' in str(expected):
                    expected = str(expected).replace('{{password}}', creds.get('password', 'secret_sauce'))

                s_start = time.time()
                try:
                    if action == 'navigate':
                        dest_url = target if target.startswith('http') else url
                        page.goto(dest_url, timeout=15000, wait_until='domcontentloaded')
                    elif action == 'fill':
                        page.wait_for_selector(target, timeout=10000)
                        page.fill(target, str(val))
                    elif action == 'click':
                        page.wait_for_selector(target, timeout=10000)
                        prev_pages = len(context.pages)
                        page.click(target)
                        page.wait_for_timeout(300)
                        if len(context.pages) > prev_pages:
                            page = context.pages[-1]
                            page.wait_for_load_state('domcontentloaded')
                    elif action == 'hover':
                        page.wait_for_selector(target, timeout=10000)
                        page.hover(target)
                    elif action == 'select_option':
                        page.wait_for_selector(target, timeout=10000)
                        page.select_option(target, str(val))
                    elif action == 'press_key':
                        page.keyboard.press(str(val) or 'Enter')
                    elif action == 'wait_for_selector':
                        page.wait_for_selector(target, timeout=10000)
                    elif action == 'scroll':
                        page.evaluate("window.scrollBy(0, 400)")

                    page.wait_for_timeout(250)

                    if assertion and assertion != 'none':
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
                                raise AssertionError(f"Văn bản không khớp: kỳ vọng '{expected}', thực tế '{actual_txt}'")
                        elif assertion == 'assert_text_contains':
                            use_body = action in ('click', 'press_key', 'navigate', 'fill') or not target or target.startswith('http')
                            actual_txt = page.inner_text('body').strip() if use_body else page.inner_text(target).strip()
                            if expected.strip() not in actual_txt:
                                raise AssertionError(f"Không tìm thấy đoạn text '{expected}' trong {'body' if use_body else target}")
                        elif assertion == 'assert_value_equals':
                            page.wait_for_selector(target, timeout=5000)
                            actual_val = page.input_value(target)
                            if actual_val != expected:
                                raise AssertionError(f"Giá trị ô nhập không khớp: kỳ vọng '{expected}', thực tế '{actual_val}'")
                        elif assertion in ('assert_visible', 'assert_element_visible'):
                            check_sel = 'body' if (action == 'navigate' or not target or target.startswith('http')) else target
                            if not page.is_visible(check_sel):
                                raise AssertionError(f"Phần tử {check_sel} không hiển thị trên giao diện")
                        elif assertion == 'assert_not_visible':
                            if page.is_visible(target):
                                raise AssertionError(f"Phần tử {target} vẫn còn hiển thị (kỳ vọng ẩn)")
                        elif assertion == 'assert_element_count':
                            count = len(page.query_selector_all(target))
                            if str(count) != str(expected):
                                raise AssertionError(f"Số lượng phần tử không khớp: kỳ vọng {expected}, thực tế {count}")

                    step_logs.append({
                        'step_order': s_order,
                        'action': action,
                        'target': target,
                        'assertion_type': assertion,
                        'expected_value': expected,
                        'status': 'PASSED',
                        'duration': round(time.time() - s_start, 2),
                        'description': step_desc,
                    })
                except Exception as step_ex:
                    tc_status = 'FAILED'
                    failed_step_number = s_order
                    error_message = str(step_ex)[:500]
                    step_logs.append({
                        'step_order': s_order,
                        'action': action,
                        'target': target,
                        'assertion_type': assertion,
                        'expected_value': expected,
                        'status': 'FAILED',
                        'duration': round(time.time() - s_start, 2),
                        'description': step_desc,
                        'error': error_message,
                    })
                    try:
                        media_dir = Path(settings.MEDIA_ROOT) / 'screenshots'
                        media_dir.mkdir(parents=True, exist_ok=True)
                        fname = f"defect_run{run_id or 0}_tc{tc_id or 0}_step{s_order}.png"
                        page.screenshot(path=str(media_dir / fname))
                        screenshot_rel_path = f"screenshots/{fname}"
                    except Exception:
                        pass
                    break
        else:
            page.goto(url, timeout=20000, wait_until='domcontentloaded')
            selector = tc.get('selector', 'body')
            action = tc.get('action', 'click')
            val = tc.get('value', '')
            if '{{username}}' in str(val):
                val = str(val).replace('{{username}}', creds.get('username', 'standard_user'))
            if '{{password}}' in str(val):
                val = str(val).replace('{{password}}', creds.get('password', 'secret_sauce'))
            if selector and selector != 'body':
                page.wait_for_selector(selector, timeout=10000)
            if action == 'fill':
                page.fill(selector, str(val))
            elif action == 'click':
                page.click(selector)
    except Exception as ex:
        tc_status = 'FAILED'
        failed_step_number = failed_step_number or 1
        error_message = str(ex)[:500]
    finally:
        context.close()

    return {
        'id': tc_id,
        'name': tc_name,
        'status': tc_status,
        'duration': round(time.time() - start_time, 2),
        'error': error_message,
        'failed_step_number': failed_step_number,
        'screenshot_path': screenshot_rel_path,
        'step_logs': step_logs,
        'step_count': len(steps) if steps else 1,
    }


def execute_test_cases(url, test_cases, credentials=None, run_id=None, cancel_event=None, on_case_done=None):
    """
    Thực thi danh sách test case trên trang bằng Playwright Python:
    - Hỗ trợ hủy giữa chừng qua cancel_event (FR-5.7) và callback on_case_done(result) để cập nhật DB real-time.
    - Ghi nhận đầy đủ step_logs, failed_step_number và chụp ảnh màn hình lỗi.
    """
    results = []
    creds = credentials or {'username': 'standard_user', 'password': 'secret_sauce'}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for tc in test_cases:
                if cancel_event and cancel_event.is_set():
                    break
                res = _run_case_on_browser(browser, url, tc, creds, run_id=run_id, cancel_event=cancel_event)
                results.append(res)
                if on_case_done:
                    on_case_done(res)
        finally:
            browser.close()

    return results
