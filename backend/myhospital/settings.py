from datetime import timedelta
from pathlib import Path

import dj_database_url
from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = config("DEBUG", default=False, cast=bool)
SECRET_KEY = config("SECRET_KEY", default="dev-only-insecure-key" if DEBUG else None)
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set when DEBUG is off")

ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "drf_spectacular",
    "drf_spectacular_sidecar",  # Swagger UI / ReDoc files served by us, not a CDN
    "accounts",
    "departments",
    "doctors",
    "appointments",
    "consultations",
    "billing",
    "labreports",
    "analytics",
    "audit",
    "demo",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "myhospital.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "myhospital.wsgi.application"

# Database: PostgreSQL everywhere, configured by DATABASE_URL.
# e.g. postgres://hms:hms@localhost:5432/hms
DATABASES = {
    "default": dj_database_url.parse(
        config("DATABASE_URL"),
        conn_max_age=600,
        ssl_require=config("DATABASE_SSL", default=False, cast=bool),
    )
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# REST framework + JWT
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        # JWT, plus the limits on demo accounts (demo/guard.py).
        "demo.guard.DemoAwareJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "myhospital.pagination.OptionalPageNumberPagination",
    "EXCEPTION_HANDLER": "myhospital.exceptions.api_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Applied only to views that set `throttle_scope` (the sign-in endpoints).
    "DEFAULT_THROTTLE_CLASSES": [
        "myhospital.throttling.IPRateThrottle",
        "myhospital.throttling.EmailRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "login": config("THROTTLE_LOGIN", default="30/min"),
        "login_email": config("THROTTLE_LOGIN_EMAIL", default="10/hour"),
        "otp": config("THROTTLE_OTP", default="30/min"),
        "otp_email": config("THROTTLE_OTP_EMAIL", default="15/hour"),
        "register": config("THROTTLE_REGISTER", default="20/hour"),
        "register_email": config("THROTTLE_REGISTER_EMAIL", default="5/hour"),
        "password": config("THROTTLE_PASSWORD", default="10/hour"),
        "password_email": config("THROTTLE_PASSWORD_EMAIL", default="5/hour"),
        "demo": config("THROTTLE_DEMO", default="20/min"),
    },
    # Number of trusted proxies in front of the app, for reading the client IP.
    "NUM_PROXIES": config("NUM_PROXIES", default=None, cast=lambda v: None if v in (None, "") else int(v)),
}

# Rate-limit counters live in the database, so every server worker shares them.
# The table is created by a migration (audit 0002).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "hms_cache",
    }
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=config("JWT_ACCESS_MINUTES", default=15, cast=int)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=config("JWT_REFRESH_DAYS", default=7, cast=int)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": False,
}

# CORS / CSRF
CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS", default="http://localhost:5173,http://127.0.0.1:5173", cast=Csv()
)
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())

# Email (OTP via Brevo API). Without BREVO_API_KEY and with DEBUG on,
# OTP codes are printed to the server console instead.
BREVO_API_KEY = config("BREVO_API_KEY", default="")
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-reply@hopewell.local")
OTP_EXPIRY_MINUTES = config("OTP_EXPIRY_MINUTES", default=5, cast=int)

# Public live demo: one-click demo sign-in for each role on the login page, with demo
# data rebuilt once a day. Set DEMO_MODE=False to turn it off.
DEMO_MODE = config("DEMO_MODE", default=True, cast=bool)

# Appointment reminders are sent by POST /api/internal/send-reminders/ with the
# header X-Cron-Secret set to this value (see .github/workflows/reminders.yml).
# Leave empty to turn the endpoint off; `manage.py send_reminders` always works.
CRON_SECRET = config("CRON_SECRET", default="")
# Used for links in emails. Defaults to the first allowed frontend origin.
FRONTEND_URL = config("FRONTEND_URL", default=(CORS_ALLOWED_ORIGINS or ["http://localhost:5173"])[0]).rstrip("/")

# Shown on prescription PDFs and emails.
HOSPITAL_NAME = config("HOSPITAL_NAME", default="Hopewell Hospital")
HOSPITAL_ADDRESS = config("HOSPITAL_ADDRESS", default="123 Hopewell Street, Bhopal")
HOSPITAL_PHONE = config("HOSPITAL_PHONE", default="+91 98765 43210")

# Production security
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}


# API documentation: /api/docs/ (Swagger UI), /api/redoc/, /api/schema/ (OpenAPI 3).
SPECTACULAR_SETTINGS = {
    "TITLE": "Hopewell HMS API",
    "DESCRIPTION": (
        "REST API of the Hopewell Hospital Management System.\n\n"
        "**Signing in:** POST `/api/auth/login/` with email and password, then "
        "POST `/api/auth/verify-otp/` with the emailed OTP. That returns an `access` token: "
        "click **Authorize** and paste it. For a quick look, POST `/api/demo/login/` with "
        '`{"role": "admin"}` (or doctor, reception, patient) returns a token with no OTP.'
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/",
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "AppointmentStatusEnum": "appointments.models.Appointment.Status",
        "InvoiceStatusEnum": "billing.models.Invoice.Status",
        "UserRoleEnum": "accounts.models.User.Role",
    },
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
    "SWAGGER_UI_SETTINGS": {"persistAuthorization": True, "displayRequestDuration": True},
}
