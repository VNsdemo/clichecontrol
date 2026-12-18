"""Isolamento obrigatório da suíte de testes.

Importado pelo pytest antes de qualquer módulo de teste, este arquivo define
variáveis de ambiente que sobrepõem o `.env` (pydantic-settings dá precedência
a variáveis de ambiente reais). Com isso, nenhum teste — inclusive o lifespan
executado pelo TestClient — pode tocar o banco operacional
`data/cliche_next.db`, o diretório de uploads real ou criar schema fora do
SQLite temporário dedicado aos testes.
"""
import os
import tempfile
from pathlib import Path

TEST_ROOT = Path(
    os.environ["CCN_TESTS_ROOT"]
    if os.environ.get("CCN_TESTS_ROOT")
    else tempfile.mkdtemp(prefix="cliche-control-tests-")
)
os.environ["CCN_TESTS_ROOT"] = str(TEST_ROOT)

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_ROOT / 'ccn-tests.db').as_posix()}"
os.environ["AUTO_CREATE_SCHEMA"] = "false"
os.environ["UPLOAD_DIR"] = (TEST_ROOT / "uploads").as_posix()
os.environ["SESSION_SECRET"] = "tests-only-session-secret-0123456789abcdef"
os.environ["COOKIE_SECURE"] = "false"

REAL_DATABASE = (Path(__file__).resolve().parents[1] / "data" / "cliche_next.db").resolve()


def pytest_configure(config):
    config.addinivalue_line("markers", "appearance: visual personalization tests")


def pytest_sessionstart(session):
    from app.core.config import settings
    from app.core.database import engine

    url = engine.url
    database = Path(url.database).resolve() if url.database else None
    assert settings.auto_create_schema is False, "Testes devem rodar com AUTO_CREATE_SCHEMA=false."
    assert settings.database_url.startswith("sqlite:///"), "Testes devem usar SQLite temporário."
    assert database is not None and REAL_DATABASE != database, (
        "A suíte de testes está apontando para o banco real data/cliche_next.db."
    )
    assert database.as_posix().startswith(TEST_ROOT.as_posix()), (
        f"Banco de testes fora da área isolada: {database}"
    )
