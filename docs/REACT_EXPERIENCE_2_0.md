> **Nota de versão:** este é o registro histórico da arquitetura React 2.0. A experiência atual é React 3.2.0 (backend 4.8.2), com o mapa Blueprint operacional documentado em [BLUEPRINT_OPERATIONAL.md](BLUEPRINT_OPERATIONAL.md). O procedimento de atualização vigente é `UPGRADE_REACT_3_2.ps1`; as instruções de homologação estão em [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md). As seções abaixo descrevem a base arquitetural introduzida na 2.0 e não devem ser lidas como instruções de release atuais.

# React Experience 2.0

## Estado da entrega

A interface React está compilável e testável em uma rota paralela. O FastAPI e a interface vanilla continuam sendo a instalação padrão em `/`; a nova interface é servida em `/react` e seus assets em `/react-assets/`. A promoção para `/` permanece condicionada à homologação dos fluxos operacionais na instalação controlada.

A versão do backend permanece `4.8.2`. O pacote React é identificado separadamente como `2.0.0` e não altera modelos, migrações, regras de negócio ou dados operacionais.

## Arquitetura

- `src/app`: shell, rotas hash restauráveis, sessão e navegação lazy.
- `src/features`: dashboard, catálogo, pastas, placas, movimentações, histórico, localizador, relações, revisões, administração e preferências.
- `src/components`: layout, navegação, tabela, formulários, modais, feedback e utilitários de interface.
- `src/services/api.ts`: cliente same-origin, cookies de sessão, CSRF, erros, cancelamento, downloads e estado de conectividade.
- `src/types`: contratos TypeScript compartilhados.
- Motion for React fornece transições contextuais; `MotionConfig` respeita a preferência do sistema por movimento reduzido.

O Vite 8 usa a divisão automática de código do Rolldown. As telas operacionais são carregadas sob demanda; a entrada inicial de produção reportada pelo build é aproximadamente 359 kB (118 kB gzip), com chunks separados para cada área.

## Cobertura implementada

A interface consome as APIs existentes para:

- indicadores e eventos recentes do dashboard;
- consulta por código do item e dados técnicos, localização, relações e histórico;
- criação e edição de pastas, associação e remoção de códigos, consulta de placas e prévias de vínculos;
- consulta de placas, conferência, dano, substituição e histórico;
- movimentos operacionais, OP e observações;
- revisões, auditoria, usuários, permissões, sequências e integrações;
- localizador e emissão dos relatórios disponíveis na API;
- preferências individuais de tema, densidade, movimento e aparência.

A tabela compartilhada deixa explícito que busca, ordenação e paginação locais operam somente sobre os registros carregados. A API permanece responsável pela busca e paginação do conjunto do banco.

## Segurança e integridade

O cliente usa credenciais same-origin e envia o cookie CSRF no cabeçalho exigido pelas APIs de escrita. O React trata `401` como expiração da sessão, limpa overlays e preferências em memória e retorna à tela de entrada. Credenciais não são persistidas em `localStorage`.

A idempotência de movimentação usa a mesma chave ao repetir uma submissão cujo resultado ficou incerto. A chave só é renovada depois de confirmação ou de alteração permitida dos dados. As regras de estoque, sequenciamento, autorização e persistência continuam no FastAPI.

## Instalação e rollback

O pacote `ClicheControl-React-2.0.0-ATUALIZACAO.zip` deve ser extraido em uma pasta temporaria e aplicado com:

```powershell
.\UPGRADE_REACT_EXPERIENCE_2_0.ps1 -ProjectRoot "D:\ClicheControl"
```

O script exige a base `4.8.2`, cria um snapshot versionado dos arquivos React e do bundle atual e compila o bundle da rota `/react`. Em falha de cópia ou validação, restaura o código e o bundle anteriores. O manifesto não inclui banco, `.env`, fontes oficiais, uploads, `node_modules` ou a entrada vanilla.

O snapshot fica em `backups\pre-react-experience-2.0-*`. Para rollback manual, pare a aplicação e restaure `code\frontend-react` e `code\app\static\react-comparativo` do snapshot; mantenha a SPA em `/` intacta. O detalhe dos caminhos e validações está em `UPGRADE_REACT_EXPERIENCE_2_0.ps1`.

## Verificações automatizadas

No diretório `frontend-react`:

```powershell
npm run typecheck
npm test -- --run
npm run build
```

Os testes backend devem ser executados com o `tests/conftest.py`, que força SQLite temporário, diretório de uploads temporário e `AUTO_CREATE_SCHEMA=false`, além de verificar que o banco operacional não foi selecionado.


### Smoke test de navegador concluído

Playwright validou o login ADM em banco descartável, deep links das 15 rotas, módulos lazy, respostas HTTP e layout em 390×844 px. A consulta ocorreu com tabelas vazias e não valida a homologação dos fluxos de escrita com registros representativos.
## Homologação ainda necessária

- Execução assistida dos fluxos reais por operador e ADM em uma instalação de homologação.
- Verificação final no navegador em resoluções desktop e móvel, com conferência de rede e console durante operações integradas.
- PostgreSQL: não foi inicializado nem validado nesta entrega.
- A promoção de `/react` para `/` não foi realizada.
- `tsconfig.json` usa `strict: false`; o build e a checagem TypeScript passam, mas a tipagem estrita dos módulos é uma melhoria pendente.

## Referências de desenho e acessibilidade

- [Motion for React: MotionConfig](https://motion.dev/docs/react-motion-config) e [acessibilidade](https://motion.dev/docs/react-accessibility).
- [MDN: View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API) e [orientação para transições same-document](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/same-document-transitions).
- [Linear: revisão da navegação e hierarquia](https://linear.app/changelog/2026-03-12-ui-refresh), [Vercel: navegação do dashboard](https://vercel.com/changelog/dashboard-navigation-redesign-rollout) e [Raycast: busca e configurações](https://manual.raycast.com/settings). As referências orientaram consistência, densidade e descoberta por teclado; a composição do Clichê Control foi criada para o fluxo industrial do produto.
