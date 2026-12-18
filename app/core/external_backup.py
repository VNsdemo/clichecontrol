"""External backup system for Clichê Control.

Creates consistent, validated backups to external storage with retention policies
and recovery package generation.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ExternalBackupConfig:
    """Configuration for external backup destinations."""

    def __init__(
        self,
        base_path: Path,
        daily_retention: int = 7,
        weekly_retention: int = 4,
        pre_migration_retention: int = 10,
    ):
        self.base_path = Path(base_path)
        self.daily_path = self.base_path / "daily"
        self.weekly_path = self.base_path / "weekly"
        self.pre_migration_path = self.base_path / "pre-migration"
        self.recovery_path = self.base_path / "recovery"
        self.logs_path = self.base_path / "logs"
        self.daily_retention = daily_retention
        self.weekly_retention = weekly_retention
        self.pre_migration_retention = pre_migration_retention

        # Ensure directories exist
        for p in [
            self.daily_path,
            self.weekly_path,
            self.pre_migration_path,
            self.recovery_path,
            self.logs_path,
        ]:
            p.mkdir(parents=True, exist_ok=True)


class ExternalBackupError(Exception):
    """Raised when external backup operations fail."""
    pass


def _sha256_file(path: Path) -> str:
    """Calculate SHA256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_sqlite_backup(path: Path) -> bool:
    """Validate SQLite backup integrity."""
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


def _copy_consistent_sqlite(source_path: Path, dest_path: Path) -> None:
    """Create a consistent SQLite backup using the backup API."""
    source = sqlite3.connect(str(source_path), timeout=30)
    dest = sqlite3.connect(str(dest_path), timeout=30)
    try:
        source.backup(dest)
    finally:
        dest.close()
        source.close()


def _get_file_info(path: Path) -> Dict[str, Any]:
    """Get file metadata for manifest."""
    stat = path.stat()
    return {
        "path": str(path.name),
        "size_bytes": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
        "sha256": _sha256_file(path),
    }


