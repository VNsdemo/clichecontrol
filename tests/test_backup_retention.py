"""Tests for backup retention policy."""

import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.core.backup_retention import (
    classify_backup,
    parse_auto_backup_timestamp,
    validate_sqlite_backup,
    get_automatic_backups,
    enforce_retention_policy,
    create_automatic_backup,
    AUTO_BACKUP_PATTERN,
    PROTECTED_PATTERNS,
    BackupClassification,
)


class TestBackupClassification:
    """Tests for backup file classification."""

    def test_automatic_backup_pattern(self):
        """Automatic backups match the pre-schema pattern."""
        auto_names = [
            "cliche_next.pre-schema-20261214-140414-514290.db",
            "cliche_next.pre-schema-20261211-134520-299295.db",
            "other.pre-schema-20261214-140414-514290.db",
        ]
        for name in auto_names:
            assert classify_backup(name) == BackupClassification.AUTOMATIC

    def test_protected_admin_recovery(self):
        """Admin recovery backups are protected."""
        assert classify_backup("admin-recovery-20261214-105031.db") == BackupClassification.PROTECTED

    def test_protected_manual_pre_counter(self):
        """Manual pre-counter backups are protected."""
        assert classify_backup("cliche_next.pre-counter-update-20261211-113558.db") == BackupClassification.PROTECTED

    def test_protected_manual_pre_sequence(self):
        """Manual pre-sequence backups are protected."""
        assert classify_backup("cliche_next.pre-sequence-fix-20261211-112417.db") == BackupClassification.PROTECTED

    def test_protected_pre_directory(self):
        """Pre-* directory backups are protected."""
        assert classify_backup("pre-4.1.0-20261207-113648.db") == BackupClassification.PROTECTED

    def test_manual_backup(self):
        """Other .db files are manual."""
        assert classify_backup("my-manual-backup.db") == BackupClassification.MANUAL

    def test_unknown_non_db(self):
        """Non-.db files are unknown."""
        assert classify_backup("README.md") == BackupClassification.UNKNOWN


class TestTimestampParsing:
    """Tests for timestamp extraction from automatic backups."""

    def test_valid_timestamp(self):
        """Valid timestamp is parsed correctly."""
        ts = parse_auto_backup_timestamp("cliche_next.pre-schema-20261214-140414-514290.db")
        assert ts is not None
        assert ts.year == 2026
        assert ts.month == 12
        assert ts.day == 14
        assert ts.hour == 14
        assert ts.minute == 4
        assert ts.second == 14
        assert ts.microsecond == 514290
        assert ts.tzinfo == timezone.utc

    def test_invalid_filename_returns_none(self):
        """Non-automatic filename returns None."""
        assert parse_auto_backup_timestamp("admin-recovery-20261214-105031.db") is None
        assert parse_auto_backup_timestamp("manual.db") is None


class TestSQLiteValidation:
    """Tests for SQLite backup validation."""

    def test_valid_database(self, tmp_path):
        """Valid database passes validation."""
        db_path = tmp_path / "valid.db"
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO test (id) VALUES (1)")
        conn.commit()
        conn.close()

        assert validate_sqlite_backup(db_path) is True

    def test_corrupted_database_fails(self, tmp_path):
        """Corrupted database fails validation."""
        db_path = tmp_path / "corrupt.db"
        db_path.write_bytes(b"not a sqlite database")

        assert validate_sqlite_backup(db_path) is False

    def test_missing_file_fails(self, tmp_path):
        """Missing file fails validation."""
        db_path = tmp_path / "missing.db"
        assert validate_sqlite_backup(db_path) is False


