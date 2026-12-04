import os
from datetime import timedelta
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEVELOPMENT = os.environ.get("FLINT_ACCOUNT_DEV") == "1"
DEBUG = False
PREFIX = "/tools/flint-remote/account/"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"] if DEVELOPMENT else os.environ.get("FLINT_ACCOUNT_HOST", "").split(",")
if not DEVELOPMENT and (not all(ALLOWED_HOSTS) or "*" in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Explicit production host required")
secret_path = os.environ.get("FLINT_ACCOUNT_SECRET_FILE")
if DEVELOPMENT:
    SECRET_KEY = "test-only-not-a-production-secret-flint"
else:
    if not secret_path:
        raise ImproperlyConfigured("Secret file required")
    SECRET_KEY = Path(secret_path).read_text().strip()
    if len(SECRET_KEY) < 50:
        raise ImproperlyConfigured("Secret too short")
    if not os.environ.get("FLINT_ACCOUNT_DB"):
        raise ImproperlyConfigured("Dedicated account database path required")

ROOT_URLCONF = "account_service.urls"
WSGI_APPLICATION = "account_service.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "axes", "account_service",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
    "account_service.middleware.AccountHeaders",
]
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]
AXES_CLIENT_IP_CALLABLE = "account_service.middleware.client_ip"
AXES_HANDLER = "axes.handlers.database.AxesDatabaseHandler"
AXES_RESET_ON_SUCCESS = True
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
AXES_ENABLE_ACCESS_FAILURE_LOG = False
AXES_DISABLE_ACCESS_LOG = True
AXES_SENSITIVE_PARAMETERS = ["username", "password", "password1", "password2", "invite"]
AXES_VERBOSE = False

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "account_service" / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request", "django.contrib.auth.context_processors.auth"]},
}]
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": os.environ.get("FLINT_ACCOUNT_DB", str(BASE_DIR / ".runtime" / "account-py" / "development.sqlite3")),
    "OPTIONS": {"timeout": 20},
}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "UTC"
USE_TZ = True
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "inventory"
LOGOUT_REDIRECT_URL = "login"
SESSION_COOKIE_NAME = "flint_remote_account_session"
CSRF_COOKIE_NAME = "flint_remote_account_csrf"
SESSION_COOKIE_PATH = PREFIX
CSRF_COOKIE_PATH = PREFIX
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEVELOPMENT
CSRF_COOKIE_SECURE = not DEVELOPMENT
SECURE_SSL_REDIRECT = not DEVELOPMENT
if not DEVELOPMENT:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 0  # shared host; HSTS belongs to the existing TLS frontend
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384
DATA_UPLOAD_MAX_NUMBER_FIELDS = 16
