import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def _flag(name, default=False):
    value = os.environ.get(name, "").strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on"}


_SITE_URL = os.environ.get("SITE_URL", "").strip().rstrip("/")
_SECURE_COOKIES = _flag("SESSION_COOKIE_SECURE", default=_SITE_URL.startswith("https://"))


class Config:
    # No fallback here on purpose: create_app() refuses to start without a key outside development.
    SECRET_KEY = os.environ.get("SECRET_KEY", "").strip() or None
    # Relative SQLite paths are stored in the instance/ folder by Flask-SQLAlchemy.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or "sqlite:///fintrack.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "").strip()
    # Cache news for 30 minutes to avoid hitting API rate limits
    NEWS_CACHE_MINUTES = 30

    # Public origin for canonical links, sitemap.xml and share previews, e.g. https://fintrack.example.com
    SITE_URL = _SITE_URL
    TRUST_PROXY = _flag("TRUST_PROXY")

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _SECURE_COOKIES
    REMEMBER_COOKIE_DURATION = timedelta(days=30)  # matches "Remember me for 30 days" on the login page
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = _SECURE_COOKIES
    WTF_CSRF_TIME_LIMIT = None  # tokens last as long as the session, so long-open pages still submit

    DEBUG = False
    TESTING = False


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    pass


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "testing-only-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    NEWS_API_KEY = ""
    SITE_URL = ""
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': ProductionConfig,
}
