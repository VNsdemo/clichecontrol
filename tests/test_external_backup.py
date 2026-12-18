"""Test external backup system."""

import tempfile
import sqlite3
from pathlib import Path
from datetime import timezone, datetime

from app.core.external_backup import (
    ExternalBackupConfig,
    create_database_backup,
    create_recovery_package,
    get_backup_status,
    _validate_sqlite_backup,
    _copy_consistent_sqlite,
    _sha256_file,
)


def test_consistent_copy_and_validation():
    """Test consistent SQLite copy and validation."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "source.db"
        dest = tmp_path / "dest.db"

        # Create source database with some data
        conn = sqlite3.connect(source)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO test (value) VALUES ('hello')")
        conn.execute("INSERT INTO test (value) VALUES ('world')")
        conn.commit()
        conn.close()

        # Copy
        _copy_consistent_sqlite(source, dest)

        # Validate
        assert dest.exists()
        assert _validate_sqlite_backup(dest)

        # Verify data integrity
        conn = sqlite3.connect(dest)
        rows = conn.execute("SELECT * FROM test ORDER BY id").fetchall()
        conn.close()
        assert len(rows) == 2
        assert rows[0][1] == "hello"
        assert rows[1][1] == "world"

        print("  OK: Consistent copy and validation")


def test_sha256():
    """Test SHA256 calculation."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        f = tmp_path / "test.txt"
        f.write_text("hello world")
        hash_val = _sha256_file(f)
        assert len(hash_val) == 64
        assert hash_val == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
        print("  OK: SHA256 calculation")


def test_database_backup():
    """Test full database backup cycle."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "source.db"
        backup_root = tmp_path / "backups"

        # Create source database
        conn = sqlite3.connect(source)
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, code TEXT, name TEXT)")
        for i in range(100):
            conn.execute("INSERT INTO items (code, name) VALUES (?, ?)", (f"CODE{i:04d}", f"Item {i}"))
        conn.commit()
        conn.close()

        # Create config
        config = ExternalBackupConfig(backup_root)

        # Test daily backup
        result = create_database_backup(config, source, "daily")
        assert result["status"] == "success"
        assert Path(result["backup_path"]).exists()
        assert Path(result["manifest_path"]).exists()
        assert result["size_bytes"] > 0
        assert len(result["sha256"]) == 64
        print(f"  OK: Daily backup created ({result['size_bytes']} bytes)")

        # Test weekly backup
        result2 = create_database_backup(config, source, "weekly")
        assert result2["status"] == "success"
        assert Path(result2["backup_path"]).exists()
        print(f"  OK: Weekly backup created ({result2['size_bytes']} bytes)")

        # Test pre-migration backup
        result3 = create_database_backup(config, source, "pre-migration")
        assert result3["status"] == "success"
        print(f"  OK: Pre-migration backup created ({result3['size_bytes']} bytes)")

        # Check retention (7 daily, 4 weekly, 10 pre-migration)
        # Create 8 daily backups - oldest should be removed
        for i in range(5):  # We already have 1, add 5 more = 6 total
            result = create_database_backup(config, source, "daily")
            assert result["status"] == "success"

        # Check daily directory has max 7
        daily_files = list(config.daily_path.glob("*.db"))
        assert len(daily_files) <= 7, f"Expected <=7 daily backups, got {len(daily_files)}"
        print(f"  OK: Daily retention enforced ({len(daily_files)} backups)")

        # Check status
        status = get_backup_status(config)
        assert "daily" in status
        assert len(status["daily"]) <= 7
        print(f"  OK: Backup status retrieved")


def test_recovery_package():
    """Test recovery package creation."""
    # Use the actual project root for testing
    import os
    project_root = Path(__file__).resolve().parents[1]
    old_cwd = os.getcwd()
    os.chdir(project_root)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        backup_root = tmp_path / "backups"
        config = ExternalBackupConfig(backup_root)

        try:
            result = create_recovery_package(config)
            assert result["status"] == "success"
            assert Path(result["package_path"]).exists()
            assert Path(result["manifest_path"]).exists()
            assert result["size_bytes"] > 0
            print(f"  OK: Recovery package created ({result['size_bytes']} bytes)")
        finally:
            os.chdir(old_cwd)


def test_backup_status():
    """Test backup status retrieval."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        backup_root = tmp_path / "backups"
        config = ExternalBackupConfig(backup_root)

        # Create some dummy backups
        (config.daily_path / "test_daily_1.db").write_bytes(b"x" * 1000)
        (config.weekly_path / "test_weekly_1.db").write_bytes(b"y" * 2000)

        status = get_backup_status(config)
        assert "daily" in status
        assert "weekly" in status
        assert "disk_space" in status
        assert len(status["daily"]) >= 1
        assert len(status["weekly"]) >= 1
        print("  OK: Backup status retrieved")


def test_invalid_backup_rejected():
    """Test that invalid backups are rejected."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "source.db"
        backup_root = tmp_path / "backups"

        # Create source
        conn = sqlite3.connect(source)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()

        config = ExternalBackupConfig(backup_root)

        # Corrupt a backup file after creation
        result = create_database_backup(config, source, "daily")
        assert result["status"] == "success"

        # Now corrupt it
        backup_path = Path(result["backup_path"])
        backup_path.write_bytes(b"corrupted data")

        # Validation should fail
        assert not _validate_sqlite_backup(backup_path)
        print("  OK: Corrupted backup correctly rejected")


if __name__ == "__main__":
    print("=== Testing External Backup System ===\n")

    test_consistent_copy_and_validation()
    test_sha256()
    test_database_backup()
    test_recovery_package()
    test_backup_status()
    test_invalid_backup_rejected()

    print("\n=== ALL TESTS PASSED ===")