# Auditoria técnica — React Experience 2.0

## Escopo e proteção dos dados

Foram conferidos `VERSION.txt`, documentação, scripts, testes, estrutura FastAPI e chamadas feitas pelo React. A base encontrada é backend `4.8.2`; a raiz não contém repositório Git utilizável. Antes das alterações foi criado `backups\pre-react-2.0-20261217-135704` com fontes React e bundle anteriores.

Nenhuma alteração foi feita em `data/cliche_next.db`, `.env`, `private/`, uploads, planilhas oficiais, modelos, serviços ou migrações. O pytest usa `tests/conftest.py`: SQLite e uploads temporários, `AUTO_CREATE_SCHEMA=false` e asserção contra o banco operacional.

## Arquitetura frontend

A implementação foi dividida em shell e rotas, serviços HTTP, tipos, componentes compartilhados e áreas funcionais. As telas React ficam em `frontend-react/src/features`; shell e navegação ficam em `src/app`. Vite 8/Rolldown separa cada módulo por carregamento sob demanda.

O React continua em `/react`, com assets em `/react-assets/`. A SPA vanilla continua em `/`. Não houve promoção de rota nem mudança no `app/main.py`.

## Defeitos corrigidos

- O shell escutava eventos de API offline/online que o cliente HTTP não despachava. O serviço centralizado agora emite conectividade e sessão expirada.
- Movimentos repetidos após uma falha de rede podiam criar um novo identificador a cada tentativa. A interface mantém a mesma chave idempotente enquanto o resultado é incerto e o backend já verifica essa chave por usuário.
- Consultas de listas e detalhes agora cancelam requisições anteriores para evitar que uma resposta antiga substitua a seleção atual.
- A migração das áreas para TSX identificou imports ausentes no modal de rastreabilidade e contratos imprecisos nos componentes comuns e alguns payloads. Eles foram corrigidos; `tsc --noEmit` passa.
- O manifesto do atualizador agora copia o novo `index.html` e a entrada `main.tsx`; sem isso uma instalação existente poderia manter o caminho de entrada antigo.
- Testes de qualidade e documentação que ainda referenciavam arquivos monolíticos e scripts da experiência 1.1 foram alinhados à estrutura 2.0.
- O teste mobile encontrou o grid interno da sidebar impondo largura mínima de 1824 px. `min-width: 0` nos dois painéis corrigiu o problema; largura do documento agora coincide com o viewport móvel.

## Segurança e concorrência

O cliente usa `credentials: 'same-origin'`; escritas enviam o CSRF do cookie `ccn_csrf`; `401` limpa o estado privado da interface. Credenciais não são gravadas em `localStorage`. Autorização, estoque, sequências e persistência permanecem no FastAPI.

A estratégia de retry de movimentos usa a chave reconhecida pelo backend. Outras gravações dependem dos controles já existentes na API; a homologação com dados representativos ainda precisa observar os fluxos reais de operador e ADM.

## Verificações executadas

- Ambiente: Node `24.22.1`, npm `11.19.1`, Vite `8.4.4`, React `19.3.1`, Motion `15.0.3`, Windows PowerShell `5.1.26100`.
- `npm run typecheck`: aprovado.
- `npm test -- --run`: 7 arquivos, 15 testes aprovados.
- `npm run build`: aprovado; entrada JS de aproximadamente 359 kB/118 kB gzip, módulos lazy separados.
- Suíte backend isolada: `178 passed`, uma advertência Starlette/AnyIO de depreciação, em 24,93 s.
- Uma primeira execução de pytest falhou no setup porque `--basetemp` reutilizou a pasta do servidor browser-smoke ainda aberto. O pytest tentou limpá-la no Windows, gerando 28 erros de setup e 150 testes aprovados. O processo temporário foi encerrado e a suíte completa foi repetida em outro diretório: 178 passaram. Não era o banco operacional.
- Playwright sobre FastAPI e SQLite descartáveis: acesso, login ADM e deep links para 15 rotas; todas as áreas carregaram. Chamadas GET usadas pelo dashboard, catálogo, pastas, placas, sequências, revisões, usuários, imports e auditoria responderam 200. `/`, `/react` e asset de produção responderam 200.
- Smoke E2E de gravações pela interface React contra FastAPI e SQLite descartáveis: ADM criou pasta, vinculou placa, confirmou a conferência física e cadastrou outro ADM; Operador registrou retirada e retorno com OP/observações. O banco descartável ficou com 3 usuários, 1 pasta, 1 placa, 2 lotes e 2 movimentos; os 2 lotes têm chave idempotente. Console sem erros após reload autenticado.
- Viewport móvel 390×844: sidebar e conteúdo medidos com 390 px, documento com 390 px, sem overflow horizontal externo. Console sem erros após autenticação no reload final. O 401 inicial sem sessão era esperado; o 404 inicial de favicon foi corrigido com o logo estático.
- Scripts PowerShell analisados pelo parser do Windows PowerShell 5.1. Smoke de atualização bem-sucedida e rollback induzido em duas raízes descartáveis: snapshot e bundle antigo restaurados; `app/main.py`, entrada vanilla e `node_modules` preservados.

## Pacotes

- ZIP incremental extraido e aplicado em raiz descartavel: sucesso, compilacao e rollback induzido validados; backend e entrada vanilla permaneceram intactos. ZIP de codigo-fonte extraido: typecheck, 15 testes React e build de producao passaram.
- `ClicheControl-React-2.0.0-ATUALIZACAO.zip`: 62 arquivos, CRC aprovado.
- `ClicheControl-4.8.2-React-2.0.0-CODIGO-FONTE.zip`: 242 arquivos, CRC aprovado; inclui templates `.env` sanitizados e exclui banco, `.env` real, fontes oficiais, backups, `node_modules` e ambiente virtual.
- Ambos foram extraidos e verificados em diretorios descartaveis; os smokes de aplicacao e validacao dos pacotes passaram.
## Riscos e pendências reais

- `frontend-react/tsconfig.json` mantém `strict: false`; checagem TypeScript básica passa, mas tipagem estrita das áreas permanece pendente.
- O smoke E2E usou registros descartáveis e cobriu os fluxos principais de pasta/placa, conferência física, movimentação de Operador e cadastro de ADM. Ele não substitui a homologação assistida de todos os fluxos com dados representativos nem a validação PostgreSQL.
- PostgreSQL não foi iniciado nem validado; concorrência entre operadores em ambiente implantado também permanece pendente.
- A interface React ainda não substitui a SPA vanilla.
- ZIPs incluem somente código fonte/assets do produto; `.env`, bancos, backups e fontes de planilhas ficam fora dos pacotes.

## Referências externas

- [Motion para configuração e movimento reduzido](https://motion.dev/docs/react-motion-config) e [acessibilidade](https://motion.dev/docs/react-accessibility).
- [MDN View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API) e [Chrome same-document transitions](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/same-document-transitions).
- [Linear UI refresh](https://linear.app/changelog/2026-03-12-ui-refresh), [Vercel dashboard navigation](https://vercel.com/changelog/dashboard-navigation-redesign-rollout), [Raycast settings](https://manual.raycast.com/settings).
