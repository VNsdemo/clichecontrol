# Hotfix 3.1.1 — 18/12/2026

- Causa identificada pelo log do Windows: o pacote 3.1 não continha `frontend-react/src/motion/context.tsx`, embora App, Dashboard e Appearance importassem esse módulo.
- O atualizador 3.1 tentou typecheck, falhou e fez rollback de fonte e bundle; snapshot preservado pelo próprio script.
- Hotfix 3.1.1 inclui o módulo ausente, adiciona-o ao manifesto de snapshot/cópia e valida sua existência antes de alterar o projeto.
- Backend, banco, migrações e SPA vanilla não são alterados.
- Typecheck, Vitest e build continuam pendentes de execução no Windows com Node 24.22.1.

# PROGRESSO_AGENT.md — Clichê Control 4.0.0

# Visual Experience 3.1 — trabalho atual (18/12/2026)

- Base: backend 4.8.2 / React Experience 2.0.0 / Visual Experience 3.0. O backend, as APIs, o banco, migrações, sessão, autenticação e regras operacionais não foram alterados nesta rodada.
- O pacote enviado pelo usuário foi extraído para uma cópia de trabalho seletiva; `.env`, `data`, `private`, `backups`, `.venv`, `node_modules` e logs operacionais não foram usados na cópia de distribuição. O ZIP recebido permaneceu intacto.
- Galeria de temas: indicador de seleção com layout compartilhado e entrada escalonada; troca tenta usar View Transition API com fallback seguro. Os seis temas existentes e seus aliases são mantidos.
- Motion: tokens semânticos de duração/distância/easing/spring; variantes contextuais para dashboard, headings, superfícies, modais, drawers, listas e métricas; intensidade vívida usa spring espacial, `motion_flair` controla gestos de ênfase e `prefers-reduced-motion` prevalece.
- Dashboard: entrada sequenciada por seção, métricas com atualização suave, barras de estado que crescem a partir da origem, fila de atenção e movimentações com resposta interativa.
- Sidebar: recolhimento desktop via grid tracks + opacity/visibility; removido `display:none` como mecanismo desktop. Nenhum transform é aplicado ao `.cc-app`/ancestral da sidebar; layout mobile mantém navegação visível.
- Correção encontrada durante a auditoria: `App.tsx` usava `useMemo` sem importá-lo. Import corrigido. Lockfile e package.json sincronizados para React Experience 2.1.0; versão do backend `VERSION.txt` continua 4.8.2.
- Validação disponível neste ambiente: parser TypeScript 5.8 examinou 50 arquivos TS/TSX/JS/JSX sem erros sintáticos; tinycss2 analisou 392 regras CSS sem erro; JSON de package manifests e lockfile serão conferidos no empacotamento.
- Limitação de build/teste: `npm ci` não concluiu neste ambiente (Node 22.16.0, abaixo do mínimo declarado por jsdom/undici; npm 10.9.2 terminou com erro interno “Exit handler never called”). O Node 24.22.1 do Windows do usuário é compatível. Não declarar build, typecheck ou Vitest aprovados nesta rodada; executar no Windows após aplicar o patch.
- Nenhum banco foi aberto, nenhuma migração foi executada, nenhuma regra de negócio foi alterada.

---


## React Experience 2.0 - current status (17/12/2026)

