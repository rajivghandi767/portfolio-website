# ruff: noqa: F403, F405, E402
from .base import *
import os
from urllib.parse import urlparse
from config.utils import is_service_available
# ============================================================================
# DEVELOPMENT SETTINGS
# ============================================================================

DEBUG = os.getenv("DJANGO_DEBUG", "True") == "True"
SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY", "django-insecure-local-testing-key-portfolio"
)

# Disable response caching by default in local dev (set CACHE_TTL=900 to simulate prod Redis caching)
CACHE_TTL = int(os.getenv("CACHE_TTL", "0"))

ALLOWED_HOSTS = os.getenv(
    "ALLOWED_HOSTS", "localhost,127.0.0.1,portfolio-backend"
).split(",")

# ============================================================================
# DEVELOPMENT-SPECIFIC APPS AND MIDDLEWARE
# ============================================================================
if "corsheaders" not in INSTALLED_APPS:
    INSTALLED_APPS += ["corsheaders"]

if "corsheaders.middleware.CorsMiddleware" not in MIDDLEWARE:
    MIDDLEWARE.insert(1, "corsheaders.middleware.CorsMiddleware")

# ============================================================================
# CORS & CSRF SETTINGS
# ============================================================================
CORS_ALLOWED_ORIGINS = os.getenv(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

CORS_ALLOW_CREDENTIALS = True
CORS_EXPOSE_HEADERS = ["Content-Disposition"]

CSRF_TRUSTED_ORIGINS = os.getenv(
    "CSRF_TRUSTED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

# ============================================================================
# LOCAL COOKIE SECURITY
# ============================================================================
# Disable HTTPS requirement for cookies locally
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False

# Allow cookies to be sent across different localhost ports
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"

# Ensure the CSRF cookie is accessible to the frontend JavaScript
CSRF_COOKIE_HTTPONLY = False

# ============================================================================
# DYNAMIC CONNECTION TESTER
# ============================================================================


# ============================================================================
# DATABASE FALLBACK LOGIC
# ============================================================================
POSTGRES_HOST = os.getenv("POSTGRES_HOST")
POSTGRES_PORT = os.getenv("POSTGRES_PORT")

if is_service_available(POSTGRES_HOST, POSTGRES_PORT):
    print(f"✅ Connected to Postgres at {POSTGRES_HOST}:{POSTGRES_PORT}")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("POSTGRES_DB"),
            "USER": os.getenv("POSTGRES_USER"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD"),
            "HOST": POSTGRES_HOST,
            "PORT": POSTGRES_PORT,
        }
    }
else:
    print("⚠️ Postgres unreachable. Falling back to SQLite.")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",  # type: ignore[dict-item]
        }
    }

# ============================================================================
# CACHING FALLBACK LOGIC
# ============================================================================
REDIS_URL = os.getenv("REDIS_URL")
redis_host: str | None = None
redis_port: int | None = None

if REDIS_URL:
    try:
        parsed_url = urlparse(REDIS_URL)
        redis_host = parsed_url.hostname
        redis_port = parsed_url.port or 6379
    except ValueError:
        pass

if is_service_available(redis_host, redis_port):
    print(f"✅ Connected to Redis at {redis_host}:{redis_port}")
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
    SESSION_ENGINE = "django.contrib.sessions.backends.cache"
else:
    print("⚠️ Redis unreachable. Falling back to LocMemCache.")
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "local-dev-cache",
        }
    }

# ============================================================================
# STATIC & MEDIA FILES FOR DEVELOPMENT
# ============================================================================
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "mediafiles"


# ============================================================================
# DEVELOPMENT LOGGING
# ============================================================================
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "contacts": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": False,
        },
        "django.db.backends": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# ============================================================================
# REST FRAMEWORK DEVELOPMENT SETTINGS
# ============================================================================
REST_FRAMEWORK.update(
    {
        "DEFAULT_RENDERER_CLASSES": [
            "rest_framework.renderers.JSONRenderer",
            "rest_framework.renderers.BrowsableAPIRenderer",
        ],
        "DEFAULT_THROTTLE_CLASSES": [],
    }
)

# ============================================================================
# DISCORD WEBHOOK
# ============================================================================
DISCORD_WEBHOOK_URL = None
