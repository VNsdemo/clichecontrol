"""Backup retention policy for Clichê Control.

Automatic backups are created by ensure_local_schema() with the pattern:
    {stem}.pre-schema-{timestamp}.db

This module provides:
- Identification of automatic vs manual backups
- Retention policy enforcement (keep N most recent automatic backups)
- Safe cleanup with validation
"""

from __future__ import annotations

import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

logger = logging.getLogger(__name__)

# Pattern for automatic backups created by ensure_local_schema
AUTO_BACKUP_PATTERN = re.compile(r"^(.+)\.pre-schema-(\d{8}-\d{6}-\d{6})\.db$")

# Protected patterns that should never be auto-deleted
PROTECTED_PATTERNS = [
    re.compile(r"^admin-recovery-"),           # Manual admin recovery
    re.compile(r"^cliche_next\.pre-(counter|sequence|op|migration|manual)-"),  # Manual pre-* backups
    re.compile(r"^pre-"),                       # Manual pre-* directory backups
]


class BackupClassification:
    """Classification of a backup file."""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    PROTECTED = "protected"
    UNKNOWN = "unknown"


def classify_backup(filename: str) -> str:
    """Classify a backup file by its name.

    Args:
        filename: Name of the backup file (without path)

    Returns:
        One of: 'automatic', 'manual', 'protected', 'unknown'
    """
    # Check protected patterns first
    for pattern in PROTECTED_PATTERNS:
        if pattern.match(filename):
            return BackupClassification.PROTECTED

    # Check automatic pattern
    if AUTO_BACKUP_PATTERN.match(filename):
        return BackupClassification.AUTOMATIC

    # Other .db files in backups dir are considered manual
    if filename.endswith(".db"):
        return BackupClassification.MANUAL

    return BackupClassification.UNKNOWN


def parse_auto_backup_timestamp(filename: str) -> datetime | None:
    """Extract timestamp from automatic backup filename.

    Args:
        filename: Automatic backup filename

    Returns:
        datetime in UTC, or None if not an automatic backup
    """
    match = AUTO_BACKUP_PATTERN.match(filename)
    if not match:
        return None
    try:
        # Format: YYYYMMDD-HHMMSS-ffffff
        ts_str = match.group(2)
        return datetime.strptime(ts_str, "%Y%m%d-%H%M%S-%f").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def validate_sqlite_backup(path: Path) -> bool:
    """Validate a SQLite backup file integrity.

    Args:
        path: Path to the backup file

    Returns:
        True if valid, False otherwise
    """
    if not path.is_file():
        return False
    try:
        conn = sqlite3.connect(str(path), timeout=10)
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
            return integrity == "ok" and len(fk_violations) == 0
        finally:
            conn.close()
    except Exception as e:
        logger.warning("Failed to validate backup %s: %s", path, e)
        return False


def get_automatic_backups(backup_dir: Path) -> list[tuple[datetime, Path]]:
    """Get all automatic backups sorted by creation time (newest first).

    Args:
        backup_dir: Directory containing backups

    Returns:
        List of (timestamp, path) tuples, newest first
    """
    backups = []
    for path in backup_dir.iterdir():
        if not path.is_file() or path.suffix != ".db":
            continue
        classification = classify_backup(path.name)
        if classification == BackupClassification.AUTOMATIC:
            ts = parse_auto_backup_timestamp(path.name)
            if ts:
                backups.append((ts, path))
    # Sort newest first
    backups.sort(key=lambda x: x[0], reverse=True)
    return backups


def enforce_retention_policy(
    backup_dir: Path,
    max_automatic: int = 2,
    dry_run: bool = False,
) -> dict:
    """Enforce backup retention policy.

    Keeps only the N most recent automatic backups.
    Protected and manual backups are never deleted.

    Args:
        backup_dir: Directory containing backups
        max_automatic: Maximum number of automatic backups to keep
        dry_run: If True, only report what would be deleted

    Returns:
        Dict with results: {'kept': int, 'removed': list[str], 'errors': list[str], 'bytes_freed': int}
    """
    if not backup_dir.is_dir():
        return {"kept": 0, "removed": [], "errors": ["Backup directory does not exist"], "bytes_freed": 0}

    auto_backups = get_automatic_backups(backup_dir)

    if len(auto_backups) <= max_automatic:
        logger.info("Retention policy: %d automatic backups, limit is %d, no action needed",
                    len(auto_backups), max_automatic)
        return {"kept": len(auto_backups), "removed": [], "errors": [], "bytes_freed": 0}

    # Determine which to remove (oldest beyond the limit)
    to_remove = auto_backups[max_automatic:]
    to_keep = auto_backups[:max_automatic]

    removed = []
    errors = []
    bytes_freed = 0

    for ts, path in to_remove:
        # Extra safety: validate the newer backups we're keeping before removing old ones
        keep_valid = all(validate_sqlite_backup(p) for _, p in to_keep)
        if not keep_valid:
            error_msg = f"Validation failed for kept backups, aborting removal of {path.name}"
            logger.error(error_msg)
            errors.append(error_msg)
            continue

        # Validate the one we're about to remove (should be valid too)
        if not validate_sqlite_backup(path):
            error_msg = f"Backup {path.name} failed validation, not removing"
            logger.warning(error_msg)
            errors.append(error_msg)
            continue

        try:
            size = path.stat().st_size
            if not dry_run:
                path.unlink()
                logger.info("Removed old automatic backup: %s (%d bytes)", path.name, size)
            removed.append(path.name)
            bytes_freed += size
        except Exception as e:
            error_msg = f"Failed to remove {path.name}: {e}"
            logger.error(error_msg)
            errors.append(error_msg)

    logger.info("Retention policy applied: kept %d, removed %d, freed %d bytes",
                len(to_keep), len(removed), bytes_freed)

    return {
        "kept": len(to_keep),
        "removed": removed,
        "errors": errors,
        "bytes_freed": bytes_freed,
    }


def create_automatic_backup(
    source_path: Path,
    backup_dir: Path,
    max_automatic: int = 2,
) -> Path | None:
    """Create a new automatic backup and enforce retention.

    This is the main entry point for creating automatic backups.
    It creates the backup, validates it, then enforces retention.

    Args:
        source_path: Path to the source database file
        backup_dir: Directory to store backups
        max_automatic: Maximum automatic backups to retain

    Returns:
        Path to the created backup, or None if not needed/failed
    """
    if not source_path.is_file():
        logger.warning("Source database not found: %s", source_path)
        return None

    # Create backup using SQLite's backup API
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    backup_path = backup_dir / f"{source_path.stem}.pre-schema-{stamp}.db"

    source = sqlite3.connect(str(source_path), timeout=30)
    backup = sqlite3.connect(str(backup_path), timeout=30)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()

    # Validate the new backup
    if not validate_sqlite_backup(backup_path):
        if backup_path.exists():
            backup_path.unlink()
        raise RuntimeError(f"Created backup failed validation: {backup_path}")

    logger.info("Created automatic backup: %s", backup_path.name)

    # Enforce retention after successful creation and validation
    result = enforce_retention_policy(backup_dir, max_automatic)
    if result["errors"]:
        logger.warning("Retention policy had errors: %s", result["errors"])

    return backup_path