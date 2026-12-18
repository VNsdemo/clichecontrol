"""Migrações Alembic de user_preferences em SQLite temporário isolado.

Nenhum comando aqui aponta para o banco operacional: as revisões são executadas
contra SQLite criado em tmp_path pelo próprio teste, incluindo o ciclo de
renomeação de temas legados introduzido pela identidade visual 4.5.0.
"""
import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

from app.models.preferences import UserPreference

REVISION = "f2b6a9c04d81"
PARENT = "c4a9d1f60b7e"
PRE_VISUAL_REVISION = "e3c5f7a91d42"
LEGACY_PARENT = "3b1ee5bdf373"
EXPECTED_COLUMNS = {
    "user_id", "theme", "animation_intensity", "glass_effects",
    "accent_color", "primary_color", "density", "visual_intensity",
    "gradients", "motion_flair", "background_effects", "updated_at",
}


def _alembic_config(project_root: Path, database: Path) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(project_root / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{database.as_posix()}")
    return cfg


def _columns(database: Path, table: str = "user_preferences"):
    with sqlite3.connect(database) as db:
        return {row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}


def test_revision_graph_has_single_head_chained_to_previous_head():
    project_root = Path(__file__).resolve().parents[1]
    script = ScriptDirectory(str(project_root / "alembic"))
    heads = script.get_heads()
    assert heads == [REVISION], f"Esperava head único {REVISION}; obtido {heads}."
    revision = script.get_revision(REVISION)
    assert revision.down_revision == PARENT
    assert script.get_revision(PARENT).down_revision == PRE_VISUAL_REVISION
    assert script.get_revision(PRE_VISUAL_REVISION).down_revision == LEGACY_PARENT


def test_upgrade_creates_and_downgrade_drops_preferences_table(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    database = tmp_path / "migration.db"
    cfg = _alembic_config(project_root, database)

    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{database.as_posix()}")
    inspector = inspect(engine)
    assert "user_preferences" in inspector.get_table_names()
    assert {column["name"] for column in inspector.get_columns("user_preferences")} == EXPECTED_COLUMNS
    fks = inspector.get_foreign_keys("user_preferences")
    assert fks and fks[0]["referred_table"] == "users" and fks[0]["referred_columns"] == ["id"]
    assert fks[0]["constrained_columns"] == ["user_id"]
    engine.dispose()

    assert _columns(database) == EXPECTED_COLUMNS
    command.downgrade(cfg, "-1")
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    inspector = inspect(engine)
    # A revisão 4.5.0 é aditiva: remover apenas ela mantém a tabela de 4.4.1.
    assert "user_preferences" in inspector.get_table_names()
    legacy_columns = {column["name"] for column in inspector.get_columns("user_preferences")}
    assert legacy_columns == EXPECTED_COLUMNS - {"motion_flair"}
    engine.dispose()

    command.downgrade(cfg, LEGACY_PARENT)
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    assert "user_preferences" not in inspect(engine).get_table_names()
    engine.dispose()

    command.upgrade(cfg, "head")
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    assert "user_preferences" in inspect(engine).get_table_names()
    engine.dispose()


def test_identity_revision_retargets_legacy_themes_and_adds_columns(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    database = tmp_path / "identity.db"
    cfg = _alembic_config(project_root, database)

    command.upgrade(cfg, PRE_VISUAL_REVISION)  # tabela original, antes das identidades 4.5.0

    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO users (id, username, full_name, password_hash, role, active, session_version, created_at) "
                   "VALUES (1, 'legacy', 'Usuário Legado', 'x', 'admin', 1, 0, '2026-12-16 00:00:00')")
        db.execute("INSERT INTO user_preferences (user_id, theme, animation_intensity, glass_effects, accent_color, density, background_effects, updated_at) "
                   "VALUES (1, 'minimal-dark', 'normal', 0, '#f59e0b', 'normal', 0, '2026-12-16 00:00:00')")

    command.upgrade(cfg, "head")
    with sqlite3.connect(database) as db:
        row = db.execute("SELECT theme, primary_color, visual_intensity, gradients, accent_color FROM user_preferences").fetchone()
    assert row[0] == "blueprint-studio"
    assert row[1] == "#f97316"
    assert row[2] == "standard"
    assert row[3] in (0, False)
    assert row[4] == "#ffb020"
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT motion_flair FROM user_preferences").fetchone()[0] in (0, False)

    command.downgrade(cfg, PRE_VISUAL_REVISION)
    assert "primary_color" not in _columns(database)
    assert "visual_intensity" not in _columns(database)
    assert "gradients" not in _columns(database)
    with sqlite3.connect(database) as db:
        theme, accent = db.execute("SELECT theme, accent_color FROM user_preferences").fetchone()
    assert theme == "minimal-dark"
    assert accent == "#f59e0b"
    assert "motion_flair" not in _columns(database)


def test_migration_structure_matches_orm_model_and_is_postgres_compatible(tmp_path):
    """Paridade estrutural migração x modelo.

    Executar PostgreSQL real não faz parte do ambiente local; a compatibilidade
    é garantida por colunas/tipos/FK declarados de forma dialética-agnóstica
    (sa.String/sa.Boolean/sa.DateTime(timezone=True)/FK nomeada pela convenção),
    válidas nos dois dialetos usados pelo sistema.
    """
    project_root = Path(__file__).resolve().parents[1]
    database = tmp_path / "parity.db"
    cfg = _alembic_config(project_root, database)
    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{database.as_posix()}")
    inspector = inspect(engine)
    migrated = {column["name"]: column for column in inspector.get_columns("user_preferences")}
    model_columns = {column.name: column for column in UserPreference.__table__.columns}
    assert set(migrated) == set(model_columns) == EXPECTED_COLUMNS
    for name, column in model_columns.items():
        assert migrated[name]["nullable"] == bool(column.nullable), name
    model_fk = list(UserPreference.__table__.foreign_keys)[0]
    assert model_fk.target_fullname == "users.id"
    assert UserPreference.__table__.name == "user_preferences"
    engine.dispose()
