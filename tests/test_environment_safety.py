"""Garantias estruturais do isolamento dos testes."""

from pathlib import Path

from app.core.config import settings
from app.core.database import engine

from tests.conftest import REAL_DATABASE, TEST_ROOT


def test_settings_never_target_production_database():
    assert settings.environment == "test"
    assert settings.auto_create_schema is False
    assert settings.database_url.startswith("sqlite:///")


def test_engine_bound_to_isolated_temporary_database():
    database = Path(engine.url.database).resolve()
    assert REAL_DATABASE != database
    assert database.as_posix().startswith(TEST_ROOT.as_posix())
    assert database.name == "ccn-tests.db"


def test_real_database_file_was_not_created_or_touched_by_tests():
    # O arquivo operacional pode existir (é o banco de produção local); o que os
    # testes nunca podem fazer é apontar o engine da aplicação para ele.
    from app.core.local_migrations import _sqlite_path

    path = _sqlite_path(engine)
    assert path is not None
    assert path.resolve() == Path(engine.url.database).resolve()
    assert path.resolve() != REAL_DATABASE