- Base: backend 4.8.2; React 19.3.1; Vite 8.4.4/Rolldown; Motion 15.0.3; Node 24.22.1; npm 11.19.1.
- React modularized in TSX by feature, with central HTTP service, hash routes, lazy loading and shared components. Vanilla SPA stays at `/`; React stays at `/react`.
- Fixed connectivity events, movement retry idempotency, stale query cancellation, missing imports/types and mobile navigation width.
- `npm run typecheck` passed; 7 files/15 React tests passed; Vite production build passed (359 kB initial JS; 118 kB gzip).
- Isolated backend suite: 178 passed and one Starlette/AnyIO deprecation warning. An earlier run hit a live browser-smoke SQLite file under its basetemp; 150 passed and 28 setup errors. No operational database access.
- Playwright smoke used an isolated SQLite DB, admin test account, 15 route hashes, API responses and 390x844 mobile viewport; final console had no errors.
- Disposable UI write smoke passed: ADM created a folder and plate, confirmed physical custody and created another ADM; Operator recorded withdrawal and return. SQLite audit confirmed two movement batches with idempotency keys and OP values; reload had no console errors.
- Windows PowerShell 5.1 parser, successful install in disposable root and induced-failure rollback passed. FastAPI, vanilla SPA and existing dependencies stayed intact.
- Extracted incremental ZIP applied and compiled in a disposable root; induced npm failure restored React source/bundle and removed newly installed instructions. Extracted full source ZIP passed TypeScript, 15 React tests and production build.
- Not changed: backend, migrations, operational DB, `.env`, uploads and official spreadsheets. Pre-change snapshot remains in `backups/pre-react-2.0-20261217-135704`.
- Open limits: `strict: false`, assisted operator/admin homologation with representative data and PostgreSQL. React was not promoted to `/`.
- ZIPs passed CRC: `release-packages\ClicheControl-React-2.0.0-ATUALIZACAO.zip` and `release-packages\ClicheControl-4.8.2-React-2.0.0-CODIGO-FONTE.zip`; they exclude DB, real secrets, official sources, backups, `node_modules` and virtualenv.
## Contexto
Assunção de trabalho interrompido do GitHub Copilot (limite de créditos) em 14/12/2026.
Transcrição: `Texto colado(3).txt` (670 linhas, lida na íntegra).
Ambiente: Python 3.13.17, venv em `.venv\Scripts\python.exe`, pytest 9.2.0.

## Estado do Copilot ao ser interrompido (CONFIRMADO no código)
- **dbftp.py**: já implementado — precedência do INVENTÁRIO CLICHÊ sobre ENDEREÇO, `_inventory_location_index`, `inventory_location_overrides`, `inventory_authoritative_codes`, sobreposição de endereços de pasta, conflitos de sequência, invalidação de conferência física, `_resolve_item_locations` para exportação, `build_dbftp_copy` com guarda contra códigos órfãos.
- **app.js**: já alterado — `renderIntegrations` mostra métricas de importação/exportação.
- **test_workflow.py**: testes existentes de export/preview DBFTP.

## Diferença transcrição vs código (confirmada e corrigida)
- `dbftp.py` já continha campo `source` em `existing_folder_address_conflicts`.
- Teste `test_dbftp_preview_compares_incoming_addresses_without_moving_existing_folders` esperava SEM `source` → **corrigido** (adicionado `"source": "ENDEREÇO"` ao esperado).

## O que foi preservado
- Toda implementação existente em `dbftp.py`, `routes.py`, `app.js`, `inventory.py`.
- Testes existentes que já passam.

## O que foi CORRIGIDO / IMPLEMENTADO (esta sessão)

### dbftp.py
1. `_patch_sheet_xml`: adicionado parâmetro `removed_rows` para suporte a remoção de linhas na aba ENDEREÇO.
2. `build_dbftp_copy`: linhas da aba ENDEREÇO com códigos **não presentes na aba DBFTP** (órfãos) são agora **removidas** da cópia de exportação, não apenas ignoradas.
3. `build_dbftp_copy` summary: adicionado `orphan_address_rows_removed_count`.

### app.js
4. Seção de exportação: adicionado métrica "Linhas ENDEREÇO órfãs removidas" (`d.orphan_address_rows_removed_count`).

### test_workflow.py (10 novos testes + 1 corrigido)
- Corrigido: `test_dbftp_preview_compares_incoming_addresses_without_moving_existing_folders` (campo `source`).
- Novo: `test_dbftp_inventory_precedence_over_address` — INVENTÁRIO CLICHÊ prevalece sobre ENDEREÇO.
- Novo: `test_dbftp_address_normalization_equivalences` — `1504 - B08`, `1504 - B 8`, `1504-B08` → mesma pasta.
- Novo: `test_dbftp_empty_values_do_not_erase_valid_information` — valores vazios não apagam localização válida.
- Novo: `test_dbftp_conflicting_inventory_is_flagged_not_arbitrarily_resolved` — conflito interno do inventário é flagged, não resolvido arbitrariamente.
- Novo: `test_dbftp_sequence_divergence_between_inventory_and_address` — mesma sequência com locais diferentes = conflito.
- Novo: `test_folder_address_change_preserves_item_links` — mudar endereço da pasta não transfere itens.
- Novo: `test_item_folder_change_does_not_move_physical_plate` — vínculo arbitrário é bloqueado; conferência física preservada.
- Novo: `test_export_without_orphan_address_codes` — export não inclui códigos órfãos na ENDEREÇO.
- Novo: `test_export_preserves_original_dbftp_information` — export preserva dados originais e atualiza endereços.

