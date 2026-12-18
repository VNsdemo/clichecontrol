# Visual Experience 3.0 — auditoria e validação visual

## Escopo e segurança

A alteração está limitada à experiência React servida em `/react`. A interface antiga em `/`, o FastAPI, os endpoints, as regras operacionais e o schema do banco não foram alterados. O banco usado para a verificação visual é descartável e fica em `.visual-experience-3-smoke-20261217/`; não é o banco operacional.

Foi criado um snapshot dos arquivos da aplicação antes das alterações em `backups/pre-visual-experience-3.0-20261217-153407/`. A verificação visual usa dados sintéticos e não executa movimentações reais.

## Auditoria antes da implementação

- A configuração antiga guardava nomes históricos de tema que não correspondiam a seis conjuntos visuais consistentes. A nova camada canônica converte os aliases existentes em seis temas e define tokens completos para cada um.
- Preferências já existiam na integração com `/api/me/preferences`, mas tokens legados globais e cores inline podiam sobrepor a paleta do tema. A React agora resolve a chave do tema, aplica os tokens semânticos e mantém as cores pessoais como substituições explícitas.
- A navegação tinha transições simples e pouco contextualizadas. A React 3 centraliza tempos, distâncias, curvas e variantes, usando movimentos de rota, layout, modal, drawer e lista em situações específicas.
- Componentes de alta densidade — tabelas, filtros e formulários — precisavam de superfícies, estados e foco mais legíveis em todas as paletas.
- A auditoria Playwright encontrou uma divergência entre os tokens visuais dos temas Minimal Dark, Midnight Blue e Graphite Pro e seus aliases legados. Os aliases foram corrigidos; a galeria agora mostra e aplica as seis paletas completas.

## Sistema visual implementado

| Nome apresentado | Chave React | Linguagem visual |
| --- | --- | --- |
| Industrial Dark | `industrial-command` | Grafite de oficina, cobre e sinais de estado âmbar |
| Liquid Glass | `liquid-glass` | Superfícies em camadas, violeta e turquesa com transparência controlada |
| Clean Light | `precision-light` | Fundo claro, linhas técnicas e acentos verde-petróleo |
| Minimal Dark | `blueprint-studio` | Monocromático frio com detalhes de latão |
| Midnight Blue | `midnight-control` | Azul profundo com ciano e contraste frio |
| Graphite Pro | `graphite-executive` | Grafite neutro, aço e dourado discreto |

Cada conjunto define canvas, sidebar, níveis de superfície, superfície inset e overlay, texto em três níveis, tipografia, cores funcionais, bordas, sombra, scrim, ambiente e tratamento do painel principal. A galeria mostra uma miniatura com navegação, indicadores, métricas e tabela; clicar aplica a prévia à interface. **Salvar** grava via endpoint atual por usuário, **Cancelar** restaura a preferência carregada. As opções de densidade, cores pessoais, intensidade visual, efeitos e movimento permanecem na mesma tela.

## Movimento e acessibilidade

O módulo `src/motion/system.ts` contém curvas, durações, distâncias, mola e variantes comuns do Motion for React. A navegação usa indicador ativo com layout compartilhado; páginas usam entrada e saída curtas; modal e drawer usam translação curta e opacidade; métricas aparecem em sequência discreta; linhas de tabela animam a posição apenas em tabelas pequenas. A paleta de comandos organiza destinos e resultados de busca, com navegação por teclado.

`prefers-reduced-motion` reduz transições, animações e rolagem suave no CSS. A preferência de intensidade também pode desligar ou reduzir o Motion; os efeitos de vidro são removidos para a configuração de movimento reduzido do sistema. As animações não transformam os ancestrais que posicionam a navegação fixa. A navegação mobile foi verificada em viewport estreita.

