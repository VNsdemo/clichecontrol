from __future__ import annotations

import argparse
import getpass
import json
from pathlib import Path

from sqlalchemy import select

from app.core.database import Base, engine, SessionLocal
from app.core.config import settings, validate_settings
from app.core.security import hash_password
from app.models import User


def create_admin():
    validate_settings()
    if settings.environment != "production":
        Base.metadata.create_all(engine)
    username = input("Usuário administrativo: ").strip().lower()
    full_name = input("Nome completo: ").strip()
    password = getpass.getpass("Senha (mínimo 12 caracteres): ")
    confirm = getpass.getpass("Confirme a senha: ")
    if password != confirm:
        raise SystemExit("As senhas não coincidem.")
    if not username or not full_name:
        raise SystemExit("Usuário e nome completo são obrigatórios.")
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == username)):
            raise SystemExit("Usuário já cadastrado.")
        db.add(User(username=username, full_name=full_name,
                    password_hash=hash_password(password), role="admin"))
        db.commit()
    print("Administrador criado.")


def import_source_snapshots(dbftp_path: str, cliches_path: str, username: str):
    """Import the two official source workbooks into a fresh PostgreSQL instance.

    The functions are hash-idempotent: executing this command again with the same
    original workbooks does not duplicate the source batches.
    """
    validate_settings()
    from app.services.dbftp import import_dbftp, import_cliches_sequence

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username.strip().lower()))
        if not user or not user.active or user.role != "admin":
            raise SystemExit("Informe um usuário ADM ativo já criado nesta instalação.")
        dbftp_file = Path(dbftp_path)
        cliches_file = Path(cliches_path)
        if not dbftp_file.is_file():
            raise SystemExit(f"Arquivo DBFTP não encontrado: {dbftp_file}")
        if not cliches_file.is_file():
            raise SystemExit(f"Arquivo Cliches.xlsx não encontrado: {cliches_file}")
        result_dbftp = import_dbftp(db, dbftp_file.read_bytes(), dbftp_file.name, user, None)
        result_cliches = import_cliches_sequence(db, cliches_file.read_bytes(), cliches_file.name, user, None)
        print(json.dumps({"dbftp": result_dbftp, "cliches": result_cliches}, ensure_ascii=False, indent=2, default=str))


def main():
    parser = argparse.ArgumentParser(description="Ferramentas administrativas do Clichê Control 4.8.1")
    parser.add_argument(
        "command",
        choices=["create-admin", "create-schema", "import-legacy-catalog", "import-source-snapshots"],
    )
    parser.add_argument("--source", help="Caminho para o banco SQLite da versão antiga 2.3.2")
    parser.add_argument("--dbftp", help="Caminho do arquivo original DBFTP.xlsx")
    parser.add_argument("--cliches", help="Caminho do arquivo original Cliches.xlsx")
    parser.add_argument("--username", help="Usuário ADM responsável pela importação das fontes")
    args = parser.parse_args()

    if args.command == "create-admin":
        create_admin()
    elif args.command == "create-schema":
        if settings.environment == "production":
            raise SystemExit("Em produção use Alembic; create-schema é bloqueado.")
        validate_settings()
        Base.metadata.create_all(engine)
        print("Schema criado.")
    elif args.command == "import-legacy-catalog":
        if not args.source:
            raise SystemExit("Informe --source com o caminho do banco 2.3.2.")
        validate_settings()
        from app.services.legacy_migration import import_legacy_catalog
        if settings.environment != "production":
            Base.metadata.create_all(engine)
        with SessionLocal() as db:
            result = import_legacy_catalog(db, args.source)
        print(result)
    elif args.command == "import-source-snapshots":
        missing = [name for name, value in (("--dbftp", args.dbftp), ("--cliches", args.cliches), ("--username", args.username)) if not value]
        if missing:
            raise SystemExit("Parâmetros obrigatórios: " + ", ".join(missing))
        import_source_snapshots(args.dbftp, args.cliches, args.username)


if __name__ == "__main__":
    main()
