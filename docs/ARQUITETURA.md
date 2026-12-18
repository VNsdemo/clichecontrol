# Arquitetura do Clichê Control 4.0.0

A versão entregue usa uma aplicação integrada, sem frontend separado, Electron ou sincronização offline:

- **Interface:** HTML, CSS e JavaScript servidos em `app/static/` pela própria API.
- **API e domínio:** FastAPI, validação de entrada, controle de acesso e serviços de estoque.
- **Persistência:** SQLAlchemy 2; SQLite para instalação local de uma estação e PostgreSQL 16 para servidor multiusuário.
- **Migrações:** Alembic na implantação PostgreSQL.

A versão local abre no navegador em `http://127.0.0.1:8000`. O acesso web compartilhado exige servidor PostgreSQL, proxy HTTPS e implantação pela TI. Não há aplicativo Electron/EXE nem operação offline nesta entrega.

A unidade de estoque é a placa física. O código técnico identifica o item; a pasta identifica o jogo físico; o vínculo placa↔código mantém a associação específica. Custódia e disponibilidade são estados distintos.

As regras de negócio detalhadas estão em `ARCHITECTURE.md`, `OPERATING_RULES.md` e `GUIA_OPERACIONAL.md`.
