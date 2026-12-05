"""
Django settings for nexus_ai project.
Cấu hình tuân thủ chuẩn SRS & HLD NexusAI v2.4 (ThreadPoolExecutor DB-Backed, Fernet AES-256, SSRF Guard).
"""

from pathlib import Path
from urllib.parse import urlparse, unquote, parse_qs
import os
import sys
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
load_dotenv(Path(__file__).resolve().parents[1] / '.env')

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parents[2]

# Render không lưu ~/.cache giữa build và runtime: tự trỏ Playwright vào thư mục trong dự án nếu tồn tại
_project_pw_browsers = BASE_DIR / '.playwright-browsers'
if not os.getenv('PLAYWRIGHT_BROWSERS_PATH') and _project_pw_browsers.exists():
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = str(_project_pw_browsers)

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-nexusai-development-key-2026').strip()
FERNET_KEY = os.getenv('FERNET_KEY', '').strip()

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'False').lower() in ('true', '1', 'yes')


def validate_production_secrets(debug_flag, secret_key_val):
    """Bắt buộc cấu hình SECRET_KEY riêng khi DEBUG=False để bảo vệ session và khóa dẫn xuất."""
    if not debug_flag and (not secret_key_val or secret_key_val.startswith('django-insecure-')):
        raise ImproperlyConfigured(
            "SECRET_KEY bắt buộc phải được cấu hình qua biến môi trường khi DEBUG=False (không được dùng khóa mặc định)."
        )


_cli_cmd = sys.argv[1] if len(sys.argv) > 1 else ''
_skip_secret_check = (_cli_cmd in ('collectstatic', 'makemigrations') or 'test' in sys.argv)
if not _skip_secret_check:
    validate_production_secrets(DEBUG, SECRET_KEY)

ALLOWED_HOSTS = [h.strip() for h in os.getenv(
    'ALLOWED_HOSTS',
    'localhost,127.0.0.1,volananh-2251220115-nexusai.onrender.com,.onrender.com'
).split(',') if h.strip()]

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.getenv(
        'CSRF_TRUSTED_ORIGINS',
        'https://volananh-2251220115-nexusai.onrender.com,https://*.onrender.com'
    ).split(',') if o.strip()
]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core.apps.CoreConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'nexus_ai.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'frontend' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'nexus_ai.wsgi.application'


# Database
# Yêu cầu CSDL bền vững duy nhất: TiDB Cloud Starter (tương thích MySQL 8.0, TLS VERIFY_IDENTITY).

def _ensure_ascii_ca_path(ca_path):
    """Trên Windows, libmariadb/OpenSSL không mở được đường dẫn có dấu tiếng Việt (vd: D:\\ĐATN\\...).
    Nếu đường dẫn chứa ký tự non-ASCII, sao chép sang thư mục tạm thuần ASCII để TLS hoạt động ổn định."""
    if not ca_path or not os.path.exists(ca_path):
        return ca_path
    try:
        ca_path.encode('ascii')
        return ca_path
    except UnicodeEncodeError:
        import shutil
        import tempfile
        ascii_target = os.path.join(tempfile.gettempdir(), 'nexusai_cacert.pem')
        try:
            if not os.path.exists(ascii_target) or os.path.getsize(ascii_target) != os.path.getsize(ca_path):
                shutil.copyfile(ca_path, ascii_target)
            return ascii_target
        except OSError:
            return ca_path


def _resolve_ca_bundle(explicit_ca=''):
    """Tìm đường dẫn CA bundle hợp lệ (tường minh -> Linux/macOS -> certifi) cho TLS TiDB Cloud."""
    ca = (explicit_ca or os.getenv('DB_SSL_CA', '')).strip()
    if ca:
        return _ensure_ascii_ca_path(ca)
    for candidate in (
        '/etc/ssl/certs/ca-certificates.crt',
        '/etc/pki/tls/certs/ca-bundle.crt',
        '/etc/ssl/cert.pem',
    ):
        if os.path.exists(candidate):
            return candidate
    try:
        import certifi
        return _ensure_ascii_ca_path(certifi.where())
    except ImportError:
        return ''


