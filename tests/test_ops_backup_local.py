import sqlite3
from pathlib import Path

from ops.backup_local import create_local_backup


def test_local_backup_is_atomic_unique_and_validated(tmp_path: Path):
    source = tmp_path / "source.db"
    backups = tmp_path / "backups"
    with sqlite3.connect(source) as conn:
        conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT INTO sample(value) VALUES ('preserved')")

    first = create_local_backup(source, backups)
    second = create_local_backup(source, backups)

    assert first.exists() and second.exists() and first != second
    assert not list(backups.glob("*.tmp"))
    with sqlite3.connect(first) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("SELECT value FROM sample").fetchone()[0] == "preserved"
    with sqlite3.connect(source) as conn:
        assert conn.execute("SELECT value FROM sample").fetchone()[0] == "preserved"
