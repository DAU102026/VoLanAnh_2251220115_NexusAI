"""
Django settings for nexus_ai project.
Cấu hình tuân thủ chuẩn SRS & HLD NexusAI v2.4 (ThreadPoolExecutor DB-Backed, Fernet AES-256, SSRF Guard).
"""

from pathlib import Path
from urllib.parse import urlparse, unquote, parse_qs
import os
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
load_dotenv(Path(__file__).resolve().parents[1] / '.env')

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parents[2]

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-nexusai-development-key-2026')
FERNET_KEY = os.getenv('FERNET_KEY', '').strip()

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'False').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = [h.strip() for h in os.getenv(
    'ALLOWED_HOSTS',
    'localhost,127.0.0.1,nexusai-ecof.onrender.com,.onrender.com'
).split(',') if h.strip()]

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.getenv(
        'CSRF_TRUSTED_ORIGINS',
        'https://nexusai-ecof.onrender.com,https://*.onrender.com'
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
# Yêu cầu CSDL bền vững (MySQL 8.0 / Aiven Cloud / TiDB Cloud Starter hoặc PostgreSQL qua DATABASE_URL).
# KHÔNG tự động chuyển sang SQLite khi MySQL/PostgreSQL lỗi kết nối.

def _resolve_ca_bundle(explicit_ca=''):
    """Tìm đường dẫn CA bundle hợp lệ (tường minh -> Linux/macOS -> certifi) cho TLS cloud MySQL/TiDB."""
    ca = (explicit_ca or os.getenv('DB_SSL_CA', '')).strip()
    if ca:
        return ca
    for candidate in (
        '/etc/ssl/certs/ca-certificates.crt',
        '/etc/pki/tls/certs/ca-bundle.crt',
        '/etc/ssl/cert.pem',
    ):
        if os.path.exists(candidate):
            return candidate
    try:
        import certifi
        return certifi.where()
    except ImportError:
        return ''


def _build_mysql_options(host, ssl_mode='', ssl_ca=''):
    """Tạo OPTIONS chuẩn MySQL 8.0 / Aiven / TiDB Cloud Starter (TLS + CA bundle)."""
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
    _db_name = _parsed_db.path.lstrip('/') or ('test' if 'tidbcloud.com' in (_parsed_db.hostname or '').lower() else 'nexus_ai')
    _db_user = unquote(_parsed_db.username or '')
    _db_pass = unquote(_parsed_db.password or '')
    _db_host = _parsed_db.hostname or 'localhost'
    _db_port = str(_parsed_db.port or '')

    if _scheme in ('postgres', 'postgresql', 'pgsql'):
        _pg_options = {}
        if _db_host not in ('localhost', '127.0.0.1'):
            _pg_options['sslmode'] = os.getenv('DB_SSLMODE', 'require')
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': _db_name,
                'USER': _db_user,
                'PASSWORD': _db_pass,
                'HOST': _db_host,
                'PORT': _db_port or '5432',
                'CONN_MAX_AGE': 600,
                'OPTIONS': _pg_options,
            }
        }
    elif _scheme in ('mysql', 'mysql2', 'tidb'):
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
        raise ValueError(f"DATABASE_URL scheme không được hỗ trợ cho môi trường bền vững: {_scheme}")
else:
    _db_engine = os.getenv('DB_ENGINE', 'mysql').strip().lower()
    if _db_engine in ('postgresql', 'postgres', 'pgsql'):
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': os.getenv('DB_NAME', 'nexus_ai'),
                'USER': os.getenv('DB_USER', 'postgres'),
                'PASSWORD': os.getenv('DB_PASSWORD', ''),
                'HOST': os.getenv('DB_HOST', '127.0.0.1'),
                'PORT': os.getenv('DB_PORT', '5432'),
                'CONN_MAX_AGE': 600,
            }
        }
    elif _db_engine in ('sqlite', 'sqlite3'):
        # Chỉ dùng khi cấu hình tường minh DB_ENGINE=sqlite (ví dụ chạy unit test offline)
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'db.sqlite3',
            }
        }
    else:
        # Mặc định dùng MySQL 8.0 / TiDB Cloud Starter - báo lỗi trực tiếp nếu CSDL không khả dụng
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
TIME_ZONE = 'UTC'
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
        'gemini-3.5-flash-lite,gemini-2.5-flash-lite,gemini-2.5-flash,gemini-2.0-flash'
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
AI_JOB_TIMEOUT_SECONDS = int(os.getenv('AI_JOB_TIMEOUT_SECONDS', '180'))
