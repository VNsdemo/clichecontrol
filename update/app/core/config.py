from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Clichê Control 4.8.1"
    environment: str = "development"
    database_url: str = "sqlite:///./data/cliche_next.db"
    session_secret: str = ""
    auto_create_schema: bool = True
    cookie_secure: bool = False
    upload_dir: str = "./private/uploads"
    max_upload_mb: int = 40
    session_max_age_hours: int = 10
    db_pool_size: int = 10
    db_max_overflow: int = 20
    web_concurrency: int = 2
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

def validate_settings() -> None:
    env = settings.environment.lower().strip()
    if env not in {"development", "test", "production"}:
        raise RuntimeError("ENVIRONMENT deve ser development, test ou production.")
    if env == "production":
        if len(settings.session_secret) < 40 or len(set(settings.session_secret)) < 12:
            raise RuntimeError("SESSION_SECRET deve ser aleatório e ter pelo menos 40 caracteres.")
        if not settings.database_url.startswith("postgresql+psycopg://"):
            raise RuntimeError("Produção exige PostgreSQL via postgresql+psycopg://.")
        if settings.auto_create_schema:
            raise RuntimeError("AUTO_CREATE_SCHEMA deve ser false em produção; use Alembic.")
        if not settings.cookie_secure:
            raise RuntimeError("COOKIE_SECURE deve ser true em produção com HTTPS.")
    if settings.max_upload_mb < 1 or settings.max_upload_mb > 200:
        raise RuntimeError("MAX_UPLOAD_MB deve ficar entre 1 e 200.")
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