def _run_command(cmd: List[str], cwd: Path) -> tuple[int, str, str]:
    """Run a command and return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def _get_git_version(cwd: Path) -> str:
    """Get version from git or VERSION.txt."""
    # Try git tag
    rc, out, _ = _run_command(["git", "describe", "--tags", "--always"], cwd)
    if rc == 0 and out.strip():
        return out.strip()
    # Fallback to VERSION.txt
    version_file = cwd / "VERSION.txt"
    if version_file.exists():
        return version_file.read_text().strip()
    return "unknown"


def _get_project_root() -> Path:
    """Get the project root directory."""
    # This file is at app/core/external_backup.py
    return Path(__file__).parent.parent.parent


def create_database_backup(
    config: ExternalBackupConfig,
    source_db: Path,
    backup_type: str = "daily",
) -> Dict[str, Any]:
    """Create a consistent, validated database backup.

    Args:
        config: External backup configuration
        source_db: Path to source SQLite database
        backup_type: "daily", "weekly", or "pre-migration"

    Returns:
        Dict with backup metadata and status
    """
    if not source_db.exists():
        raise ExternalBackupError(f"Source database not found: {source_db}")

    if not source_db.is_file():
        raise ExternalBackupError(f"Source is not a file: {source_db}")

    # Determine target directory
    if backup_type == "daily":
        target_dir = config.daily_path
        retention = config.daily_retention
    elif backup_type == "weekly":
        target_dir = config.weekly_path
        retention = config.weekly_retention
    elif backup_type == "pre-migration":
        target_dir = config.pre_migration_path
        retention = config.pre_migration_retention
    else:
        raise ExternalBackupError(f"Unknown backup type: {backup_type}")

    target_dir.mkdir(parents=True, exist_ok=True)

    # Generate filename with timestamp
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    stem = source_db.stem
    final_name = f"{stem}_{backup_type}_{timestamp}.db"
    final_path = target_dir / final_name

    # Create in temp location first
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        temp_path = Path(tmp.name)

    try:
        # 1. Create consistent copy
        logger.info("Creating consistent backup of %s to %s", source_db, temp_path)
        _copy_consistent_sqlite(source_db, temp_path)

        # 2. Validate integrity
        logger.info("Validating backup integrity...")
        if not _validate_sqlite_backup(temp_path):
            raise ExternalBackupError("Backup failed integrity check")

        # 3. Calculate hash
        sha256 = _sha256_file(temp_path)
        size = temp_path.stat().st_size
        logger.info("Backup validated: %s bytes, SHA256: %s...", size, sha256[:16])

        # 4. Atomic move to final location (use copy on cross-drive Windows)
        try:
            temp_path.replace(final_path)
        except OSError as e:
            # On Windows, cross-drive moves fail; fall back to copy + delete
            if getattr(e, "winerror", None) == 17:  # ERROR_NOT_SAME_DEVICE
                shutil.copy2(temp_path, final_path)
                if final_path.stat().st_size != size or _sha256_file(final_path) != sha256:
                    final_path.unlink(missing_ok=True)
                    raise ExternalBackupError("Cross-drive backup copy failed size/SHA-256 verification")
                if not _validate_sqlite_backup(final_path):
                    final_path.unlink(missing_ok=True)
                    raise ExternalBackupError("Cross-drive backup copy failed SQLite integrity validation")
                temp_path.unlink()
            else:
                raise
        logger.info("Backup saved to %s", final_path)

        # 5. Create manifest
        manifest = {
            "version": _get_git_version(_get_project_root()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "backup_type": backup_type,
            "source_database": str(source_db),
            "backup_file": final_name,
            "size_bytes": size,
            "sha256": sha256,
            "integrity_check": "ok",
            "foreign_key_check": "ok",
            "retention_policy": {
                "type": backup_type,
                "max_count": retention,
            },
        }
        manifest_path = final_path.with_suffix(".json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

        # 6. Enforce retention
        _enforce_retention(target_dir, retention, backup_type)

        return {
            "status": "success",
            "backup_path": str(final_path),
            "manifest_path": str(manifest_path),
            "size_bytes": size,
            "sha256": sha256,
            "backup_type": backup_type,
            "timestamp": manifest["timestamp"],
        }

    except Exception as e:
        # Clean up temp file on error
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
        logger.error("Backup failed: %s", e)
        raise ExternalBackupError(f"Backup failed: {e}") from e


def _enforce_retention(target_dir: Path, max_count: int, backup_type: str) -> None:
    """Enforce retention policy by removing oldest backups of the same type."""
    pattern = f"*{backup_type}_*.db"
    backups = sorted(target_dir.glob(pattern), key=lambda p: p.stat().st_mtime)

    if len(backups) > max_count:
        to_remove = backups[: len(backups) - max_count]
        for backup in to_remove:
            try:
                # Also remove associated manifest
                manifest = backup.with_suffix(".json")
                backup.unlink()
                if manifest.exists():
                    manifest.unlink()
                logger.info("Removed old %s backup: %s", backup_type, backup.name)
            except OSError as e:
                logger.warning("Failed to remove old backup %s: %s", backup.name, e)


def create_recovery_package(config: ExternalBackupConfig) -> Dict[str, Any]:
    """Create a recovery package with application code and configuration.

    Returns:
        Dict with package metadata
    """
    project_root = _get_project_root()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    package_name = f"recovery_package_{timestamp}.tar.gz"
    package_path = config.recovery_path / package_name

    # Files/directories to include (only those that exist)
    include_candidates = [
        "app/",
        "alembic/",
        "config/",
        "docs/",
        "ops/",
        "deploy/",
        "requirements.txt",
        "requirements-dev.txt",
        "VERSION.txt",
        "README.md",
        "CHANGELOG.md",
        "INICIAR_LOCAL.ps1",
        "TESTAR.ps1",
        "pytest.ini",
        "docker-compose.yml",
        "Dockerfile",
        "alembic.ini",
    ]

    # Files/directories to exclude
    exclude_patterns = [
        "__pycache__",
        ".pytest_cache",
        ".venv",
        "venv",
        ".git",
        "backups",
        "data",
        "*.log",
        "*.tmp",
        "*.pyc",
        ".env",
        "*.db",
    ]

    def should_exclude(rel_path: Path) -> bool:
        """Check if a path should be excluded."""
        parts = rel_path.parts
        # Check directory names
        for part in parts:
            if part in ("__pycache__", ".pytest_cache", ".venv", "venv", ".git", "backups", "data"):
                return True
        # Check file extensions/names
        name = rel_path.name
        if name.endswith((".log", ".tmp", ".pyc", ".db")) or name == ".env":
            return True
        return False

    logger.info("Creating recovery package: %s", package_path)

    try:
        with tarfile.open(package_path, "w:gz") as tar:
            for pattern in include_candidates:
                source = project_root / pattern.rstrip('/')
                if not source.exists():
                    continue
                if source.is_dir():
                    for file_path in source.rglob("*"):
                        if file_path.is_file():
                            rel_path = file_path.relative_to(project_root)
                            if not should_exclude(rel_path):
                                tar.add(file_path, arcname=rel_path)
                elif source.is_file():
                    rel_path = source.relative_to(project_root)
                    if not should_exclude(rel_path):
                        tar.add(source, arcname=rel_path)

    except Exception as e:
        if package_path.exists():
            package_path.unlink()
        raise ExternalBackupError(f"Failed to create recovery package: {e}") from e

    # Verify package
    if not package_path.exists():
        raise ExternalBackupError("Recovery package was not created")

    size = package_path.stat().st_size
    sha256 = _sha256_file(package_path)
    logger.info("Recovery package created: %s (%d bytes)", package_name, size)

    # Create manifest
    manifest = {
        "version": _get_git_version(project_root),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "package_type": "recovery",
        "package_file": package_name,
        "size_bytes": size,
        "sha256": sha256,
        "includes": include_candidates,
        "excludes": exclude_patterns,
        "note": "Does not include .env, databases, caches, or virtual environments. "
                "Credentials must be reconfigured on recovery.",
    }
    manifest_path = package_path.with_suffix(".json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    return {
        "status": "success",
        "package_path": str(package_path),
        "manifest_path": str(manifest_path),
        "size_bytes": size,
        "sha256": sha256,
    }


def check_network_share(path: str) -> Dict[str, Any]:
    """Check if a network share is accessible."""
    try:
        p = Path(path)
        if not p.exists():
            return {"accessible": False, "error": "Path does not exist"}
        # Try to write a test file
        test_file = p / ".write_test"
        test_file.write_text("test")
        test_file.unlink()
        return {"accessible": True, "path": str(p)}
    except Exception as e:
        return {"accessible": False, "error": str(e)}


def backup_to_network_share(
    config: ExternalBackupConfig,
    source_db: Path,
    network_path: str,
    backup_type: str = "daily",
) -> Dict[str, Any]:
    """Backup to a network share with validation.

    Network failure does not affect local backups or application.
    """
    share_check = check_network_share(network_path)
    if not share_check["accessible"]:
        logger.warning("Network share not accessible: %s", share_check.get("error"))
        return {
            "status": "skipped",
            "reason": "network_unavailable",
            "detail": share_check.get("error"),
        }

    # Create a temporary local backup first
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / f"{source_db.stem}_{backup_type}.db"

        try:
            _copy_consistent_sqlite(source_db, tmp_path)
            if not _validate_sqlite_backup(tmp_path):
                raise ExternalBackupError("Local validation failed before network copy")

            # Copy to network
            network_dest = Path(network_path) / f"{source_db.stem}_{backup_type}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.db"
            network_dest.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(tmp_path, network_dest)

            # Verify network copy
            if not _validate_sqlite_backup(network_dest):
                raise ExternalBackupError("Network copy failed validation")

            sha256 = _sha256_file(network_dest)
            size = network_dest.stat().st_size

            logger.info("Network backup successful: %s", network_dest)

            return {
                "status": "success",
                "backup_path": str(network_dest),
                "size_bytes": size,
                "sha256": sha256,
                "backup_type": backup_type,
            }

        except Exception as e:
            logger.error("Network backup failed: %s", e)
            return {
                "status": "failed",
                "reason": "network_backup_error",
                "detail": str(e),
            }


def get_backup_status(config: ExternalBackupConfig) -> Dict[str, Any]:
    """Get status of all external backups."""
    status = {
        "base_path": str(config.base_path),
        "daily": _list_backups(config.daily_path),
        "weekly": _list_backups(config.weekly_path),
        "pre_migration": _list_backups(config.pre_migration_path),
        "recovery": _list_backups(config.recovery_path),
        "disk_space": _get_disk_space(config.base_path),
    }
    return status


def _list_backups(dir_path: Path) -> List[Dict[str, Any]]:
    """List backup files in a directory."""
    if not dir_path.exists():
        return []
    backups = []
    for f in sorted(dir_path.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
        stat = f.stat()
        manifest = f.with_suffix(".json")
        manifest_data = {}
        if manifest.exists():
            try:
                manifest_data = json.loads(manifest.read_text(encoding="utf-8"))
            except Exception:
                pass
        backups.append({
            "file": f.name,
            "size_bytes": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "manifest": manifest_data,
        })
    return backups


def _get_disk_space(path: Path) -> Dict[str, Any]:
    """Get disk space for a path."""
    try:
        usage = shutil.disk_usage(path)
        return {
            "total_bytes": usage.total,
            "free_bytes": usage.free,
            "used_bytes": usage.used,
            "free_percent": round(usage.free / usage.total * 100, 1),
        }
    except Exception as e:
        return {"error": str(e)}


def run_full_backup_cycle(
    source_db: Path,
    config: ExternalBackupConfig,
    backup_type: str = "daily",
    network_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Run a complete backup cycle: local + optional network + recovery package.

    Returns consolidated results.
    """
    results = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database_backup": None,
        "network_backup": None,
        "recovery_package": None,
        "status": "partial",
    }

    # 1. Local database backup
    try:
        results["database_backup"] = create_database_backup(config, source_db, backup_type)
    except ExternalBackupError as e:
        results["database_backup"] = {"status": "failed", "error": str(e)}
        logger.error("Database backup failed: %s", e)

    # 2. Network backup (optional, non-blocking)
    if network_path:
        results["network_backup"] = backup_to_network_share(config, source_db, network_path, backup_type)

    # 3. Recovery package (weekly only to save space)
    if backup_type == "weekly":
        try:
            results["recovery_package"] = create_recovery_package(config)
        except ExternalBackupError as e:
            results["recovery_package"] = {"status": "failed", "error": str(e)}
            logger.error("Recovery package failed: %s", e)

    # Overall status
    db_status = results["database_backup"].get("status") if results["database_backup"] else "failed"
    results["status"] = "success" if db_status == "success" else "failed"

    return results