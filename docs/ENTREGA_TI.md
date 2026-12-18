# Entrega para TI — Clichê Control 4.0.0

Este pacote contém a aplicação funcional, a base SQLite local já preenchida com as fontes reais, os snapshots originais, o importador idempotente para PostgreSQL, migrações Alembic, Docker Compose, rotinas de backup e documentação operacional.

## Cenários

- **Estação local / homologação:** instalação Windows com Python 3.12 ou 3.13, SQLite incluído e navegador local. Uma estação por banco SQLite.
- **Uso simultâneo na LAN:** implantação central PostgreSQL 16 via Docker Compose, HTTPS e proxy reverso gerenciados pela TI. As estações acessam pelo navegador.

Não existe instalador Electron/EXE, banco SQLite compartilhado na LAN ou modo offline com sincronização.

## Checklist TI

1. Revisar `docs/IMPLANTACAO_REDE.md` e `.env.production.example`.
2. Criar segredos de produção e configurar DNS/HTTPS/proxy.
3. Subir a stack PostgreSQL e criar a primeira conta ADM.
4. Importar os snapshots DBFTP e Cliches.xlsx usando `ops/importar-fontes-postgres.ps1` (idempotente por hash).
5. Homologar contas ADM/Operador, permissões, importações, revisões, movimentações, dano e regravação.
6. Configurar backup externo e executar teste de restauração.
7. Liberar uso corporativo somente depois de validar o servidor e o processo físico com a área responsável.

A implantação Docker/PostgreSQL e a rede PP Print não foram executadas nesta bancada; consulte `docs/VALIDATION_4_0_0.md` para os testes realmente feitos.

## Backup local e cópia externa

Na estação SQLite, `ops\backup-local.ps1` cria um snapshot local consistente. Para uma segunda cópia em unidade removível ou compartilhamento autorizado, use: 

```powershell
.\ops\BACKUP_EXTERNO.ps1 -DestinationPath "E:\Backups\ClicheControl" -BackupType daily
```

A rotina cria cópia via API SQLite, valida `integrity_check` e `foreign_key_check`, grava manifesto JSON com SHA-256 e aplica retenção diária/semanal/pré-migração. O destino deve estar conectado e ter espaço suficiente. A execução é manual; a TI ainda precisa definir e agendar a política corporativa, restringir acesso ao destino e realizar restauração de teste. O sistema não presume letra de unidade nem cria tarefa agendada sem decisão da TI.