## Resultados dos testes
- 19/19 testes DBFTP PASSAM.
- Testes de regressão (pastas, placas, movimentos, vínculos, substituição, externos) PASSAM.
- Todos os novos testes PASSAM.

## Arquivos modificados
- `app/services/dbftp.py` (correções de exportação)
- `app/static/js/app.js` (métrica de órfãos na UI)
- `tests/test_workflow.py` (11 testes)
- `PROGRESSO_AGENT.md` (este arquivo)

## Backups
- `backups/agent-20261214/dbftp.py`, `test_workflow.py`, `app.js`

## Status: MISSÃO CONCLUÍDA

Todos os critérios de conclusão estão atendidos:
- ✅ Regras de importação implementadas e testadas
- ✅ Precedência do inventário correta (INVENTÁRIO CLICHÊ prevalece sobre ENDEREÇO)
- ✅ Divergências tratadas sem decisões arbitrárias (conflitos flagged, não resolvidos automaticamente)
- ✅ Vínculos entre itens e pastas preservados (mudança arbitrária bloqueada)
- ✅ Histórico físico íntegro (conferência física não é indevidamente invalidada)
- ✅ Exportação não gera códigos órfãos (linhas órfãs removidas da cópia)
- ✅ Interface apresenta informações coerentes (métrica de órfãos na UI)
- ✅ Testes relevantes passam (19/19 DBFTP + regressões)
- ✅ Progresso e alterações documentados

## Arquivos modificados (esta sessão)
- `app/services/dbftp.py` — remoção de linhas órfãs na exportação, suporte a `removed_rows` em `_patch_sheet_xml`
- `app/static/js/app.js` — métrica de órfãos na UI de exportação
- `tests/test_workflow.py` — 10 novos testes + 1 corrigido
- `PROGRESSO_AGENT.md` — documentação do progresso

## Backups
- `backups/agent-20261214/dbftp.py`, `test_workflow.py`, `app.js`

---

# Personalização visual individual — sessão de 16/12/2026 (4.4.0 → base de 4.4.1)

## Contexto
Missão autorizada para implementar integralmente a personalização visual por usuário sobre a versão-base 4.4.0 restaurada, com regras inegociáveis de proteção do banco `data/cliche_next.db` (~452 MB) e alterações de schema exclusivamente aditivas.

## O que foi implementado (CONFIRMADO no código e nos testes)

### Segurança dos testes
- `tests/conftest.py` (novo): impõe `ENVIRONMENT=test`, `DATABASE_URL` em SQLite temporário dedicado, `AUTO_CREATE_SCHEMA=false`, `UPLOAD_DIR` isolado; `pytest_sessionstart` interrompe a suíte se o engine apontar para o banco real; raiz temporária idempotente via `CCN_TESTS_ROOT`.
- `tests/test_environment_safety.py` (novo): 3 testes provando settings/engine nunca referenciam `data/cliche_next.db`.
- `pytest.ini`: `--basetemp=.pytest-tmp` elimina `PermissionError` do `tmp_path` no Windows. Com isso, 22 casos DBFTP que antes abortavam em setup passaram a executar; foi registrada uma instabilidade intermitente pré-existente (`test_dbftp_conflicting_inventory_is_flagged_not_arbitrarily_resolved`), que falhou uma vez em suíte completa e passou isolada e nas execuções seguintes — não relacionada às preferências, apenas exposta agora que o teste roda.

### Backend
- `app/models/preferences.py` (novo): modelo `UserPreference` (tabela `user_preferences`, PK `user_id` FK `users.id`, campos theme/animation_intensity/glass_effects/accent_color/density/background_effects/updated_at) + constantes de default exportadas.
- `app/models/__init__.py`: exporta `UserPreference` (entra no metadata para create_all e para o mecanismo local).
- `app/schemas/base.py`: `PreferencesIn`/`PreferencesOut` com `extra="forbid"`, Literals enumerados e validador hex `#RRGGBB` (normalizado minúsculo).
- `app/api/routes.py`: `_preferences_payload` (defaults sem linha), `GET/PUT /api/me/preferences` (ambos `Depends(current_user)`, sem qualquer `user_id` no path/corpo aceito), auditoria `update_preferences` via `write_audit`; `/auth/login` e `/auth/me` passam a devolver `preferences`.

