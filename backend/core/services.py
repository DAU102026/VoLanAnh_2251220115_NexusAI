import os
import sys
import json
import re
import time
import uuid
import socket
import ipaddress
import base64
import hashlib
import subprocess
import threading
from pathlib import Path
from urllib.parse import urlparse, urljoin
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator

from playwright.sync_api import sync_playwright
import google.generativeai as genai
try:
    from cryptography.fernet import Fernet
except ImportError:
    Fernet = None
from django.conf import settings
from django.core import signing


# ==============================================================================
# 1. BẢO MẬT TÀI KHOẢN TEST: FERNET AES-256 (FR-2.6)
# ==============================================================================
def _get_fernet_cipher():
    """Tạo đối tượng mã hóa Fernet (AES-256-CBC) dẫn xuất an toàn từ SECRET_KEY."""
    if Fernet is None:
        raise ImportError("Thư viện 'cryptography' chưa được cài đặt. Vui lòng chạy: pip install cryptography")
    fernet_key = getattr(settings, 'FERNET_KEY', None)
    if fernet_key:
        if isinstance(fernet_key, str):
            fernet_key = fernet_key.encode('utf-8')
        return Fernet(fernet_key)

    secret = getattr(settings, 'SECRET_KEY', 'nexusai-default-secret')
    digest = hashlib.sha256(secret.encode('utf-8')).digest()
    key_b64 = base64.urlsafe_b64encode(digest)
    return Fernet(key_b64)


def encrypt_project_credentials(username, password, existing_encoded=''):
    """
    Mã hóa tài khoản test của dự án bằng thuật toán Fernet AES-256 (FR-2.6).
    Không tự động gán bất kỳ tài khoản mặc định nào nếu người dùng không cung cấp.
    """
    u = (username or '').strip()
    p = (password or '').strip()
    if not u and not p and existing_encoded:
        prev = decrypt_project_credentials(existing_encoded)
        u = prev.get('username', '')
        p = prev.get('password', '')

    if not u and not p:
        return ""

    payload = json.dumps({'username': u, 'password': p})
    cipher = _get_fernet_cipher()
    return cipher.encrypt(payload.encode('utf-8')).decode('utf-8')


def decrypt_project_credentials(encoded_str):
    """
    Giải mã tài khoản test từ CSDL bằng Fernet AES-256.
    Nếu không có tài khoản, trả về dict rỗng, không tự fallback sang tài khoản giả.
    """
    if not encoded_str:
        return {'username': '', 'password': ''}

    cipher = _get_fernet_cipher()
    try:
        decrypted = cipher.decrypt(encoded_str.encode('utf-8')).decode('utf-8')
        data = json.loads(decrypted)
        return {
            'username': data.get('username', ''),
            'password': data.get('password', ''),
        }
    except Exception:
        # Tương thích ngược với định dạng signing / JSON cũ trong quá trình nạp
        try:
            data = signing.loads(encoded_str, salt='nexusai-project-creds')
            if isinstance(data, dict):
                return {'username': data.get('username', ''), 'password': data.get('password', '')}
        except Exception:
            pass
        try:
            data = json.loads(encoded_str)
            if isinstance(data, dict):
                return {'username': data.get('username', ''), 'password': data.get('password', '')}
        except Exception:
            pass

    return {'username': '', 'password': ''}


