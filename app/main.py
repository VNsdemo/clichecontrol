import logging, secrets
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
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

def _application_version() -> str:
    """Read the release version from the package root; keep one source of truth."""
    version_file = Path(__file__).resolve().parents[1] / "VERSION.txt"
    try:
        value = version_file.read_text(encoding="utf-8").strip()
        return value or "0.0.0"
    except OSError:
        return "0.0.0"


APP_VERSION = _application_version()
APP_TITLE = (
    f"Clichê Control {APP_VERSION}"
    if settings.app_name.strip().lower().startswith("clichê control")
    else settings.app_name
)
app = FastAPI(title=APP_TITLE, version=APP_VERSION, docs_url="/api/docs" if settings.environment != "production" else None, redoc_url=None, lifespan=lifespan)
app.include_router(api)
static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")
# Piloto React: publicado em rota paralela; a SPA estavel continua em "/".
react_pilot_path = static_path / "react-pilot"
react_pilot_path.mkdir(parents=True, exist_ok=True)
# O Vite gera URLs /react-pilot-assets/assets/<arquivo>; montar a raiz do
# build evita duplicar o segmento assets no caminho fisico.
app.mount("/react-pilot-assets", StaticFiles(directory=react_pilot_path), name="react-pilot-assets")

@app.get("/react-pilot", response_class=HTMLResponse)
@app.get("/react-pilot/", response_class=HTMLResponse, include_in_schema=False)
def react_pilot():
    index_file = react_pilot_path / "index.html"
    if not index_file.is_file():
        return HTMLResponse(
            "<!doctype html><html lang=\"pt-BR\"><meta charset=\"utf-8\"><title>Piloto React ainda nao compilado</title>"
            "<body style=\"font:16px system-ui;padding:32px;background:#111923;color:#e8ecf3\">"
            "<h1>Piloto React ainda nao compilado</h1>"
            "<p>A interface estavel continua disponivel na <a href=\"/\" style=\"color:#ffb020\">pagina principal</a>.</p>"
            "<p>Execute <code>BUILD_REACT_PILOT.ps1</code> na raiz do projeto para gerar a interface experimental.</p>"
            "</body></html>",
            status_code=503,
        )
    return FileResponse(index_file, media_type="text/html")

# REACT COMPARATIVO: implementaÃ§Ã£o React completa, isolada da SPA original.
react_comparativo_path = static_path / "react-comparativo"
react_comparativo_path.mkdir(parents=True, exist_ok=True)
app.mount("/react-assets", StaticFiles(directory=react_comparativo_path, check_dir=False), name="react-comparativo-assets")

@app.get("/react", response_class=HTMLResponse)
@app.get("/react/", response_class=HTMLResponse, include_in_schema=False)
def react_comparativo():
    index_file = react_comparativo_path / "index.html"
    if not index_file.is_file():
        return HTMLResponse(
            "<!doctype html><html lang=\"pt-BR\"><meta charset=\"utf-8\"><title>React ainda nÃ£o compilado</title>"
            "<body style=\"font:16px system-ui;padding:32px;background:#101820;color:#eef3f7\">"
            "<h1>Interface React ainda nÃ£o compilada</h1>"
            "<p>A interface original continua disponÃ­vel em <a href=\"/\" style=\"color:#ffb020\">/</a>.</p>"
            "<p>Na raiz do projeto, execute <code>BUILD_REACT_COMPARATIVO.ps1</code> para instalar dependÃªncias e compilar a nova interface.</p>"
            "</body></html>",
            status_code=503,
        )
    return FileResponse(index_file, media_type="text/html")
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
    return {"status": "ok", "service": "cliche-control", "version": APP_VERSION}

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