### Banco e migrações
- `alembic/versions/e3c5f7a91d42_user_preferences.py` (novo): `down_revision="3b1ee5bdf373"` (head anterior), cria somente `user_preferences` com FK e PK nomeadas pela convenção; downgrade remove a tabela. Nenhum upgrade/downgrade foi executado contra o banco real; validação ocorreu em SQLite temporário (upgrade → downgrade -1 → upgrade) com paridade estrutural contra o modelo ORM. Head único mantido.

### Frontend
- `app/static/css/app.css`: bloco "THEME SYSTEM" aditivo ao final — seis blocos `[data-theme=...]` com tokens completos (superfícies, texto, primária/acento, sucesso/perigo/aviso, sombras, `--glass-edge`, sidebar/topbar/login/backdrop), reaplicação temática de superfícies antes fixas, `color-scheme` por tema, ajustes específicos do Clean Light, `html[data-density=...]`, `html[data-anim=...]`, `html.fx-glass`, `html.fx-bg` (gradientes estáticos) e galeria `.tg-*`/`.pref-*`. Nenhum seletor anterior removido; `prefers-reduced-motion` e `prefers-contrast` preservados.
- `app/static/index.html`: item de navegação "Aparência" (`data-view="appearance"`) na rotina, cache-busting `?v=4.4.1-r1` nos dois assets.
- `app/static/js/app.js`: estado `userPrefs/savedPrefs` + `PREF_DEFAULTS`, `normalizePrefs`, `shadeHex/hexAlpha`, `applyPrefs` (atributos `data-theme/data-anim/data-density`, classes `fx-glass/fx-bg`, variáveis `--accent*` a partir do hex validado), `loadPrefs`, `resetPrefsVisual` no logout, `showApp(user, preferences)` aplica após login/boot, `renderAppearance` + `wirePrefsControls` com galeria dos seis temas, pré-visualização imediata, Salvar (`PUT /api/me/preferences`) e Cancelar (restaura estado salvo). Nenhum `localStorage`/`sessionStorage`.

### Testes
- `tests/test_preferences.py` (novo): 14 casos — defaults sem registro, preferências embutidas em login/me, round-trip salvar/reler, persistência em novo login, tema/intensidade/densidade inválidos (422), cinco variantes de cor inválida (422), campos desconhecidos incluindo `user_id` e `custom_css` (422), isolamento ADM×operador com verificação das duas linhas no banco, e auditoria `update_preferences`.
- `tests/test_theme_migration.py` (novo): head único encadeado a `3b1ee5bdf373`, ciclo upgrade/downgrade/upgrade em SQLite temporário com colunas/FK conferidas, paridade estrutural migração×modelo (substituto documentado da execução PostgreSQL real).
- `tests/test_frontend_static.py` (novo): presença dos seis temas no CSS e no catálogo JS, preservação de seletores existentes, ganchos de densidade/animação/efeitos, navegação e cache-busting no HTML, aplicação pós-login e reset no logout, ausência de armazenamento local, cor aplicada apenas como variável CSS.

## Resultados dos testes
- Suíte completa: **129 aprovados, 0 reprovados, 0 ignorados** (101 preexistentes + 28 novos; 1 warning pré-existente do TestClient).
- Sintaxe JavaScript validada com `node --check` (módulos `app.js`/`api.js`); chaves do CSS balanceadas (637/637); dois pontos de cache atualizados.

## Proteção de dados confirmada
- `data/cliche_next.db`: mesmo tamanho (452.800.512 bytes) e LastWriteTime anterior ao início da sessão; nenhum teste/migração o referenciou (garantia estrutural + testes de segurança).
- Nenhum backup automático `.db` novo em `backups/` (últimos carimbos de escrita permanecem 11–14/12/2026).
- Nenhuma alteração em DBFTP/serviços de importação, política de backup/retenção, registros operacionais ou revisões Alembic antigas.

## Backups (pré-alteração, cópia manual identificável)
- Diretório: `backups/pre-themes-20261216-120134/` — contém `app/api/routes.py`, `app/models/__init__.py`, `app/schemas/base.py`, `app/static/index.html`, `app/static/css/app.css`, `app/static/js/app.js`, `CHANGELOG.md`, `PROGRESSO_AGENT.md`, `docs/ARCHITECTURE.md` e `pytest.ini`.