# ==============================================================================
# 2. BỘ LỌC AN TOÀN SSRF TOÀN DIỆN (NFR-6, FR-4.1)
# ==============================================================================
def validate_url_security(url, allowed_whitelist=None):
    """
    Kiểm tra an toàn phòng chống tấn công SSRF:
    1. Kiểm tra scheme (chỉ chấp nhận http hoặc https).
    2. Phân giải DNS qua getaddrinfo để lấy toàn bộ địa chỉ IPv4 & IPv6.
    3. Chặn triệt để IP Loopback (127.0.0.0/8, ::1), Private Subnet (RFC 1918),
       Link-local, Cloud Metadata (169.254.169.254) và 0.0.0.0.
    4. Whitelist máy chủ nội bộ an toàn đọc từ settings.SSRF_ALLOWED_HOSTS
       (mặc định chỉ chứa web-demo-app.internal, TUYỆT ĐỐI KHÔNG có localhost/127.0.0.1).
    """
    if not url:
        raise ValueError("URL không được để trống.")

    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        raise ValueError("Chỉ hỗ trợ giao thức HTTP hoặc HTTPS.")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Địa chỉ URL không hợp lệ (thiếu hostname).")

    # Whitelist cấu hình trong settings.py / .env
    # Mặc định danh sách trống hoặc chỉ có hostname nội bộ nghiệp vụ được phê duyệt, TUYỆT ĐỐI không có localhost/127.0.0.1
    whitelist = list(allowed_whitelist if allowed_whitelist is not None else getattr(settings, 'SSRF_ALLOWED_HOSTS', []))
    sanitized_whitelist = {
        w.strip().lower() for w in whitelist
        if w.strip().lower() not in ('localhost', 'localhost.localdomain', '127.0.0.1', '::1', '0.0.0.0', '169.254.169.254')
    }

    # Chặn trực tiếp hostname là localhost hoặc đại diện local
    if hostname.lower() in ('localhost', 'localhost.localdomain', '127.0.0.1', '::1', '0.0.0.0'):
        raise ValueError(f"Cảnh báo bảo mật: Hostname '{hostname}' thuộc mạng nội bộ/cục bộ, bị chặn bởi bộ lọc SSRF.")

    if hostname.lower() in sanitized_whitelist:
        return True

    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        raise ValueError(f"Không thể phân giải tên miền: {hostname}")

    for item in addr_info:
        ip_str = item[4][0]
        try:
            ip = ipaddress.ip_address(ip_str)
            if (
                ip.is_loopback
                or ip.is_private
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_unspecified
                or ip.is_multicast
                or ip_str in ('169.254.169.254', '0.0.0.0')
            ):
                raise ValueError(
                    f"Cảnh báo bảo mật: Địa chỉ IP {ip_str} thuộc mạng nội bộ hoặc cloud metadata, bị chặn bởi bộ lọc SSRF."
                )
        except ValueError as err:
            if "bị chặn bởi bộ lọc SSRF" in str(err):
                raise
            pass

    return True


# ==============================================================================
# 3. SCHEMAS PYDANTIC XÁC THỰC DỮ LIỆU ĐẦU RA TỪ GEMINI AI (NFR-9)
# ==============================================================================
ActionTypeLiteral = Literal[
    'navigate', 'click', 'fill', 'hover',
    'select_option', 'press_key', 'wait_for_selector', 'scroll'
]
AssertionTypeLiteral = Literal[
    'assert_visible', 'assert_not_visible', 'assert_text_equals', 'assert_text_contains',
    'assert_url_contains', 'assert_url_equals', 'assert_value_equals', 'assert_element_count',
    ''
]


class TestStepSchema(BaseModel):
    step_order: int
    action_type: ActionTypeLiteral
    target_selector: Optional[str] = ""
    input_value: Optional[str] = ""
    assertion_type: Optional[AssertionTypeLiteral] = ""
    expected_value: Optional[str] = ""
    expected_error_message: Optional[str] = ""
    description: Optional[str] = ""

    @field_validator('assertion_type', mode='before')
    @classmethod
    def _normalize_nullable_assertion(cls, v):
        return '' if v is None else v


class TestCaseSchema(BaseModel):
    name: str
    severity: Optional[str] = "MEDIUM"
    priority: Optional[str] = "P2"
    description: Optional[str] = ""
    steps: List[TestStepSchema]


# ==============================================================================
# 4. QUÉT DOM & GỌI GEMINI AI SINH TEST CASE (FR-4.1 - FR-4.4)
# ==============================================================================
DEFAULT_GEMINI_FALLBACK_MODELS = [
    'gemini-3.5-flash-lite',
    'gemini-flash-lite-latest',
    'gemini-3.8-flash',
    'gemini-3.5-flash',
]


