# Relatório de entrega — Clichê Control 4.8.0

**Base:** código 4.7.0 fornecido no arquivo `ClicheControl-4.0.zip`  
**Data:** 17/12/2026  
**Tipo:** evolução de frontend, motion design e versionamento; sem alteração de regras operacionais ou esquema de dados.

## O que mudou

- Entradas de tela em camadas: etiqueta, título, descrição, ações e superfícies têm tempos e movimentos próprios. Não há um único fade genérico aplicado a toda a tela.
- Área de busca principal do dashboard com sequência independente de entrada.
- Indicador deslizante para orientar a navegação lateral, ativado apenas com Movimento Premium.
- Modais com entrada/saída dedicadas, gerenciamento de foco inicial, contenção de Tab/Shift+Tab, captura de foco fora do diálogo, Escape e restauração do foco ao acionador.
- Notificações com saída animada específica.
- Realce de ponteiro limitado a superfícies operacionais, atualizado via `requestAnimationFrame` e desabilitado para toque/redução de movimento.
- Troca de tema com View Transitions API nativa quando disponível; fallback imediato para navegadores sem suporte.
- Toda a camada segue opt-in por usuário. `prefers-reduced-motion` tem prioridade e `animation_intensity=off` desliga os efeitos.
- A arquitetura vanilla JS/CSS foi mantida; nenhuma biblioteca, framework, script remoto ou dependência nova foi adicionada.

## Referências consultadas

- Linear Method — https://linear.app/method
- Rauno Freiberg — https://rauno.me/craft
- Apple Human Interface Guidelines: Motion — https://developer.apple.com/design/human-interface-guidelines/motion
- Chrome: Same-document View Transitions — https://developer.chrome.com/docs/web-platform/view-transitions/same-document
- Chrome: View Transitions API — https://developer.chrome.com/docs/web-platform/view-transitions

As referências foram usadas como princípios de hierarquia, continuidade espacial, microinteração precisa e melhoria progressiva, sem copiar componentes ou identidade visual de terceiros.

## Validações realizadas

- 155 testes aprovados, em grupos isolados: 48 frontend/motion/preferências/migrações/segurança; 22 retenção de backups; 1 sincronização de esquema; 84 testes de fluxo operacional.
- `node --check` em `app.js` e `api.js`.
- `python -m compileall -q app`.
- CSS analisado com `tinycss2`: 988 regras de topo, zero erros sintáticos.
- Smoke test FastAPI em ambiente `test`, SQLite temporário e `AUTO_CREATE_SCHEMA=false`: `/health/live`, `/`, CSS, JS e logo retornaram HTTP 200; versão 4.8.0 confirmada.

## Limites da validação

- A validação visual em navegador com uma pessoa usando o sistema não foi executada nesta sessão. O ajuste fino de timing e layout deve ser conferido na estação PP Print.
- Não foi executado PowerShell/Windows nesta máquina Linux; o atualizador `ATUALIZAR_4_8.ps1` foi preparado a partir do atualizador anterior, inspecionado e teve seu manifesto confrontado com os arquivos do pacote, mas a execução final dele deve ocorrer no Windows da instalação 4.7.0.
- PostgreSQL/rede interna não foram iniciados ou homologados nesta entrega.

## Preservação

- Nenhuma rota de negócio, regra de estoque, tabela, migração Alembic ou modelo ORM foi alterado.
- O banco `data/cliche_next.db` não foi aberto, copiado, migrado nem modificado durante a preparação.
- Os pacotes não contêm banco operacional, `.env`, `.venv`, `private/uploads`, snapshots das planilhas, backups ou logs de execução.
- A atualização 4.8.0 exige uma instalação na versão 4.7.0 e cria snapshot do SQLite em modo de leitura antes de substituir arquivos, com cópia de reversão do código.
