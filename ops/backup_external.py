from __future__ import annotations

import argparse
from pathlib import Path

from app.core.external_backup import ExternalBackupConfig, create_database_backup


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup externo validado do Clichê Control")
    parser.add_argument("--destination", required=True, help="Pasta em unidade externa ou compartilhamento autorizado")
    parser.add_argument("--type", choices=("daily", "weekly", "pre-migration"), default="daily")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    source = root / "data" / "cliche_next.db"
    if not source.is_file():
        parser.error(f"Banco não encontrado: {source}")

    config = ExternalBackupConfig(Path(args.destination))
    result = create_database_backup(config, source, args.type)
    print(f"Status: {result['status']}")
    print(f"Arquivo: {result['backup_path']}")
    print(f"Manifesto: {result['manifest_path']}")
    print(f"Tamanho: {result['size_bytes']} bytes")
    print(f"SHA-256: {result['sha256']}")
    return 0 if result.get("status") == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
