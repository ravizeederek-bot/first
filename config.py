import os


def _normalize_db_url(url):
    # Some hosts (Render/Railway/Heroku-style) hand out "postgres://" but
    # SQLAlchemy's modern driver needs "postgresql://".
    if url and url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.environ.get("DATABASE_URL", "sqlite:///seo_qa.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

    # Comma-separated "email:password" pairs, e.g. "amy@agency.com:pw1,ben@agency.com:pw2"
    TEAM_USERS = os.environ.get("TEAM_USERS", "")

    CRAWL_MAX_PAGES = int(os.environ.get("CRAWL_MAX_PAGES", "20"))
    CRAWL_STALE_DAYS = int(os.environ.get("CRAWL_STALE_DAYS", "7"))
