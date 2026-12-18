from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "cliche_next.db"
BACKUPS = ROOT / "backups"


def create_local_backup(source: Path = SOURCE, backups: Path = BACKUPS) -> Path:
    """Create and validate an atomic SQLite snapshot without mutating the source."""
    source = Path(source)
    backups = Path(backups)
    if not source.is_file():
        raise FileNotFoundError(f"Banco local não encontrado: {source}")
    backups.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = backups / f"cliche-control-local-{stamp}.db"
    temp = backups / f".{target.name}.tmp"
    if target.exists() or temp.exists():
        raise FileExistsError(f"Destino de backup já existe: {target}")
    try:
        # mode=ro + query_only prevent accidental writes to the operational DB.
        uri = f"file:{source.resolve().as_posix()}?mode=ro"
        src = sqlite3.connect(uri, uri=True, timeout=30)
        dst = sqlite3.connect(temp, timeout=30)
        try:
            src.execute("PRAGMA query_only=ON")
            src.backup(dst)
            integrity = dst.execute("PRAGMA integrity_check").fetchone()[0]
            fk_violations = dst.execute("PRAGMA foreign_key_check").fetchall()
            if integrity != "ok" or fk_violations:
                raise RuntimeError(
                    f"Backup inválido: integrity_check={integrity}; "
                    f"foreign_key_violations={len(fk_violations)}"
                )
        finally:
            dst.close()
            src.close()
        os.replace(temp, target)
        return target
    except Exception:
        temp.unlink(missing_ok=True)
        raise


def main() -> int:
    try:
        target = create_local_backup()
    except FileNotFoundError as exc:
        print(exc)
        return 2
    print(f"Backup local criado e validado: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