def _build_mysql_options(host, ssl_mode='', ssl_ca=''):
    """Tạo OPTIONS chuẩn TiDB Cloud Starter (tương thích MySQL 8.0, TLS + CA bundle)."""
    opts = {'charset': 'utf8mb4'}
    clean_host = (host or '').strip().lower()
    is_tidb = 'tidbcloud.com' in clean_host
    mode = (ssl_mode or os.getenv('DB_SSL_MODE', '')).strip().upper()
    if mode == 'DISABLED':
        return opts
    if mode:
        opts['ssl_mode'] = mode
    elif is_tidb:
        opts['ssl_mode'] = 'VERIFY_IDENTITY'
    elif clean_host not in ('localhost', '127.0.0.1', 'db', '') and os.getenv('DB_SSL', 'true').lower() in ('true', '1', 'yes'):
        opts['ssl_mode'] = 'REQUIRED'

    explicit_ca = (ssl_ca or os.getenv('DB_SSL_CA', '')).strip()
    if explicit_ca or is_tidb or opts.get('ssl_mode') in ('VERIFY_CA', 'VERIFY_IDENTITY'):
        resolved_ca = _resolve_ca_bundle(explicit_ca)
        if resolved_ca:
            opts['ssl'] = {'ca': resolved_ca}
    return opts


_database_url = os.getenv('DATABASE_URL', '').strip()
if _database_url:
    _parsed_db = urlparse(_database_url)
    _scheme = (_parsed_db.scheme or '').lower()
    _db_host = _parsed_db.hostname or 'localhost'
    _db_name = _parsed_db.path.lstrip('/') or ('test' if 'tidbcloud.com' in _db_host.lower() else 'nexus_ai')
    _db_user = unquote(_parsed_db.username or '')
    _db_pass = unquote(_parsed_db.password or '')
    _db_port = str(_parsed_db.port or '')

    if _scheme in ('mysql', 'mysql2', 'tidb'):
        _qs = parse_qs(_parsed_db.query or '')
        _ssl_mode = (_qs.get('ssl-mode') or _qs.get('ssl_mode') or [''])[0]
        _ssl_ca = (_qs.get('ssl-ca') or _qs.get('ssl_ca') or _qs.get('ca') or [''])[0]
        _default_port = '4000' if (_scheme == 'tidb' or 'tidbcloud.com' in _db_host.lower()) else '3306'
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': _db_name,
                'USER': _db_user,
                'PASSWORD': _db_pass,
                'HOST': _db_host,
                'PORT': _db_port or _default_port,
                'CONN_MAX_AGE': 600,
                'OPTIONS': _build_mysql_options(_db_host, ssl_mode=_ssl_mode, ssl_ca=_ssl_ca),
            }
        }
    else:
        raise ValueError(f"DATABASE_URL chỉ hỗ trợ chuẩn TiDB / MySQL (mysql:// hoặc tidb://), không hỗ trợ: {_scheme}")
else:
    _host = os.getenv('DB_HOST', '127.0.0.1')
    _default_port = '4000' if 'tidbcloud.com' in _host.lower() else '3306'
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.getenv('DB_NAME', 'nexus_ai'),
            'USER': os.getenv('DB_USER', 'root'),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': _host,
            'PORT': os.getenv('DB_PORT', _default_port),
            'CONN_MAX_AGE': 600,
            'OPTIONS': _build_mysql_options(_host),
        }
    }


# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Ho_Chi_Minh'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'frontend' / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
WHITENOISE_USE_FINDERS = True

# Phục vụ static files qua WhiteNoise khi DEBUG=False
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# Media files (Screenshots and test artifacts)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'frontend' / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/auth/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/auth/'

# Gemini AI Engine Configuration (Primary + Ordered Fallback Models)
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite').strip() or 'gemini-3.5-flash-lite'
GEMINI_FALLBACK_MODELS = [
    m.strip() for m in os.getenv(
        'GEMINI_FALLBACK_MODELS',
        'gemini-3.5-flash-lite,gemini-flash-lite-latest,gemini-3.8-flash,gemini-3.5-flash'
    ).split(',') if m.strip()
]

# SSRF Protection: Danh sách Whitelist máy chủ nội bộ an toàn
# Mặc định chỉ cho phép hostname nghiệp vụ đã được phê duyệt, TUYỆT ĐỐI KHÔNG có localhost/127.0.0.1
SSRF_ALLOWED_HOSTS = [h.strip() for h in os.getenv(
    'SSRF_ALLOWED_HOSTS',
    'web-demo-app.internal'
).split(',') if h.strip()]

# Background ThreadPoolExecutor & Concurrency/Timeout Configuration (DB-Backed State)
MAX_CONCURRENT_TEST_RUNS = int(os.getenv('MAX_CONCURRENT_TEST_RUNS', '4'))
MAX_CONCURRENT_AI_JOBS = int(os.getenv('MAX_CONCURRENT_AI_JOBS', '2'))
TEST_RUN_TIMEOUT_SECONDS = int(os.getenv('TEST_RUN_TIMEOUT_SECONDS', '300'))
TEST_CASE_TIMEOUT_SECONDS = int(os.getenv('TEST_CASE_TIMEOUT_SECONDS', '45'))
AI_JOB_TIMEOUT_SECONDS = int(os.getenv('AI_JOB_TIMEOUT_SECONDS', '180'))