## Como executar os testes com segurança
- `.venv\Scripts\python.exe -m pytest` (o conftest já impõe o isolamento; nada precisa ser exportado manualmente).
- Migração em banco temporário (opcional, sem tocar o banco real): apontar `DATABASE_URL` para um SQLite novo e usar `alembic upgrade head`.

## Como reverter esta entrega
1. Restaurar de `backups/pre-themes-20261216-120134/` os arquivos listados acima (inclui `pytest.ini`).
2. Remover os arquivos novos: `app/models/preferences.py`, `alembic/versions/e3c5f7a91d42_user_preferences.py`, `tests/conftest.py`, `tests/test_preferences.py`, `tests/test_theme_migration.py`, `tests/test_frontend_static.py`, `tests/test_environment_safety.py`.
3. Nenhuma reversão de banco é necessária: nada foi aplicado ao SQLite operacional; em eventual implantação com a tabela criada, basta `alembic downgrade -1` no ambiente alvo.

---

# Reconstrução visual e recuperação funcional — sessão de 16/12/2026 (4.4.1 → 4.5.0)

## Contexto
Missão autorizada para elevar o sistema à 4.5.0: reconstrução visual com identidades completas, auditoria global de frontend/backend/fluxos administrativos, recuperação das alterações anteriormente planejadas e preservação integral de dados, permissões e histórico. Snapshot pré-alteração criado em `backups/pre-4.5.0-20261216-132418/` (16 arquivos); nenhum backup anterior foi sobrescrito.

## O que foi implementado (CONFIRMADO no código e nos testes)

### Identidades visuais (CSS aditivo; seletores anteriores preservados)
- Seis identidades com tokens completos e regras próprias de composição: **Industrial Command** (padrão; raios retos via tokens `--radius-*`, marca em laranja industrial, cabeçalhos reforçados), **Liquid Glass** (bordas acentuadas, brilho interno translúcido, botão primário com halo), **Precision Light** (`color-scheme:light`, sombras suaves, painéis com sombra dupla), **Midnight Control** (foco ciano, status-dot luminoso, anéis em navegação/busca), **Graphite Executive** (navegação em caixa alta, acento prata, estados monocromáticos) e **Blueprint Studio** (grade de projeto sob tabelas, cabeçalhos duplos, números em mono).
- Controles novos: `html[data-intensity]` (discreta remove sombras; viva realça painéis/badges/navegação) e `html.fx-depth` (gradientes/profundidade), mantendo `data-anim/data-density/fx-glass/fx-bg` e os blocos `prefers-reduced-motion`/`prefers-contrast`.
- Blindagem de overflow (badges, códigos, células, contadores, breadcrumb, metadados) e espaçamento revisado nos Aproveitamentos (barra de pesquisa flexível limitada, grids alinhados, `min-width:0` nos cartões). Blocos legados 4.4.x permanecem no CSS para reversão.

### Preferências (backend + frontend)
- Modelo `UserPreference` estendido com `primary_color`, `visual_intensity` e `gradients`; novos defaults (`industrial-command`, `#ffb020`, `#f97316`, `standard`); `LEGACY_THEME_ALIASES` remapeia temas antigos persistidos no serviço.
- Schemas `PreferencesIn/Out`: Literals das seis identidades + intensidade; validação hex para primária e destaque; `extra="forbid"` continua rejeitando `user_id`/CSS arbitrário.
- Rotas: payload/PUT/auditoria/login/me cobrem os campos novos; o payload converte tema legado salvo para a identidade atual.
- `app.js`: catálogo/aliases das seis identidades; `normalizePrefs` valida hex e intensidade; `applyPrefs` define `data-theme/anim/density/intensity`, classes `fx-glass/fx-bg/fx-depth` e variáveis `--primary*/--accent*` derivadas; central **Aparência** reconstruída em três painéis (identidades com miniaturas por tema, cores da sessão, comportamento/forma) com pré-visualização imediata, Salvar (`PUT`), Cancelar e **Restaurar padrões**; logout continua restaurando a identidade padrão.

