"""Sincronização local aditiva de colunas (SQLite).

Reproduz o incidente de login 4.5.0: tabela user_preferences criada na
versão anterior, sem as colunas novas. O ensure_local_schema deve adicioná-las
de forma aditiva, com backup, sem tocar linhas existentes.
"""
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, inspect, select

from app.core.database import Base
from app.core.local_migrations import ensure_local_schema
from app.models.preferences import UserPreference


LEGACY_COLUMNS = (
    "user_id, theme, animation_intensity, glass_effects, accent_color, "
    "density, background_effects, updated_at"
)
NEW_COLUMNS = {"primary_color", "visual_intensity", "gradients"}


def test_missing_preference_columns_are_added_additively(tmp_path):
    database = tmp_path / "legacy.db"
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("DROP TABLE user_preferences")
        conn.exec_driver_sql(
            "CREATE TABLE user_preferences ("
            f"{LEGACY_COLUMNS.replace('updated_at', 'updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP')})"
        )
        conn.exec_driver_sql(
            "INSERT INTO user_preferences "
            "(user_id, theme, animation_intensity, glass_effects, accent_color, density, background_effects, updated_at) "
            "VALUES (1, 'minimal-dark', 'normal', 0, '#f59e0b', 'normal', 0, CURRENT_TIMESTAMP)"
        )

    backup = ensure_local_schema(engine, Base.metadata, tmp_path / "backups")
    assert backup and backup.is_file()

    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("user_preferences")}
    assert NEW_COLUMNS.issubset(columns)

    # Consulta no formato usado pelo login/login-payload deve funcionar.
    with engine.connect() as conn:
        rows = conn.execute(select(UserPreference)).all()
    assert len(rows) == 1
    assert rows[0].primary_color == "#f97316"
    assert rows[0].visual_intensity == "standard"
    assert rows[0].gradients in (False, 0)

    with sqlite3.connect(database) as db:
        legacy = db.execute("SELECT theme, accent_color FROM user_preferences").fetchone()
    assert legacy == ("minimal-dark", "#f59e0b")

    # Idempotência: segunda passada não gera novo backup.
    assert ensure_local_schema(engine, Base.metadata, tmp_path / "backups") is None
    engine.dispose()
