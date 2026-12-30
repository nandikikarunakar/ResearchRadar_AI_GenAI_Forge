import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
MODE = os.getenv("APP_ENV", "local")
if MODE not in ("local", "production"):
    raise RuntimeError("APP_ENV must be local or production")
HOSTED = MODE == "production"
PUBLIC = (os.getenv("PUBLIC_ORIGIN") or os.getenv("RENDER_EXTERNAL_URL", "")).rstrip(
    "/"
)
CODE = os.getenv("REGISTRATION_CODE", "").strip()
DAILY = int(os.getenv("AI_DAILY_LIMIT", "30"))
SITE = int(os.getenv("AI_SITE_LIMIT", "300"))
DATABASE = (
    os.getenv("DATABASE_URL")
    or "sqlite:///" + (ROOT / "researchradar.sqlite3").as_posix()
)
if DATABASE.startswith(("postgres://", "postgresql://")):
    DATABASE = "postgresql+psycopg://" + DATABASE.split("://", 1)[1]
if HOSTED:
    url = urlsplit(PUBLIC)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.path
        or url.query
        or url.fragment
        or url.username
    ):
        raise RuntimeError("Set PUBLIC_ORIGIN to the site's HTTPS origin.")
    if not DATABASE.startswith("postgresql+psycopg://"):
        raise RuntimeError("Hosted mode requires a PostgreSQL DATABASE_URL.")
    if len(CODE) < 20:
        raise RuntimeError("Use a private REGISTRATION_CODE of at least 20 characters.")
if min(DAILY, SITE) < 1:
    raise RuntimeError("AI limits must be positive.")
ORIGINS = (
    [PUBLIC]
    if HOSTED
    else [
        v.strip()
        for v in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
        ).split(",")
        if v.strip()
    ]
)
COOKIE = "__Host-rr" if HOSTED else "rr_session"
