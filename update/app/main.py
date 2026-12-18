import logging, secrets
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from app.core.config import settings, validate_settings
from app.core.database import Base, engine
from app.core.local_migrations import ensure_local_schema
from app.models import *  # noqa: F401,F403 - registers all ORM metadata
from app.api.routes import api

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("cliche_control")
validate_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    if settings.auto_create_schema:
        backup_path = ensure_local_schema(engine, Base.metadata, Path.cwd() / "backups")
        if backup_path:
            logger.info("Esquema SQLite atualizado após backup validado em %s", backup_path)
        logger.info("Schema criado/verificado para ambiente %s", settings.environment)
    yield

app = FastAPI(title=settings.app_name, version="4.8.1", docs_url="/api/docs" if settings.environment != "production" else None, redoc_url=None, lifespan=lifespan)
app.include_router(api)
static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")

@app.middleware("http")
async def security_middleware(request: Request, call_next):
    method = request.method.upper()
    if method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path != "/api/auth/login" and request.cookies.get("ccn_session"):
        cookie = request.cookies.get("ccn_csrf")
        header = request.headers.get("x-csrf-token")
        if not cookie or not header or not secrets.compare_digest(cookie, header):
            return JSONResponse({"detail": "Validação de segurança da sessão falhou. Atualize a página e tente novamente."}, status_code=403)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
    response.headers.setdefault("Cache-Control", "no-store" if request.url.path.startswith("/api") else "no-cache")
    if settings.environment == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

@app.get("/health/live")
def liveness():
    return {"status": "ok", "service": "cliche-control", "version": "4.8.1"}

@app.get("/health/ready")
def readiness():
    try:
        with engine.connect() as conn: conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "available"}
    except Exception:
        logger.exception("Readiness check falhou")
        return JSONResponse({"status": "not_ready", "database": "unavailable"}, status_code=503)

@app.get("/", response_class=HTMLResponse)
def index():
    return (static_path / "index.html").read_text(encoding="utf-8")