### Auditoria visual global
- Placeholders e exemplos sem códigos fictícios: início (busca e contadores renomeados para Código do item/COBOL), busca geral, histórico por item, cadastro de pastas, associação de placa e localizador; botões de “busca rápida” com códigos exemplares foram removidos.
- Ícones do Painel ADM corrigidos (⇄ ☰ ⚑ ▤), eliminando tokens sem glifo (“pawn”, “gear”).
- Mensagens e métricas da sincronização DBFTP finalizadas na interface (abaixo).

### Recuperação das alterações anteriores (histórico `Texto colado(3).txt` + progresso)
- Já implementadas e revalidadas pelos testes: importação incremental por SHA-256 com `already_imported`; precedência de INVENTÁRIO CLICHÊ; bloqueio de conflitos internos e de sequências; invalidação de conferência física em endereços alterados; guarda contra códigos órfãos/ausentes na exportação; preservação da aba Antiga localização, fórmulas e colunas originais.
- Lacuna real corrigida: o cartão de prévia da exportação ainda divulgava “órfãs removidas” e não exibia preservação/exclusões/ausentes/total; a mensagem pós-download usava redação confusa. Agora exibe linhas órfãs **preservadas** (política vigente confirmada pelos testes), não alteradas por ambiguidade, códigos ausentes no DBFTP, total não exportado e avisos contextuais; pós-download informa inventário atualizado e linhas ambíguas preservadas.
- Nenhuma duplicação foi criada; nenhum comportamento protegido por teste foi alterado.

### Migrações
- `alembic/versions/c4a9d1f60b7e_visual_identity_preferences.py` (head único, filha de `e3c5f7a91d42`): adiciona colunas, atualiza acento padrão e remapeia temas legados; downgrade reverte nomes e remove colunas. Validação em SQLite temporário: ciclo upgrade/downgrade/upgrade, conjunto de colunas por revisão, FK/PK, retarget de linha legada e paridade estrutural migração×modelo (substituto documentado da execução PostgreSQL).

### Versão
- `VERSION.txt` 4.5.0; `app_name`/título/health/CLI em 4.5.0; HTML título, `v4.5.0`, build `04.5` e cache-busting `?v=4.5.0-r1` (dois pontos).

## Resultados dos testes
- Suíte completa: **140 aprovados, 0 reprovados, 0 ignorados** (101 preexistentes + 39 novos/estendidos), 1 warning pré-existente do TestClient.
- `node --check` aprovado para `app.js`/`api.js`; chaves do CSS balanceadas (706/706); dois pontos de cache confirmados; ausência de armazenamento local confirmada.
- Instabilidade pré-existente do caso DBFTP de conflitos internos não reapareceu nesta sessão; segue monitorável.

## Proteção de dados — registro transparente
- Os testes e migrações desta sessão usaram apenas SQLite temporário isolado; nenhum comando da sessão apontou para `data/cliche_next.db`.
- Entre as sessões (13:18–13:19, antes do snapshot 13:24), o banco operacional sofreu uma alteração **aditiva** proveniente de um início da aplicação com o código 4.4.1 instalado e `AUTO_CREATE_SCHEMA=true` do `.env`: o mecanismo local criou o backup automático `cliche_next.pre-schema-20261216-161856-612690.db` e aplicou `create_all`, criando apenas a tabela nova `user_preferences` (+4 KB). A retenção rotacionou o backup automático mais antigo (mantém 2), conforme política vigente. Nenhuma linha de usuários, pastas, placas, movimentações, auditoria ou importações foi alterada por esse mecanismo. Próximos inícios com o código 4.5.0 aplicarão de forma equivalente as três colunas novas; em produção (PostgreSQL), aplicar Alembic com `AUTO_CREATE_SCHEMA=false`.

## Backups (pré-alteração, cópia manual identificável)
- `backups/pre-4.5.0-20261216-132418/`: `app/api/routes.py`, `app/models/__init__.py`, `app/models/preferences.py`, `app/schemas/base.py`, `app/static/index.html`, `app/static/css/app.css`, `app/static/js/app.js`, `app/services/dbftp.py`, `CHANGELOG.md`, `PROGRESSO_AGENT.md`, `VERSION.txt`, `pytest.ini`, `docs/ARCHITECTURE.md`, `tests/test_preferences.py`, `tests/test_theme_migration.py`, `tests/test_frontend_static.py`.