As escolhas seguem as recomendações de movimento breve, intencional e ligado à resposta da interface da [Apple Human Interface Guidelines — Motion](https://developer.apple.com/design/human-interface-guidelines/motion?changes=l_1), com variantes e layout animado do [Motion for React](https://motion.dev/docs/react-motion-component) e [layout animations](https://motion.dev/docs/layout-animations). As referências de [Rauno Freiberg](https://rauno.me/) e [Linear](https://linear.app/now/behind-the-latest-design-refresh) ajudaram a orientar o acabamento, o foco e a densidade; os [painéis de ação do Raycast](https://manual.raycast.com/action-panel) informaram a hierarquia da paleta. São referências de princípio, sem reproduzir telas. A API de [View Transitions](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API) foi considerada, mas a transição de rotas usa Motion, que já está integrado e cobre os navegadores-alvo sem depender de suporte nativo adicional.

## Arquivos centrais

- Tokens completos e aliases de compatibilidade: `frontend-react/src/styles/theme-tokens.css`
- Sistema de movimento: `frontend-react/src/motion/system.ts` e `frontend-react/src/styles/motion.css`
- Layout e adaptação dos componentes: `frontend-react/src/styles/experience-3.css`
- Catálogo dos seis temas: `frontend-react/src/shared/themes.ts`
- Galeria e persistência por usuário: `frontend-react/src/features/preferences/Appearance.tsx`
- Aplicação de tema, preferências e transições: `frontend-react/src/app/App.tsx`
- Busca e seleção por teclado em tabela: `frontend-react/src/components/tables/DataTable.tsx` e `frontend-react/src/components/navigation/CommandPalette.tsx`

## Comparação antes/depois

As imagens são capturas Playwright da React 2.0 e da React 3.0, no mesmo viewport de desktop para dashboard e consulta. A captura mobile usa 390 × 844 pixels.

Veja a [comparação visual lado a lado](visual-experience-3.0/comparison.md), as [capturas antes](visual-experience-3.0/before/) e as [capturas depois](visual-experience-3.0/after/).

As capturas posteriores cobrem dashboard e consulta nos seis temas, galeria de temas, sidebar expandida e recolhida, paleta de comandos, ficha lateral do item, modal de movimentação e dashboard mobile. A ficha usa somente dados sintéticos no banco descartável. A consulta registra a mesma pesquisa e o mesmo conjunto de resultados em cada paleta.

## Validação executada

- `npm run typecheck` — aprovado.
- `npm test -- --run` — 8 arquivos de teste e 19 testes aprovados, incluindo seleção da prévia e cancelamento/salvamento de tema, além da seleção de linha por teclado.
- `npm run build` — build de produção Vite 8/Rolldown aprovado.
- Playwright — viewport desktop 1440 × 1000 para temas, consulta e componentes; viewport mobile 390 × 844 sem overflow horizontal.
- Contraste calculado no navegador para texto principal/superfície, texto secundário/superfície e texto/sobre cor primária ficou acima de 4,5:1 nos seis temas. O menor valor medido foi 5,60:1.
- A galeria aplica as seis paletas instantaneamente e os testes verificam que cancelar restaura o tema anterior. O salvamento chama `/api/me/preferences`.

O teste de navegador que gerou as telas autenticadas usou a API FastAPI ligada ao banco descartável. Uma navegação nova sem sessão recebe o `401` esperado em `/api/auth/me`; não foi usada conta de produção. Não foi executada a suíte completa de testes backend nem uma homologação de operações contra dados de produção.

## Limites

- A validação visual é reproduzível e documentada, mas as capturas de ficha e movimentos usam fixtures sintéticas; não comprovam uma homologação operacional com usuários e dispositivos da fábrica.
- O smoke test confirmou carregamento de consulta e ficha na API isolada. O restante das rotinas operacionais existentes foi mantido, mas não passou por homologação E2E nesta missão visual.
- A tela de preferências persiste usando o endpoint existente, sem alteração de contrato. A validação automatizada de salvamento é coberta pelos testes React; não houve gravação de preferências de uma conta real.
- A rota principal antiga não foi promovida nem substituída.
