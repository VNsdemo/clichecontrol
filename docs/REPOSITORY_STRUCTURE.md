# Estrutura do repositório

A raiz deve conter apenas arquivos de entrada, instalação, execução, qualidade e release atual. Notas de desenvolvimento e documentação de referência ficam em `docs/`.

| Caminho | Responsabilidade |
|---|---|
| `app/` | FastAPI, regras de negócio, modelos, serviços e SPA vanilla estável |
| `frontend-react/` | Fonte React/TypeScript da interface paralela `/react` |
| `docs/` | Arquitetura, regras operacionais, implantação, segurança e homologação |
| `docs/archive/` | Relatórios históricos preservados para consulta, sem função no runtime |
| `ops/` | Rotinas operacionais de backup/importação que fazem parte da instalação |
| `tests/` | Suítes Python; `frontend-react/src/**/*.test.tsx` cobre a interface React |
| `.github/workflows/` | Gates automáticos de qualidade e build |
| `data/` | Diretório local para SQLite; arquivos operacionais são ignorados pelo Git |
| `private/` | Uploads e snapshots; conteúdo operacional é ignorado pelo Git |

## Comandos da instalação

- Instalação local nova: `INSTALAR_LOCAL.ps1`
- Criar conta inicial: `CRIAR_ADMIN.ps1`
- Iniciar: `INICIAR_LOCAL.bat` ou `INICIAR_LOCAL.ps1`
- Testes backend/SPA: `TESTAR.ps1`
- Desenvolvimento React: `INICIAR_DEV_REACT.bat`
- Build React: `cd frontend-react; npm ci; npm run typecheck; npm test -- --run; npm run build`
- Atualizar React de 3.1.0 para 3.2.0 em backend 4.8.2: `UPGRADE_REACT_3_2.ps1 -ProjectRoot <instalacao>`

## Princípios de manutenção

1. Não versionar banco, uploads, snapshots de planilhas, backups, `.env` nem logs.
2. Não manter cópias de segurança de arquivos de runtime ao lado do próprio arquivo. Snapshots de atualização ficam em `backups/`, fora do Git.
3. Não criar scripts ad hoc na raiz para consultar ou editar dados da instalação. Diagnósticos reproduzíveis devem virar testes isolados em `tests/` ou comandos documentados em `ops/`.
4. Uma atualização React não altera `VERSION.txt`, FastAPI, SPA em `/`, banco, configuração, contas ou fontes oficiais.
5. Não reintroduzir bundles de demonstração como rotas publicadas. O bundle compilado de `/react` é gerado pelo build e não deve conter métricas simuladas.
6. Atualizações antigas foram retiradas do snapshot atual; commits anteriores continuam preservados no histórico Git.

## Versões

- Backend/instalação: `VERSION.txt` — 4.8.2.
- Frontend React: `frontend-react/package.json` — 3.2.0.
- A SPA vanilla em `/` continua sendo a entrada estável até que a promoção React seja aprovada na homologação.