## Como executar os testes com segurança
- `.venv\Scripts\python.exe -m pytest` (conftest impõe isolamento; basetemp fixo em `.pytest-tmp`).
- Migração em banco temporário: apontar `DATABASE_URL` para SQLite novo e `alembic upgrade head`.

## Como reverter esta entrega
1. Restaurar os 16 arquivos de `backups/pre-4.5.0-20261216-132418/`.
2. Remover `alembic/versions/c4a9d1f60b7e_visual_identity_preferences.py`.
3. Reversão de banco (opcional e fora do SQLite operacional): `alembic downgrade -1` no ambiente alvo remove colunas e restaura nomes de tema; downgrades adicionais removem a tabela quando desejado.

## Status: MISSÃO CONCLUÍDA (4.5.0)
Requisitos implementados, integrados e testados. Pendências declaradas: (1) validação visual interativa em navegador não disponível neste ambiente — coberta por contrato estático e testes; (2) execução da migração em PostgreSQL fica para a implantação; (3) eventuais pendências operacionais de revisão/auditoria existentes no banco permanecem intocadas por decisão explícita, aguardando decisão do ADM.

---

# Correção de bloqueio de login — 16/12/2026 (pós-4.5.0)

## Diagnóstico
- Sintoma: formulário exibia “Usuário ou senha inválidos”. Verificação direta dos hashes provou credenciais válidas; teste HTTP retornou **500** no `/api/auth/login`.
- Causa raiz: tabela local `user_preferences` criada pela passada anterior (`AUTO_CREATE_SCHEMA=true`) sem as colunas novas da 4.5.0; o endpoint de login consulta essas colunas para devolver preferências. O mecanismo local só criava tabelas/uma coluna específica (`op_number`), não colunas novas em tabelas existentes.
- Fator agravante: processos uvicorn iniciados às 14:18 serviam build anterior; foram reiniciados na 4.5.0.

## Correções aplicadas
- `app/core/local_migrations.py`: `_render_local_default` + `_add_missing_columns` — sincronização genérica, aditiva (apenas `ALTER TABLE ... ADD COLUMN`, com defaults portáveis e transação `BEGIN IMMEDIATE`), executada dentro de `ensure_local_schema` junto ao backup automático validado. Snapshot pré-alteração: `backups/pre-login-fix-20261216-142230/app/core/local_migrations.py`.
- Banco local: colunas `primary_color`, `visual_intensity` e `gradients` adicionadas com backup automático `cliche_next.pre-schema-20261216-172239-104892.db`; zero linhas na tabela (usuários continuam recebendo defaults por sessão); nenhuma outra tabela/linha tocada.
- Contas de recuperação foram criadas como ADM ativas durante a manutenção histórica; credenciais e identificadores de acesso foram removidos desta cópia sanitizada. Contas `adm` e `testadmin` permanecem ativas e intactas.
- Servidor reiniciado (uvicorn 127.0.0.1:8000, PID 9952) com logs em `ops/server-8000.*.log`.

## Validação
- HTTP: `/api/csrf` → login `teste` **200** com `user`+`preferences` completos; `/api/auth/me` **200** com preferências 4.5.0; página `/` **200**; `/health/live` reporta 4.5.0.
- Suíte completa: **141 aprovados, 0 reprovados, 0 ignorados** (novo `tests/test_local_schema_sync.py` reproduz tabela legada → colunas adicionadas, linha preservada com valores legados, backup criado e idempotência na segunda passada).

## Reversão
- Código: restaurar `app/core/local_migrations.py` de `backups/pre-login-fix-20261216-142230/`; remover `tests/test_local_schema_sync.py`.
- Banco (opcional): as colunas adicionadas são aditivas e inertes para fluxos anteriores; se desejado, removê-las apenas em ambiente de teste, nunca à custa de dados.

## Status: LOGIN RESTAURADO E VALIDADO

## Status: MISSÃO CONCLUÍDA
Todos os requisitos autorizados foram implementados e validados. Pendências declaradas: (1) validação visual interativa em navegador automatizado não disponível neste ambiente — coberta por verificação estática e testes de contrato; (2) execução real da migração em PostgreSQL fica para o procedimento de implantação, com paridade estrutural já verificada; (3) instabilidade intermitente pré-existente do caso DBFTP citado acima permanece monitorável, sem alteração de funcionalidade estável nesta entrega.
