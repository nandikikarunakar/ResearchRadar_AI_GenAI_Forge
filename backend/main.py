import logging
import os
import time
from contextlib import asynccontextmanager

import settings
from database import engine, migrate
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from routes import accounts, ai, research
from security import budget, limited
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_app):
    migrate()
    yield
    engine.dispose()


app = FastAPI(
    title="ResearchRadar AI",
    version="2.2",
    lifespan=lifespan,
    docs_url=None if settings.HOSTED else "/docs",
    redoc_url=None,
    openapi_url=None if settings.HOSTED else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-ResearchRadar"],
    allow_credentials=True,
)
if not settings.HOSTED:
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )


def error(code, msg):
    return JSONResponse(
        {"detail": msg}, status_code=code, headers={"Cache-Control": "no-store"}
    )


@app.exception_handler(RequestValidationError)
async def invalid(_request, exc):
    # FastAPI's default error response can echo submitted credentials.
    field = exc.errors()[0]["loc"][-1]
    return error(
        422,
        {
            "username": "Use 3–32 letters, digits or underscores.",
            "password": "Use a password with 12–128 characters.",
            "recovery": "Enter your recovery code.",
        }.get(field, "Check your request and try again."),
    )


@app.exception_handler(SQLAlchemyError)
async def db_failed(_request, exc):
    log.error("database_error type=%s", type(exc).__name__)
    return error(503, "Storage is temporarily unavailable. Try again shortly.")


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    started = time.monotonic()
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin not in settings.ORIGINS:
            return error(403, "This origin is not allowed.")
        if (
            request.headers.get("x-researchradar") != "1"
            or request.headers.get("content-type", "").split(";")[0]
            != "application/json"
        ):
            return error(403, "Use the ResearchRadar app to submit changes.")
        length = request.headers.get("content-length", "")
        if (
            not length.isascii()
            or not length.isdigit()
            or len(length) > 7
            or int(length) > 196608
        ):
            return error(413, "Request is too large or missing its size.")
    if path.startswith("/api/") and path not in ("/api/health", "/api/ready"):
        ip = request.client.host if request.client else "unknown"
        group, limit = (
            ("login", 12)
            if path.startswith("/api/auth/") and request.method == "POST"
            else ("ai", 12)
            if path.startswith("/api/ai/")
            else ("browse", 120)
        )
        if limited(ip, group, limit):
            return error(429, "Too many requests. Wait a minute and try again.")
    response = await call_next(request)
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        if path not in ("/api/health", "/api/ready"):
            route = getattr(request.scope.get("route"), "path", "unknown")
            log.info(
                "api route=%s status=%d ms=%d",
                route,
                response.status_code,
                1000 * (time.monotonic() - started),
            )
    elif path.startswith("/assets/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        response.headers["Cache-Control"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["X-Frame-Options"] = "DENY"
    if settings.HOSTED:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
    return response


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": "2.2",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.get("/api/ready")
def ready():
    with engine.connect() as db:
        db.execute(text("SELECT 1 FROM accounts LIMIT 1"))
    return {"status": "ready"}


app.include_router(accounts.router, prefix="/api", tags=["Account"])
app.include_router(research.router, prefix="/api/research", tags=["Research"])
app.include_router(
    ai.router, prefix="/api/ai", tags=["AI"], dependencies=[Depends(budget)]
)
dist = settings.ROOT.parent / "frontend" / "dist"
if (dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
elif settings.HOSTED:
    raise RuntimeError("Build the frontend before running the production server.")