class TestRetentionPolicy:
    """Tests for retention policy enforcement."""

    def create_auto_backup(self, backup_dir: Path, name: str, days_ago: int = 0) -> Path:
        """Create a fake automatic backup file with timestamp in name."""
        ts = datetime.now(timezone.utc)
        if days_ago:
            from datetime import timedelta
            ts = ts - timedelta(days=days_ago)
        stamp = ts.strftime("%Y%m%d-%H%M%S-%f")
        path = backup_dir / f"{name}.pre-schema-{stamp}.db"
        # Create minimal valid SQLite
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()
        return path

    def test_keeps_two_most_recent(self, tmp_path):
        """Keeps only the 2 most recent automatic backups."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create 4 automatic backups at different times
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=3)  # oldest
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)  # newest

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        assert result["kept"] == 2
        assert len(result["removed"]) == 2
        assert result["errors"] == []
        assert result["bytes_freed"] > 0

        # Verify the 2 newest remain
        remaining = list(backup_dir.glob("*.db"))
        assert len(remaining) == 2

    def test_no_action_when_under_limit(self, tmp_path):
        """No backups removed when under the limit."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        assert result["kept"] == 2
        assert result["removed"] == []
        assert result["errors"] == []

        remaining = list(backup_dir.glob("*.db"))
        assert len(remaining) == 2

    def test_protected_backups_never_removed(self, tmp_path):
        """Protected backups are never removed even if over limit."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create 3 automatic backups
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        # Create a protected backup
        protected = backup_dir / "admin-recovery-20261214-105031.db"
        conn = sqlite3.connect(protected)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        assert result["kept"] == 2  # only automatic count
        assert len(result["removed"]) == 1  # only 1 automatic removed
        assert "admin-recovery-20261214-105031.db" not in result["removed"]

        # Protected backup still exists
        assert protected.exists()

    def test_manual_backups_never_removed(self, tmp_path):
        """Manual backups are never removed."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create 3 automatic backups
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        # Create a manual backup
        manual = backup_dir / "my-manual-backup.db"
        conn = sqlite3.connect(manual)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        assert len(result["removed"]) == 1
        assert "my-manual-backup.db" not in result["removed"]
        assert manual.exists()

    def test_main_database_never_removed(self, tmp_path):
        """Main database file is never touched."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create 3 automatic backups
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        # Create a file named like main database (should not be in backups dir normally)
        main_db = backup_dir / "cliche_next.db"
        conn = sqlite3.connect(main_db)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        # Main db file doesn't match auto pattern, so it's manual/protected
        assert main_db.exists()

    def test_invalid_backup_not_removed(self, tmp_path):
        """Invalid backup is not removed, but also doesn't block."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create 3 automatic backups
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        # Create an invalid backup (corrupt)
        invalid = backup_dir / "cliche_next.pre-schema-20261210-100000-000000.db"
        invalid.write_bytes(b"corrupt")

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        # Invalid backup should not be in removed list
        assert invalid.name not in result["removed"]
        # But the valid oldest should be removed
        assert len(result["removed"]) >= 1

    def test_validation_failure_aborts_removal(self, tmp_path):
        """If kept backups fail validation, removal is aborted."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create 3 automatic backups
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        newest = self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        # Corrupt the newest (which would be kept)
        newest.write_bytes(b"corrupt")

        result = enforce_retention_policy(backup_dir, max_automatic=2)

        # Should have errors and not remove anything
        assert len(result["errors"]) > 0
        # The oldest valid backup should NOT be removed because validation failed
        remaining_valid = [p for p in backup_dir.glob("*.db") if validate_sqlite_backup(p)]
        assert len(remaining_valid) == 2  # 2 valid ones still there (oldest not removed)

    def test_dry_run_does_not_remove(self, tmp_path):
        """Dry run reports but doesn't remove."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        self.create_auto_backup(backup_dir, "cliche_next", days_ago=2)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=1)
        self.create_auto_backup(backup_dir, "cliche_next", days_ago=0)

        result = enforce_retention_policy(backup_dir, max_automatic=2, dry_run=True)

        assert len(result["removed"]) == 1  # reports what would be removed
        remaining = list(backup_dir.glob("*.db"))
        assert len(remaining) == 3  # but nothing actually removed


class TestCreateAutomaticBackup:
    """Tests for creating automatic backups with retention."""

    def test_create_and_retain(self, tmp_path):
        """Create backup and enforce retention."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        # Create source database with same stem as existing backups
        source = tmp_path / "cliche_next.db"
        conn = sqlite3.connect(source)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO test (id, value) VALUES (1, 'hello')")
        conn.commit()
        conn.close()

        # Create 2 existing automatic backups with correct timestamp format (YYYYMMDD-HHMMSS-ffffff)
        for i in range(2):
            # Use timestamps that are clearly older: 2026-12-10 and 2026-12-11
            old = backup_dir / f"cliche_next.pre-schema-202612{10+i:02d}-100000-000000.db"
            conn = sqlite3.connect(old)
            conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            conn.commit()
            conn.close()

        # Create new backup
        new_backup = create_automatic_backup(source, backup_dir, max_automatic=2)

        assert new_backup is not None
        assert new_backup.exists()
        assert "pre-schema-" in new_backup.name

        # Should have 2 backups total (the 2 we just created + the new one, but oldest removed)
        auto_backups = list(backup_dir.glob("*.pre-schema-*.db"))
        assert len(auto_backups) == 2

        # New backup should be valid
        assert validate_sqlite_backup(new_backup)

    def test_create_backup_fails_on_invalid_source(self, tmp_path):
        """Creating backup from non-existent source fails gracefully."""
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        source = tmp_path / "nonexistent.db"
        result = create_automatic_backup(source, backup_dir)

        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])