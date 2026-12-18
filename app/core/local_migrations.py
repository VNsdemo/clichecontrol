import logging
from pathlib import Path

from sqlalchemy import Engine, MetaData, inspect

from app.core.backup_retention import create_automatic_backup, enforce_retention_policy

logger = logging.getLogger(__name__)


def _sqlite_path(engine: Engine) -> Path | None:
    database = engine.url.database
    if not database or database == ":memory:":
        return None
    path = Path(database)
    return path if path.is_absolute() else (Path.cwd() / path).resolve()


def _schema_needs_update(engine: Engine, metadata: MetaData) -> bool:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    if not existing_tables:
        return False
    for table in metadata.sorted_tables:
        if table.name not in existing_tables:
            return True
        existing_columns = {column["name"] for column in inspector.get_columns(table.name)}
        if {column.name for column in table.columns} - existing_columns:
            return True
        existing_indexes = {index["name"] for index in inspector.get_indexes(table.name)}
        if {index.name for index in table.indexes} - existing_indexes:
            return True
    return False


def _render_local_default(column) -> str | None:
    """Render a portable literal default for SQLite ALTER TABLE ADD COLUMN."""
    default = column.default
    if default is None:
        return None
    value = getattr(default, "arg", default)
    if callable(value):
        return "CURRENT_TIMESTAMP"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value).replace("'", "''")
    return f"'{text}'"


def _add_missing_columns(engine: Engine, metadata: MetaData) -> list[str]:
    """Additively add missing columns on existing SQLite tables (no drops/renames)."""
    inspector = inspect(engine)
    added: list[str] = []
    for table in metadata.sorted_tables:
        if table.name not in inspector.get_table_names():
            continue
        existing = {column["name"] for column in inspector.get_columns(table.name)}
        for column in table.columns:
            if column.name in existing:
                continue
            rendered_default = _render_local_default(column)
            parts = [f"ALTER TABLE {table.name} ADD COLUMN {column.name} {column.type.compile(engine.dialect)}"]
            if not column.nullable:
                default_literal = rendered_default or "''"
                parts.append(f"NOT NULL DEFAULT {default_literal}")
            elif rendered_default is not None:
                parts.append(f"DEFAULT {rendered_default}")
            with engine.connect() as connection:
                connection.exec_driver_sql("BEGIN IMMEDIATE")
                try:
                    connection.exec_driver_sql(" ".join(parts))
                    connection.commit()
                except Exception:
                    connection.rollback()
                    raise
            added.append(f"{table.name}.{column.name}")
    return added


def ensure_local_schema(engine: Engine, metadata: MetaData, backup_dir: Path) -> Path | None:
    """Ensure local SQLite schema is up to date, creating automatic backup if needed.

    Automatic backups follow retention policy: keep only the 2 most recent.
    """
    backup_path = None
    if engine.dialect.name == "sqlite":
        database_path = _sqlite_path(engine)
        if database_path and database_path.is_file() and _schema_needs_update(engine, metadata):
            try:
                backup_path = create_automatic_backup(database_path, backup_dir, max_automatic=2)
                if backup_path:
                    logger.info("Esquema SQLite atualizado após backup validado em %s", backup_path)
            except Exception as e:
                logger.error("Falha ao criar backup automático: %s", e)
                raise

    metadata.create_all(bind=engine)

    if engine.dialect.name == "sqlite":
        inspector = inspect(engine)
        if "movement_batches" in inspector.get_table_names():
            columns = {column["name"] for column in inspector.get_columns("movement_batches")}
            if "op_number" not in columns:
                with engine.connect() as connection:
                    connection.exec_driver_sql("BEGIN IMMEDIATE")
                    try:
                        connection.exec_driver_sql(
                            "ALTER TABLE movement_batches ADD COLUMN op_number VARCHAR(40)"
                        )
                        connection.commit()
                    except Exception:
                        connection.rollback()
                        raise
        # Generic additive column sync (e.g., user_preferences 4.5.0 columns).
        added_columns = _add_missing_columns(engine, metadata)
        if added_columns:
            logger.info("Colunas SQLite adicionadas de forma aditiva: %s", ", ".join(added_columns))
    return backup_path


def cleanup_automatic_backups(backup_dir: Path, max_automatic: int = 2, dry_run: bool = False) -> dict:
    """Manually trigger cleanup of old automatic backups.

    Useful for maintenance scripts or admin commands.

    Args:
        backup_dir: Directory containing backups
        max_automatic: Maximum automatic backups to keep
        dry_run: If True, only report what would be deleted

    Returns:
        Dict with results: {'kept': int, 'removed': list[str], 'errors': list[str], 'bytes_freed': int}
    """
    return enforce_retention_policy(backup_dir, max_automatic, dry_run)