def get_gemini_model_chain():
    """Trả về chuỗi mô hình Gemini theo thứ tự ưu tiên từ settings/.env."""
    primary = (getattr(settings, 'GEMINI_MODEL', '') or os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')).strip()
    configured_fallbacks = list(getattr(settings, 'GEMINI_FALLBACK_MODELS', DEFAULT_GEMINI_FALLBACK_MODELS))
    chain = []
    for m in [primary] + configured_fallbacks:
        m_clean = (m or '').strip()
        if m_clean and m_clean not in chain:
            chain.append(m_clean)
    return chain or list(DEFAULT_GEMINI_FALLBACK_MODELS)


def _attach_ssrf_route(page):
    """Chặn mọi request điều hướng nguy hiểm (bao gồm HTTP redirect) tới IP nội bộ/metadata."""
    def handle_route(route):
        req = route.request
        if req.is_navigation_request():
            try:
                validate_url_security(req.url)
                route.continue_()
            except Exception:
                route.abort("blockedbyclient")
        else:
            route.continue_()

    page.route("**/*", handle_route)


_PW_INSTALL_LOCK = threading.Lock()


def _launch_chromium(playwright_ctx):
    """
    Khởi chạy Chromium Headless an toàn cho cả Windows local và Render Linux Container.
    - Ưu tiên dùng PLAYWRIGHT_BROWSERS_PATH trong thư mục dự án (tránh mất ~/.cache trên Render).
    - Nếu file thực thi chưa có (cache bị dọn), tự cài đặt một lần rồi khởi chạy lại.
    """
    project_pw = Path(settings.BASE_DIR) / '.playwright-browsers'
    if not os.getenv('PLAYWRIGHT_BROWSERS_PATH'):
        if project_pw.exists():
            os.environ['PLAYWRIGHT_BROWSERS_PATH'] = str(project_pw)
        elif os.path.exists('/opt/render/project/src'):
            os.environ['PLAYWRIGHT_BROWSERS_PATH'] = str(project_pw)

    launch_args = [
        '--no-sandbox',
        '--disable-dev-shm-usage',
        '--disable-gpu',
        '--disable-extensions',
        '--disable-background-networking',
        '--disable-sync',
        '--disable-default-apps',
        '--mute-audio',
        '--no-first-run',
        '--js-flags=--max-old-space-size=128',
    ]
    if os.name != 'nt':
        launch_args.extend(['--no-zygote', '--renderer-process-limit=1'])
    exe_path = getattr(playwright_ctx.chromium, 'executable_path', None)
    if isinstance(exe_path, str) and exe_path and not os.path.exists(exe_path):
        with _PW_INSTALL_LOCK:
            if not os.path.exists(playwright_ctx.chromium.executable_path):
                subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'], check=True, timeout=180)
    try:
        return playwright_ctx.chromium.launch(headless=True, args=launch_args)
    except Exception as ex:
        if "executable doesn't exist" in str(ex).lower() or 'playwright install' in str(ex).lower():
            with _PW_INSTALL_LOCK:
                subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'], check=True, timeout=180)
            return playwright_ctx.chromium.launch(headless=True, args=launch_args)
        raise


def scrape_and_analyze(url, is_cancelled=None, deadline_ts=None, on_phase=None):
    """
    1. Kiểm tra SSRF an toàn trên URL.
    2. Dùng Playwright mở URL và trích xuất các phần tử DOM tương tác (button, input, form, a...).
    3. Gửi DOM sang Gemini AI (ưu tiên gemini-3.5-flash-lite, tự chuyển mô hình dự phòng theo thứ tự khi lỗi)
       với prompt chuẩn E2E và Few-shot.
    4. Xác thực kết quả bằng Pydantic TestCaseSchema (NFR-9) kèm retry.
    """
    validate_url_security(url)

    def _check_abort():
        if is_cancelled and is_cancelled():
            raise InterruptedError("Phiên sinh AI đã bị hủy theo yêu cầu người dùng.")
        if deadline_ts and time.time() > deadline_ts:
            raise TimeoutError("Quá thời gian xử lý quét DOM & sinh kịch bản AI.")

    _check_abort()
    if on_phase:
        on_phase('CRAWLING')
    extracted_elements = []

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        # Chặn các request điều hướng nguy hiểm (SSRF Protection qua page.route)
        _attach_ssrf_route(page)
        page.goto(url, timeout=30000, wait_until='domcontentloaded')
        # Kiểm tra an toàn URL sau khi hoàn tất tải trang
        validate_url_security(page.url)
        page.wait_for_timeout(1000)

        raw_elements = page.evaluate('''() => {
            const interactables = Array.from(document.querySelectorAll('button, input, select, textarea, a, form, [data-test], [data-testid]'));
            return interactables.slice(0, 30).map((el, index) => {
                let sel = '';
                if (el.getAttribute('data-test')) sel = `[data-test="${el.getAttribute('data-test')}"]`;
                else if (el.getAttribute('data-testid')) sel = `[data-testid="${el.getAttribute('data-testid')}"]`;
                else if (el.id) sel = `#${el.id}`;
                else if (el.name) sel = `${el.tagName.toLowerCase()}[name="${el.name}"]`;
                else if (el.className && typeof el.className === 'string') {
                    const firstClass = el.className.trim().split(/\\s+/)[0];
                    if (firstClass) sel = `.${firstClass}`;
                }
                if (!sel) sel = el.tagName.toLowerCase();

                return {
                    index: index + 1,
                    tag: el.tagName.toLowerCase(),
                    type: el.type || '',
                    id: el.id || '',
                    name: el.name || '',
                    data_test: el.getAttribute('data-test') || '',
                    data_testid: el.getAttribute('data-testid') || '',
                    selector: sel,
                    text: (el.innerText || el.value || el.placeholder || '').slice(0, 50).trim(),
                    placeholder: el.placeholder || ''
                };
            });
        }''')

        extracted_elements = raw_elements
        browser.close()

    _check_abort()
    if on_phase:
        on_phase('GENERATING')

    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.environ.get('GEMINI_API_KEY', '')
    if not api_key:
        raise ValueError("Chưa cấu hình GEMINI_API_KEY trong hệ thống.")

    genai.configure(api_key=api_key)
    model_chain = get_gemini_model_chain()

    prompt = f"""Bạn là Chuyên gia Kiểm thử Tự động hóa QA Automation Cao cấp (Senior QA Automation Engineer).
Nhiệm vụ của bạn là phân tích cấu trúc DOM trang web mục tiêu và tự động sinh ra các kịch bản kiểm thử E2E (End-to-End) đa bước chuẩn xác.

ĐỊA CHỈ TRANG WEB MỤC TIÊU: {url}

DANH SÁCH PHẦN TỬ DOM THỰC TẾ TRÍCH XUẤT TỪ TRANG:
{json.dumps(extracted_elements, indent=2, ensure_ascii=False)}

FEW-SHOT VÍ DỤ MẪU (CHUẨN ĐỊNH DẠNG ĐẦU RA THEO SRS 3.3):
[
  {{
    "name": "TC-001: Đăng nhập thành công với tài khoản hợp lệ",
    "severity": "CRITICAL",
    "priority": "P1",
    "description": "Xác thực luồng đăng nhập thành công đưa người dùng vào trang quản trị sản phẩm",
    "steps": [
      {{
        "step_order": 1,
        "action_type": "navigate",
        "target_selector": "{url}",
        "input_value": "",
        "assertion_type": "assert_url_contains",
        "expected_value": "{urlparse(url).netloc}",
        "description": "Mở trang đăng nhập mục tiêu"
      }},
      {{
        "step_order": 2,
        "action_type": "fill",
        "target_selector": "[data-test=\\"username\\"]",
        "input_value": "{{{{username}}}}",
        "assertion_type": "assert_visible",
        "expected_value": "",
        "description": "Nhập tên đăng nhập chuẩn"
      }},
      {{
        "step_order": 3,
        "action_type": "fill",
        "target_selector": "[data-test=\\"password\\"]",
        "input_value": "{{{{password}}}}",
        "assertion_type": "assert_visible",
        "expected_value": "",
        "description": "Nhập mật khẩu kiểm thử"
      }},
      {{
        "step_order": 4,
        "action_type": "click",
        "target_selector": "[data-test=\\"login-button\\"]",
        "input_value": "",
        "assertion_type": "assert_url_contains",
        "expected_value": "inventory",
        "description": "Nhấn nút đăng nhập và kiểm chứng chuyển hướng thành công"
      }}
    ]
  }},
  {{
    "name": "TC-002: Đăng nhập thất bại khi để trống mật khẩu",
    "severity": "HIGH",
    "priority": "P2",
    "description": "Kiểm tra hệ thống hiển thị thông báo lỗi khi người dùng chỉ nhập username và bỏ trống password",
    "steps": [
      {{
        "step_order": 1,
        "action_type": "navigate",
        "target_selector": "{url}",
        "input_value": "",
        "assertion_type": "assert_url_equals",
        "expected_value": "{url}",
        "description": "Truy cập biểu mẫu đăng nhập"
      }},
      {{
        "step_order": 2,
        "action_type": "fill",
        "target_selector": "[data-test=\\"username\\"]",
        "input_value": "{{{{username}}}}",
        "assertion_type": "assert_visible",
        "expected_value": "",
        "description": "Nhập tên người dùng"
      }},
      {{
        "step_order": 3,
        "action_type": "click",
        "target_selector": "[data-test=\\"login-button\\"]",
        "input_value": "",
        "assertion_type": "assert_visible",
        "expected_value": "",
        "description": "Nhấn nút đăng nhập mà không nhập mật khẩu"
      }},
      {{
        "step_order": 4,
        "action_type": "wait_for_selector",
        "target_selector": "[data-test=\\"error\\"]",
        "input_value": "",
        "assertion_type": "assert_text_contains",
        "expected_value": "Password is required",
        "description": "Xác nhận thông báo lỗi bắt buộc nhập mật khẩu xuất hiện"
      }}
    ]
  }}
]

QUY TẮC BẮT BUỘC:
1. KHÔNG XÉ VỤN LUỒNG: Tuyệt đối KHÔNG tách luồng thành các test case đơn lẻ 1 bước. Mỗi kịch bản phải là một chuỗi hành trình nghiệp vụ hoàn chỉnh (E2E).
2. TIỀN ĐỀ ĐĂNG NHẬP: Các kịch bản kiểm tra chức năng nội bộ (giỏ hàng, thanh toán, cài đặt...) phải bao gồm chuỗi bước đăng nhập hoàn chỉnh ở đầu.
3. BẢO MẬT BIẾN GIỮ CHỖ: Sử dụng biến giữ chỗ {{{{username}}}} và {{{{password}}}}, không hardcode mật khẩu thật.
4. SELECTOR THỰC TẾ: Bắt buộc sử dụng đúng các selector có trong danh sách phần tử DOM đã cào ở trên (ưu tiên data-test, data-testid, id).
5. SỐ LƯỢNG KỊCH BẢN: Sinh từ 6 đến 8 kịch bản E2E thực tế (gồm luồng chuẩn, luồng dữ liệu biên, và luồng kiểm tra thông báo lỗi).

CHỈ TRẢ VỀ DUY NHẤT CHUỖI JSON ARRAY HỢP LỆ, KHÔNG BỌC TRONG MARKDOWN, KHÔNG CÓ LỜI DẪN.
"""

    last_error = None
    tried_models = []

    for candidate_model in model_chain:
        _check_abort()
        tried_models.append(candidate_model)
        model = genai.GenerativeModel(candidate_model)

        for attempt in range(3):
            _check_abort()
            try:
                current_prompt = prompt
                if attempt > 0 and last_error:
                    time.sleep(3.0)
                    _check_abort()
                    current_prompt = (
                        f"{prompt}\n\n"
                        f"[LƯU Ý THỬ LẠI - PHẢN HỒI LỖI LẦN TRƯỚC]: Lần phản hồi trước gặp lỗi: {str(last_error)}. "
                        f"Vui lòng tự sửa lỗi và đảm bảo trả về chuỗi JSON array hợp lệ, tuân thủ 100% Pydantic Schema."
                    )

                response = model.generate_content(current_prompt, request_options={'timeout': 35})
                raw_text = response.text
                usage = getattr(response, 'usage_metadata', None)
                p_tok = getattr(usage, 'prompt_token_count', 0) if usage else max(1, len(current_prompt) // 4)
                c_tok = getattr(usage, 'candidates_token_count', 0) if usage else max(1, len(raw_text or '') // 4)
                t_tok = getattr(usage, 'total_token_count', 0) if usage else (p_tok + c_tok)

                match = re.search(r'\[.*\]', raw_text, re.DOTALL)
                if not match:
                    raise ValueError("AI không trả về khối JSON array hợp lệ.")

                parsed_json = json.loads(match.group(0))
                if not isinstance(parsed_json, list):
                    raise ValueError("Dữ liệu phản hồi phải là một danh sách JSON array các kịch bản kiểm thử.")

                # Xác thực cấu trúc qua Pydantic TestCaseSchema (NFR-9)
                validated_cases = []
                for item in parsed_json:
                    validated = TestCaseSchema.model_validate(item)
                    validated_cases.append(validated.model_dump())

                token_usage = {
                    'model': candidate_model,
                    'tried_models': list(tried_models),
                    'prompt_tokens': int(p_tok or 0),
                    'completion_tokens': int(c_tok or 0),
                    'total_tokens': int(t_tok or (int(p_tok or 0) + int(c_tok or 0))),
                }
                return validated_cases, extracted_elements, token_usage
            except (InterruptedError, TimeoutError):
                raise
            except Exception as ex:
                last_error = ex
                err_lower = str(ex).lower()
                # Khi gặp lỗi hạ tầng/quota/model -> chuyển ngay sang mô hình dự phòng tiếp theo theo thứ tự
                if any(k in err_lower for k in ('404', 'not found', '429', 'quota', 'rate limit', 'resource_exhausted', '503', '504', 'timeout', 'unavailable')):
                    break
                time.sleep(1.0)

    raise ValueError(f"Không thể sinh kịch bản kiểm thử AI sau khi thử chuỗi mô hình {tried_models}: {last_error}")


# ==============================================================================
# 5. HỆ THỐNG KIỂM ĐỊNH 5 CẤP CHẤT LƯỢNG TEST CASE (FR-4.3, FR-7.5)
# ==============================================================================
_VALID_ACTIONS = {'navigate', 'fill', 'click', 'hover', 'select_option', 'press_key', 'wait_for_selector', 'scroll'}
_VALID_ASSERTIONS = {
    'assert_visible', 'assert_not_visible', 'assert_text_equals', 'assert_text_contains',
    'assert_url_contains', 'assert_url_equals', 'assert_value_equals', 'assert_element_count',
}


def _url_assertion_implies_navigation(base_url, assertion, expected_value):
    """Kiểm tra assertion URL có hàm ý điều hướng sang URL mới khác trang đã quét hay không."""
    if assertion not in ('assert_url_contains', 'assert_url_equals') or not expected_value:
        return False
    exp = str(expected_value).strip()
    if not exp:
        return False
    if not base_url:
        return True
    if assertion == 'assert_url_equals':
        abs_exp = urljoin(base_url, exp)
        p_exp, p_base = urlparse(abs_exp), urlparse(base_url)
        return (p_exp.netloc.lower() != p_base.netloc.lower()) or (p_exp.path.rstrip('/') != p_base.path.rstrip('/'))
    # assert_url_contains: chuyển trang khi chuỗi kỳ vọng chưa tồn tại trong URL trang đã quét
    return exp.lower() not in base_url.lower()


def _normalize_selector_token(sel):
    return re.sub(r'\s+', '', (sel or '').replace("'", '"').strip().lower())


def evaluate_generated_testcase(tc_data, steps_data, scanned_elements=None, url='', run_dry_run=False, credentials=None):
    """
    Thực thi bộ thẩm định chất lượng 5 cấp theo SRS/HLD:
    - Cấp 1 (Schema): Kiểm tra trường bắt buộc, action và severity hợp lệ (25 điểm).
    - Cấp 2 (DOM Grounding): Kiểm tra selector thực tế trên trang đã quét (35 điểm).
      + Nếu scanned_elements rỗng: Trượt Cấp 2 (không cho qua bừa).
      + Không so khớp chuỗi con rộng.
      + Không tự chuyển đổi placeholder thành data-test.
      + Không hardcode selector động.
      + Nhận diện chính xác bước điều hướng/submit để dừng kiểm Cấp 2 cho các trang tiếp theo.
    - Cấp 3 (Assertion): Có ít nhất 1 assertion hợp lệ (25 điểm).
    - Cấp 4 (Dry-run): Chạy thử trên môi trường clean (15 điểm nếu PASSED, 0 điểm nếu FAILED/NOT_RUN).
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

    # Xây dựng tập selector hợp lệ từ danh sách phần tử DOM đã cào
    # Chuẩn hóa token nghiêm ngặt, TUYỆT ĐỐI không so khớp chuỗi con lỏng lẻo hay tự đổi placeholder
    scanned_tokens = set()
    for el in (scanned_elements or []):
        if isinstance(el, dict):
            tag_name = (el.get('tag') or '').strip().lower()

            # Selector chính thức
            sel_val = el.get('selector')
            if sel_val:
                scanned_tokens.add(_normalize_selector_token(str(sel_val)))

            # ID (#id)
            id_val = el.get('id')
            if id_val:
                clean_id = _normalize_selector_token(str(id_val)).lstrip('#')
                if clean_id:
                    scanned_tokens.add('#' + clean_id)
                    if tag_name:
                        scanned_tokens.add(f'{tag_name}#{clean_id}')

            # Name ([name="..."] hoặc tag[name="..."])
            name_val = el.get('name')
            if name_val:
                norm_name = _normalize_selector_token(str(name_val))
                scanned_tokens.add(f'[name="{norm_name}"]')
                if tag_name:
                    scanned_tokens.add(f'{tag_name}[name="{norm_name}"]')

            # Data-test / Data-testid ([data-test="..."])
            for dt_key in ('data_test', 'data_testid'):
                dt_val = el.get(dt_key)
                if dt_val:
                    norm_dt = _normalize_selector_token(str(dt_val))
                    attr_name = dt_key.replace('_', '-')
                    scanned_tokens.add(f'[{attr_name}="{norm_dt}"]')
                    if tag_name:
                        scanned_tokens.add(f'{tag_name}[{attr_name}="{norm_dt}"]')

            # Class (.class_name)
            cls_val = el.get('class')
            if cls_val:
                for c in str(cls_val).split():
                    clean_c = c.strip().lstrip('.')
                    if clean_c:
                        scanned_tokens.add('.' + _normalize_selector_token(clean_c))

            # Form tag
            if tag_name == 'form':
                scanned_tokens.add('form')
        elif isinstance(el, str):
            scanned_tokens.add(_normalize_selector_token(el))

    # Cấp 2: DOM Grounding
    # Nếu danh sách phần tử quét rỗng -> TRƯỢT Cấp 2 ngay lập tức
    has_scanned_elements = bool(scanned_elements and len(scanned_elements) > 0)
    on_scanned_page = True
    checked_selectors = []
    matched_selectors = 0
    failed_selectors = []
    next_page_steps = 0

    prev_action = ''
    for s in steps:
        action = (s.get('action_type') or s.get('action') or 'click').strip()
        target = (s.get('target_selector') or s.get('selector') or '').strip()
        assertion = (s.get('assertion_type') or '').strip()
        expected_val = s.get('expected_value')

        # Nhận diện chính xác bước điều hướng sang URL khác:
        if action == 'navigate':
            if target and url:
                abs_target = urljoin(url, target)
                p_target = urlparse(abs_target)
                p_root = urlparse(url)
                if (p_target.netloc and p_target.netloc != p_root.netloc) or \
                   (p_target.path.rstrip('/') != p_root.path.rstrip('/')):
                    on_scanned_page = False
            prev_action = action
            continue

        # Nếu bước trước vừa click/press_key và bước hiện tại kiểm chứng URL đã chuyển sang trang mới -> tính là trang sau
        url_changed_after_click = (
            (action in ('click', 'press_key') or prev_action in ('click', 'press_key'))
            and _url_assertion_implies_navigation(url, assertion, expected_val)
        )
        if prev_action in ('click', 'press_key') and _url_assertion_implies_navigation(url, assertion, expected_val) and action not in ('click', 'press_key'):
            on_scanned_page = False

        if not on_scanned_page:
            next_page_steps += 1
            prev_action = action
            continue

        if target:
            checked_selectors.append(target)
            norm_t = _normalize_selector_token(target)

            # So khớp chuẩn xác selector với tập token thực tế của DOM
            matched = False
            if has_scanned_elements and scanned_tokens and norm_t in scanned_tokens:
                matched = True

            if matched:
                matched_selectors += 1
            else:
                failed_selectors.append(target)

        # Dựa vào thay đổi URL sau bước click / press_key (không phụ thuộc từ khóa riêng của SauceDemo)
        if url_changed_after_click:
            on_scanned_page = False
        prev_action = action

    checked_total = len(checked_selectors)
    # Quy tắc: Nếu không có phần tử quét hoặc có bất kỳ selector nào thất bại -> dom_grounded = False
    if not has_scanned_elements or not scanned_tokens or len(failed_selectors) > 0:
        dom_grounded = False
    else:
        dom_grounded = True

    if not has_scanned_elements or not scanned_tokens:
        cap2_desc = f"Danh sách quét DOM rỗng (0 phần tử trích xuất) -> Trượt Cấp 2 DOM Grounding ({checked_total} selector không kiểm chứng)"
    elif checked_total == 0:
        cap2_desc = f"0/0 selector (chuyển URL), {next_page_steps} bước ở trang sau"
    elif failed_selectors:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét (FAILED: {failed_selectors[0]}), {next_page_steps} bước ở trang sau"
    elif next_page_steps > 0:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét, {next_page_steps} bước ở trang sau (không kiểm Cấp 2)"
    else:
        cap2_desc = f"{matched_selectors}/{checked_total} selector trên trang đã quét, 0 bước ở trang sau"

    # Cấp 3: Assertion validity
    assertion_count = sum(1 for s in steps if (s.get('assertion_type') or '').strip() in _VALID_ASSERTIONS)
    assertion_valid = assertion_count > 0

    # Cấp 4: Dry-run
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

    # Tổng hợp Quality Score (Thang 100)
    score = 0.0
    score += 25.0 if schema_valid else 0.0
    if dom_grounded:
        score += 35.0
    else:
        score += max(5.0, round(20.0 * (matched_selectors / checked_total), 1)) if checked_total else 0.0
    score += 25.0 if assertion_valid else 0.0
    score += 15.0 if dry_run_status == 'PASSED' else 0.0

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
            'failed_selectors': failed_selectors,
            'assertion_count': assertion_count,
            'step_count': step_count,
            'dry_run_duration': dry_run_duration,
            'dry_run_error': dry_run_error,
        },
    }


# ==============================================================================
# 6. ĐỘNG CƠ THỰC THI KIỂM THỬ PLAYWRIGHT HEADLESS (FR-5.1 - FR-5.7)
# ==============================================================================
def _run_case_on_browser(browser, url, tc, creds, run_id=None, cancel_event=None, is_cancelled=None, deadline_ts=None):
    """
    Thực thi một kịch bản E2E đơn lẻ trong Browser Context độc lập.
    Kiểm tra SSRF trước mỗi bước navigate, thay thế an toàn {{username}}/{{password}},
    hỗ trợ tín hiệu hủy từ CSDL (is_cancelled) và giới hạn thời gian (deadline_ts).
    """
    tc_id = tc.get('id')
    tc_name = tc.get('name', 'Kịch bản kiểm thử')
    steps = tc.get('steps', [])
    start_time = time.time()
    case_timeout_seconds = int(getattr(settings, 'TEST_CASE_TIMEOUT_SECONDS', 45))
    case_deadline_ts = start_time + case_timeout_seconds

    context = browser.new_context(viewport={'width': 1280, 'height': 800})
    page = context.new_page()
    _attach_ssrf_route(page)

    tc_status = 'PASSED'
    error_message = ''
    failed_step_number = None
    screenshot_rel_path = ''
    step_logs = []

    u_val = (creds or {}).get('username', '')
    p_val = (creds or {}).get('password', '')

    try:
        if steps:
            for step in steps:
                if (cancel_event and cancel_event.is_set()) or (is_cancelled and is_cancelled()):
                    tc_status = 'ERROR'
                    error_message = 'Phiên chạy đã bị hủy bỏ theo yêu cầu của người dùng (FR-5.7).'
                    break
                if time.time() > case_deadline_ts:
                    tc_status = 'ERROR'
                    error_message = f'Vượt quá thời gian tối đa {case_timeout_seconds}s cho 1 kịch bản (NFR-4).'
                    break
                if deadline_ts and time.time() > deadline_ts:
                    tc_status = 'ERROR'
                    error_message = 'Quá thời gian thực thi phiên kiểm thử (Timeout).'
                    break

                s_order = step.get('step_order', 1)
                action = step.get('action_type', 'click')
                target = step.get('target_selector', '') or ''
                val = step.get('input_value', '') or ''
                assertion = step.get('assertion_type', '') or ''
                expected = step.get('expected_value', '') or ''
                step_desc = step.get('description', '') or action

                # Thay thế biến giữ chỗ an toàn (báo lỗi nếu dự án chưa cấu hình tài khoản test)
                uses_user = '{{username}}' in str(val) or '{{username}}' in str(expected)
                uses_pass = '{{password}}' in str(val) or '{{password}}' in str(expected)
                if (uses_user and not u_val) or (uses_pass and not p_val):
                    raise ValueError("Dự án chưa cấu hình tài khoản test (test_credentials) để thay thế biến {{username}}/{{password}}.")
                if uses_user:
                    val = str(val).replace('{{username}}', u_val)
                    expected = str(expected).replace('{{username}}', u_val)
                if uses_pass:
                    val = str(val).replace('{{password}}', p_val)
                    expected = str(expected).replace('{{password}}', p_val)

                s_start = time.time()
                try:
                    if action == 'navigate':
                        dest_url = target if str(target).startswith('http') else url
                        validate_url_security(dest_url)
                        page.goto(dest_url, timeout=15000, wait_until='domcontentloaded')
                        validate_url_security(page.url)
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

                    # Kiểm tra Assertion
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
                            use_body = action in ('click', 'press_key', 'navigate', 'fill') or not target or str(target).startswith('http')
                            actual_txt = page.inner_text('body').strip() if use_body else page.inner_text(target).strip()
                            if expected.strip() not in actual_txt:
                                raise AssertionError(f"Không tìm thấy đoạn text '{expected}' trong {'body' if use_body else target}")
                        elif assertion == 'assert_value_equals':
                            page.wait_for_selector(target, timeout=5000)
                            actual_val = page.input_value(target)
                            if actual_val != expected:
                                raise AssertionError(f"Giá trị ô nhập không khớp: kỳ vọng '{expected}', thực tế '{actual_val}'")
                        elif assertion == 'assert_visible':
                            check_sel = 'body' if (action == 'navigate' or not target or str(target).startswith('http')) else target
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
                        fname = f"defect_run{run_id or 0}_tc{tc_id or 0}_step{s_order}_{uuid.uuid4().hex[:12]}.png"
                        page.screenshot(path=str(media_dir / fname))
                        screenshot_rel_path = f"screenshots/{fname}"
                    except Exception:
                        pass
                    break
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
        'step_count': len(steps),
    }


def execute_test_cases(url, test_cases, credentials=None, run_id=None, cancel_event=None, on_case_done=None, is_cancelled=None, deadline_ts=None):
    """
    Thực thi danh sách test case trên trang web mục tiêu bằng Playwright Python:
    - Kiểm tra an toàn SSRF trên URL đích.
    - Hỗ trợ hủy phiên giữa chừng qua CSDL (is_cancelled) / cancel_event (FR-5.7) và timeout (deadline_ts).
    """
    validate_url_security(url)
    results = []
    creds = credentials or {'username': '', 'password': ''}

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        try:
            for tc in test_cases:
                if (cancel_event and cancel_event.is_set()) or (is_cancelled and is_cancelled()):
                    break
                if deadline_ts and time.time() > deadline_ts:
                    break
                res = _run_case_on_browser(
                    browser, url, tc, creds, run_id=run_id,
                    cancel_event=cancel_event, is_cancelled=is_cancelled, deadline_ts=deadline_ts
                )
                results.append(res)
                if on_case_done:
                    on_case_done(res)
        finally:
            browser.close()

    return results
