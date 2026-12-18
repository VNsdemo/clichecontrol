## React Experience 3.2.0 — Blueprint operacional e reta final (2026-12-18)

- Recuperada a experiência React funcional a partir da revisão anterior à demonstração Blueprint F1; telas operacionais, roteamento, sessão, cliente API e testes não são substituídos por um protótipo com contadores aleatórios.
- Adicionado ao dashboard um mapa técnico responsivo alimentado por `GET /api/dashboard`: itens, pastas, placas físicas, conferência pendente e revisão.
- Reforçada a semântica de estoque: endereço cadastrado não equivale a conferência física; nenhum número, máquina, prensa ou variação diária é simulado.
- React versionado separadamente como 3.2.0; backend/instalação permanecem em 4.8.2. A rota React continua paralela em `/react`; a entrada vanilla em `/` não muda.
- Adicionados teste de componente do mapa, documentos de decisão Blueprint e critérios de prontidão, instruções de atualização, atualizador incremental com snapshot/rollback e pipeline GitHub Actions para backend + React.
- O pipeline e a homologação Windows/PostgreSQL precisam passar antes da liberação. Nenhum resultado de teste ou homologação é declarado nesta alteração.

## 2.2.3 — correção do carregamento visual (2026-12-18)

- Corrigido o defeito que causava a interface desformatada mostrada na homologação: `liquid-minimal.css` existia no projeto, mas não era importado por `src/main.tsx`, portanto nunca entrava no bundle Vite.
- O stylesheet é agora importado por último, aplicando os grids do dashboard, o shell claro, os espaçamentos e as regras de superfície.
- Refinado o material óptico: bordas e reflexos mais sutis, sidebar menos brilhante e barra superior translúcida sem moldura excessiva.
- Nenhuma alteração no backend, API, banco, migrações, planilhas, SPA original ou dados operacionais.

## 2.2.2 — correção do instalador PowerShell 5.1

- Removida vírgula final inválida do manifesto `$Files` para compatibilidade com Windows PowerShell 5.1.
- Script salvo com BOM UTF-8; interface e correções React da versão 2.2.1 mantidas.
- Nenhuma alteração em backend, banco ou dados de produção.

## 2.2.1 — correção de instalação

- Corrigido erro de compilação TypeScript causado por uma chamada órfã a `setNavGroupOverride` em `App.tsx`.
- Removido apenas o efeito sem estado correspondente; navegação por grupos continua derivada de `NAV` e do papel do usuário.
- Nenhuma alteração em backend, modelos, migrações ou banco de dados.

# Changelog — Clichê Control

## React Clear Workspace 2.2.0 / Interface Liquid Minimal 1.0 (2026-12-18)

- Redesenhada a rota React com linguagem clara e minimalista: fundo mineral claro, tipografia de sistema, navegação lateral contínua, espaçamento mais generoso e hierarquia reduzida.
- A barra superior passa a flutuar sobre a área rolável para que o conteúdo real passe por trás do material de vidro; o motor SVG `feDisplacementMap` recebe alinhamento com a posição real do conteúdo.
- O mapa óptico agora usa três passagens RGB com dispersão de borda contida e máscara especular independente; a refração foi reduzida para evitar aparência de lupa/neon.
- Vidro reservado à navegação e a superfícies transitórias; cartões, formulários e tabelas permanecem claros e opacos para priorizar leitura e operação.
- Dashboard refeito com busca operacional em destaque, quatro indicadores principais, indicadores secundários, estado dos itens, pendências e movimentações recentes. Os dados continuam vindo de `/api/dashboard`.
- Navegação lateral preserva o recolhimento no desktop e usa navegação horizontal em telas estreitas.
- Nenhuma alteração no backend, API, banco, migrações, planilhas de produção, SPA original ou dados operacionais. Atualização limitada a `frontend-react` e build em `app/static/react-comparativo`.
- Referências estudadas: Apple Human Interface Guidelines — Materials / Liquid Glass; projetos públicos com licença MIT pesquisados para as técnicas de mapa de deslocamento e óptica. Nenhum pacote externo adicionado como dependência.

## Liquid Glass 3.3.0 — refração óptica real (2026-12-18)

- Substitui o tratamento visual genérico de vidro por uma camada óptica dedicada nas superfícies funcionais de navegação: sidebar e topbar.
- Renderiza uma cópia não interativa e sincronizada do conteúdo visível e aplica deslocamento por SVG `feDisplacementMap`, com separação cromática RGB sutil, borda de lente, reflexo especular e resposta à posição do ponteiro.
- Mantém o conteúdo e as tabelas legíveis; o vidro fica restrito ao chrome funcional.
- Ao selecionar o tema Liquid Glass, ativa automaticamente a preferência de vidro óptico. O controle manual continua disponível.
- Respeita `prefers-reduced-transparency` e mantém fallback de superfície opaca.
- Nenhuma alteração no backend, banco, arquivos de produção, `.env` ou SPA original.


## Visual Experience 3.1.1 — Hotfix (18/12/2026)
- Corrigida falha do instalador 3.1: `frontend-react/src/motion/context.tsx` estava ausente do ZIP incremental e do manifesto.
- O hotfix inclui MotionExperienceContext/useMotionExperience, faz snapshot desse arquivo e valida sua presença antes de modificar a instalação.
- Nenhuma alteração em backend, banco ou rotas operacionais.

## React Experience 2.1.0 — Visual Experience 3.1

- Galeria de temas com indicador compartilhado e transição de tema progressiva.
- Motor Motion ampliado com variantes semânticas, springs contextuais e sequenciamento de dashboard.
- Recolhimento da sidebar animado por grid/opacity, sem esconder o painel por `display:none` no desktop.
- Respeito a `prefers-reduced-motion`, intensidade de animação e ênfase de interação.
- Dashboard com métricas e barras de estado animadas, mais microinterações contextuais.
- Melhoria da legibilidade de rótulos operacionais.
- Nenhuma alteração no backend, banco, migrações ou regras de negócio.

## React Experience 2.0 — 17/12/2026

- Reconstruída a rota paralela React com componentes por funcionalidade, TypeScript/TSX, carregamento sob demanda e cliente HTTP same-origin centralizado.
- Adicionadas verificações Vitest, Testing Library e checagem TypeScript; Vite 8/Rolldown gera chunks de produção por área.
- Corrigidos eventos de conectividade ausentes no serviço HTTP, retry de movimentação sem reutilização da chave idempotente e respostas antigas de consulta sobrescrevendo seleções recentes.
- Criado atualizador incremental com snapshot de fonte e bundle, verificação de build e rollback; a SPA principal, FastAPI e banco continuam fora do manifesto.
- Sem alterações de backend, migração ou dados operacionais. React 2.0 permanece em `/react` até homologação operacional.

## React Experience 1.1 — qualidade, navegação e resiliência
- Navegação profunda por hash para todas as seções, preservando a consulta (`#/consult?q=...`) e permitindo voltar/avançar pelo histórico do navegador.
- Paleta de comandos com navegação por teclado, rolagem automática da opção ativa, foco contido e restauração do foco ao fechar.
- Tabela compartilhada com ordenação acessível por coluna, valores nulos no final e indicação explícita de que a ordenação é local à página carregada.
- Sidebar recolhível no desktop; em telas pequenas os rótulos permanecem visíveis e a busca vira um acionador compacto. Atalho apresentado como `Ctrl + K` no Windows.
- Indicador de conectividade atualizado por respostas/falhas da API, inclusive no rodapé; sessão expirada limpa formulários, drawers e paleta antes de retornar ao login.
- Busca operacional cancela requisições antigas para impedir que respostas atrasadas sobrescrevam o termo atual. Modais prendem foco, respeitam operação em andamento e apresentam erros no contexto do formulário.
- Error boundary para falhas inesperadas de renderização, atualização manual do dashboard e avisos quando uma atualização falha mas há dados anteriores visíveis.
- Build PowerShell verifica a versão de Node, reutiliza `node_modules` quando Vite já está instalado, valida bundles JS/CSS e restaura o build anterior se a compilação falhar.
- Não foram adicionadas dependências npm nem alterados backend, API, banco, migrações ou SPA original.
- Validação: 113 testes transversais aprovados e 84 testes de fluxo operacional aprovados em lotes isolados (197 no total); 6 arquivos JS/JSX passaram a verificação sintática, Python compilou e 450 regras CSS foram analisadas sem erros. O build de produção deve ser repetido na estação Windows com Vite/npm já instalados; homologação visual e operacional continua obrigatória antes da substituição definitiva.

# Changelog — Clichê Control

## React Comparativo 1.0 — segunda interface completa

- Criada uma interface React independente, publicada em `/react`, mantendo a SPA original em `/` sem substituição.
- O comparativo usa os endpoints FastAPI existentes; não duplica regras de estoque, custódia, disponibilidade, sequência, autorização, auditoria ou DBFTP e não adiciona migrações.
- Recriadas as superfícies de operação, controle físico, cadastro, revisões, integrações, administração, auditoria e preferências.
- Preservados os fluxos de cadastro de pasta (criar, adicionar códigos e editar endereço), prévia de pares/vínculos, correções técnicas, movimentação, dano/regravação, conferência física e DBFTP com aprovação explícita por SHA-256.
- Movimentação em lote envia chave de idempotência para proteger contra duplicação por repetição de envio. Formulários têm fechamento por Escape e foco inicial.
- Incluídos instalador incremental, build de Vite e modo de desenvolvimento com proxy para `/api` e `/static`. O instalador cria backup e só aceita a base 4.8.2.
- Dependências diretas fixadas: React 19.3.1, Vite 8.4.4, plugin React 6.3.1 e Motion 15.0.3.
- Validação executada: 99 testes direcionados aprovados, compilação sintática Python/JSX, análise CSS e comparação das rotas API usadas pelo React com o FastAPI.
- O build final Vite deve ser executado na estação Windows com Node.js compatível e npm online; não foi possível obter as dependências do npm no ambiente de construção. Homologação operacional ainda necessária antes de liberar a nova interface para produção.

## 4.8.2 — revisão estrutural e estabilidade de layout

- Corrigido o sidebar que podia rolar junto com o conteúdo quando o movimento premium estava ativo. A animação da casca usa somente opacidade; nenhum `transform` é aplicado ao ancestral do elemento fixo.
- Adicionada regressão automatizada para impedir retorno do defeito.
- Versão do serviço derivada de `VERSION.txt`; launcher e instalador sem referências de versão antiga.
- Atualização incremental reestruturada: executada de uma pasta temporária com `-ProjectRoot`, sem extração por cima da instalação.
- Testes externos de backup passam a integrar a coleta padrão; backup local usa SQLite somente leitura, destino temporário, validação integral/chaves estrangeiras e troca atômica.
- Adicionada rotina manual para backup externo em unidade/rede escolhida pela TI, com retenção, manifesto e SHA-256.
- Nenhuma migração de banco ou alteração de dados nesta versão.

# Changelog — Clichê Control

## Correção de navegação e rolagem — 17/12/2026 (4.8.1)

- Corrigido o layout que sobrescrevia `position: fixed` da barra lateral, empurrando a área principal para baixo conforme a lista de navegação crescia.
- Corrigida também a retenção da posição de rolagem ao trocar de tela. O conteúdo agora reinicia no topo quando a seção muda, inclusive em layouts que usam rolagem no documento ou em contêiner principal.
- O reset é condicionado à troca real de seção: filtros, paginação e atualizações internas da mesma tela preservam a posição de leitura.
- Desativada a âncora automática de rolagem no contêiner de conteúdo para impedir que o navegador tente manter um elemento removido da tela anterior.
- Sem alteração de banco, migração, endpoint, regra operacional ou dados de produção.


## Motion design e interações contextuais — 17/12/2026 (4.8.0)

- O movimento premium passou de entradas genéricas para uma sequência com hierarquia: kicker, título, descrição, ações e superfícies operacionais entram em etapas curtas e coordenadas.
- O dashboard recebeu entrada própria para a área de busca, destacando a função principal sem animar indiscriminadamente todos os elementos.
- A navegação lateral agora usa um indicador físico deslizante que acompanha a seção ativa.
- Modais ganharam entrada/saída com curvas separadas, foco inicial, contenção de Tab/Shift+Tab, fechamento por Escape e retorno do foco ao acionador.
- Toasts têm saída própria; superfícies interativas recebem feedback localizado de foco e ponteiro. O ponteiro é tratado em `requestAnimationFrame`, limitado a superfícies elegíveis e desativado para toque/redução de movimento.
- A prévia de tema usa a View Transitions API nativa quando disponível e aplica o tema diretamente como fallback. Nenhuma biblioteca externa ou framework foi adicionado.
- Todo o motion continua opt-in por usuário. `prefers-reduced-motion` tem prioridade e a intensidade `off` desliga as animações.
- Nenhuma regra de negócio, rota da API, modelo, migração ou dado operacional foi alterado. A atualização é de frontend, versionamento e documentação.
- Nova documentação: `docs/MOTION_DESIGN_4_8.md`, com decisões de design, limites e referências consultadas.

## Redesign da experiência visual — 17/12/2026 (4.7.0)

- Reconstruída a camada visual do shell: navegação lateral, barra superior, superfícies, botões, tabelas, formulários, cartões e hierarquia de páginas receberam acabamento consistente e responsivo.
- Dashboard redesenhado como painel operacional: busca em destaque, indicadores com hierarquia numérica, estados de movimentação e atividades recentes com composição mais clara.
- Marca PP Print aplicada a partir do arquivo de logo já presente no projeto; não foi criada uma marca fictícia.
- Liquid Glass recebeu superfícies translúcidas, camadas com blur/saturação, bordas luminosas, reflexos simulados e iluminação reativa à posição do ponteiro. O movimento de fundo é sutil e respeita redução de movimento.
- Industrial Command, Precision Light, Midnight Control, Graphite Executive e Blueprint Studio receberam tratamentos próprios de composição, superfícies, geometria e atmosfera, além das paletas.
- Navegação entre telas ganhou transição curta; cartões, botões e navegação receberam microinterações com foco em feedback e sem bloquear a operação.
- Removido o termo “Acervo” dos textos da interface; a nomenclatura agora usa termos operacionais contextuais.
- Nenhuma rota, regra de negócio, tabela de banco ou migração foi alterada nesta versão. A atualização substitui somente arquivos de aplicação e documentação.
- Testes e validações devem ser executados no ambiente isolado antes de aplicar a atualização na instalação operacional.

## Reconstrução operacional e de identidade visual — 16/12/2026 (4.6.0)

- As seis identidades aprovadas ganharam composição própria nos cartões de prévia: grade técnica, transparências, superfícies claras, contraste azul/ciano, navegação executiva e planta de desenho. A seleção atualiza a interface inteira para pré-visualização, conserva cores personalizadas e persiste por usuário ao salvar; cancelar restaura a preferência já gravada.
- O dashboard agora mostra totais reais de Códigos do item e COBOLs distintos, sem apresentar prefixos vistos nas fontes como padrão obrigatório. Textos de busca seguem neutros e o cabeçalho da marca usa “PP PRINT” sem inventar um logotipo.
- Corrigida a reserva concorrente da sequência de placas: o contador persistente importado é bloqueado e incrementado atomicamente; códigos físicos pontuados não são usados para deduzir a sequência. Ajustes manuais continuam monotônicos e auditados, e a interface exige confirmação explícita com valor atual, alvo e justificativa.
- O painel ADM separa o histórico de importações DBFTP e Cliches. O contador de placas permanece indisponível até existir sequência numérica importada; revisões pendentes continuam aguardando decisão humana.
- Entraram testes de regressão para sequência de placas, concorrência, auditoria e filtro de origem das importações. O projeto recebeu a versão 4.6.0, documentação operacional revista e um pacote incremental que não inclui `.env`, ambiente virtual, banco operacional, uploads, backups ou fontes de planilha.
- Validação nesta cópia: **146 testes aprovados**, uma advertência de descontinuação Starlette/AnyIO; compileall Python, sintaxe JavaScript, estrutura CSS e navegador desktop/móvel passaram usando SQLite e uploads temporários isolados. PostgreSQL não foi iniciado nem validado; não foi criada migração nova.
- A instalação operacional permaneceu intocada e está na 4.5.0; a entrega 4.6.0 foi preparada como atualização revisável. O snapshot integral pré-alteração está documentado no relatório desta sessão.

## Reconstrução visual e recuperação funcional — 16/12/2026 (4.5.0)

- Correção de bloqueio de login (4.5.0): a tabela local `user_preferences` existia sem as colunas novas, fazendo o endpoint de login retornar 500 (exibido como “usuário ou senha inválidos”). O mecanismo local de schema (`ensure_local_schema`) passou a adicionar colunas ausentes de forma genérica e aditiva em tabelas existentes, com backup automático validado; a sincronização foi aplicada ao banco local (backup `cliche_next.pre-schema-20261216-172239-104892.db`), o servidor foi reiniciado na versão correta e o login/preferências/página foram validados por HTTP (200). Novo teste de regressão cobre colunas legadas → colunas novas com preservação de linha existente e idempotência; contas de acesso de recupação (`artes`, `teste`) foram criadas como ADM ativas para restabelecer o acesso operacional.

- Nova geração de identidades visuais na área **Aparência**, agora um centro completo de personalização: **Industrial Command** (grafite/aço/laranja, raios retos e hierarquia técnica, padrão), **Liquid Glass** (transparências e iluminação), **Precision Light** (claro sofisticado com contraste rigoroso), **Midnight Control** (azul profundo com ciano e brilhos de controle), **Graphite Executive** (monocromático corporativo com navegação em caixa alta) e **Blueprint Studio** (prancheta técnica: grade de projeto, ciano de planta e destaque marcador). Cada identidade redefine tokens e recebe regras próprias de composição (raios, marca, realces e superfícies), não apenas paletas.
- Personalização expandida por usuário, persistida em `user_preferences`: tema, **cor primária** e cor de destaque (hexadecimais validados), **intensidade visual** (discreta/padrão/viva), densidade, animações, efeitos de vidro, **gradientes/profundidade** e efeitos de fundo — com pré-visualização imediata, Salvar, Cancelar e **Restaurar padrões**; preferências continuam isoladas por conta, devolvidas por login/me e limpas no logout. Nenhum `localStorage`/`sessionStorage` e nenhum CSS arbitrário.
- Migração Alembic `c4a9d1f60b7e` (head único, filha de `e3c5f7a91d42`): adiciona `primary_color`, `visual_intensity` e `gradients`, atualiza o acento padrão e **remapeia os temas legados** para as novas identidades; o downgrade reverte colunas e nomes. Ciclo upgrade/downgrade/upgrade e remapeamento validados em SQLite temporário; nenhum comando tocou o banco operacional.
- Auditoria visual global aplicada: eliminação de todos os códigos fictícios de exemplos e placeholders (busca geral, histórico por item, cadastro de pastas, associação de placa, localizador e início), padronização da linguagem em **Código do item** e **COBOL** (contadores do início renomeados para “Códigos do item de produto (37)” e “COBOLs de produto (47)”), ícones do Painel ADM corrigidos para glifos coerentes (⇄ ☰ ⚑ ▤), blindagem de overflow/ellipsis para badges, códigos, tabelas, contadores e cabeçalhos, e espaçamento revisado nos Aproveitamentos (pesquisa × ações, grids alinhados).
- Recuperação e verificação das alterações anteriores: leitura integral do histórico (`Texto colado(3).txt`) e do progresso registrado. A importação incremental por SHA-256 (lote idempotente com `already_imported`), a precedência do INVENTÁRIO CLICHÊ, os bloqueios de ambiguidade, a invalidação de conferência física em endereços alterados e a guarda contra códigos órfãos já estavam implementadas e permanecem cobertas por testes. A exportação foi concluída na interface: o cartão de prévia agora reporta linhas ENDEREÇO órfãs **preservadas** (política de auditoria vigente), exclusões por ambiguidade, códigos ausentes no DBFTP e total não exportado, e o retorno do download explica inventário atualizado e linhas ambíguas preservadas.
- Versão elevada para **4.5.0** em `VERSION.txt`, título/documentação da API, health check, CLI, HTML (`v4.5.0`, build `04.5`) e cache-busting `?v=4.5.0-r1` nos dois assets.
- Validação nesta entrega: **140 testes automatizados aprovados** (101 preexistentes + 39 novos/estendidos de preferências, migração, isolamento de testes e frontend), cobrindo endpoints, permissões ADM/operador, persistência entre logins, auditoria, remapeamento de temas legados, migração isolada e contrato estático dos seis temas, controles, ícones, overflow e ausência de códigos fictícios. Sintaxe JavaScript validada por `node --check`; chaves do CSS balanceadas (706/706); dois pontos de cache confirmados.

## Personalização visual por usuário — 16/12/2026

- Nova área **Aparência**, disponível para operadores e administradores, com galeria dos seis temas — Industrial Dark (padrão), Liquid Glass, Clean Light, Minimal Dark, Midnight Blue e Graphite Pro —, miniaturas representativas (navegação, barra superior, tabelas, botões e indicadores) e pré-visualização instantânea antes de salvar.
- Preferências individuais persistidas por usuário em tabela nova `user_preferences`: tema, intensidade das animações, efeitos de vidro, cor de destaque hexadecimal, densidade da interface e efeitos de fundo. Endpoints autenticados `GET/PUT /api/me/preferences`, sempre restritos à própria sessão; `POST /api/auth/login` e `GET /api/auth/me` passam a devolver as preferências para aplicação imediata após o login.
- Validação rigorosa no backend: temas, intensidades e densidades só são aceitos por valores enumerados, a cor de destaque exige `#RRGGBB` hexadecimal, campos desconhecidos são rejeitados (`extra="forbid"`) e nenhuma folha de estilo arbitrária é aceita. Alterações são registradas em auditoria com a ação `update_preferences`.
- Temas implementados de forma aditiva no CSS por atributos `[data-theme=...]` sobre o design system existente, com ajuste de `color-scheme` por tema, contraste revisado no Clean Light e nenhuma remoção de seletores anteriores. Controles de densidade (`data-density`), intensidade de animação (`data-anim`) e efeitos opcionais (`fx-glass`, `fx-bg`) respeitam `prefers-reduced-motion` e permanecem desligados por padrão para máquinas modestas.
- Migração Alembic `e3c5f7a91d42` criada a partir do head `3b1ee5bdf373`, apenas aditiva (cria `user_preferences` com FK para `users`), validada em SQLite temporário com upgrade, downgrade e re-upgrade; compatível com PostgreSQL de produção. Nenhum upgrade foi executado contra o banco local.
- Segurança dos testes reforçada: `tests/conftest.py` impõe ambiente isolado (SQLite temporário próprio, `AUTO_CREATE_SCHEMA=false`) e falha a execução se o engine apontar para `data/cliche_next.db`; `pytest.ini` fixa `--basetemp=.pytest-tmp`, eliminando erros de `tmp_path` no Windows e revelando/executando a totalidade dos casos DBFTP.
- Logout limpa o estado visual do usuário anterior; preferências nunca usam `localStorage`/`sessionStorage` como fonte de verdade. Cache-busting dos assets elevado para `?v=4.4.1-r1` nos pontos de CSS e JavaScript.
- Validação nesta entrega: **129 testes automatizados aprovados** (101 preexistentes + 28 novos de preferências, migração, isolamento e frontend), incluindo defaults sem registro, persistência entre logins, rejeição de tema/cor/campo inválidos, impossibilidade de alterar preferências de terceiros, auditoria das alterações, migração isolada e verificação estática dos seis temas e dos fluxos de login/logout. Sintaxe JavaScript validada por `node --check`; chaves do CSS balanceadas.

## Redesign do frontend — 11/12/2026

- Início refeito como ponto de trabalho operacional, com pesquisa principal por item, atalhos 37/47, contagens reais do cadastro e estados atuais derivados das movimentações.
- Consulta de códigos passou a priorizar identificação e situação operacional; os detalhes do item abrem primeiro o estado/histórico do próprio item, deixando as placas vinculadas como informação complementar.
- Histórico passou a abrir pela rastreabilidade do item, com busca por código e identificadores técnicos; o histórico de placas continua disponível em uma visão complementar.
- Identidade visual industrial clara aplicada às telas e componentes compartilhados: navegação, tabelas, formulários, modais, login e layouts responsivos. A navegação lateral permanece disponível em telas médias.
- Busca e histórico utilizam endpoints e dados existentes; nenhuma alteração de banco foi necessária para o redesign.

## Revisão técnica — 11/12/2026

- Auditoria do banco local: integridade SQLite aprovada; sem violações de chave estrangeira, códigos de item duplicados, números de pasta duplicados ou itens ligados a múltiplas pastas.
- Correção da pesquisa por código do item com prioridade 37/47 antes da paginação e busca pelos campos de origem separados; removido o alias indevido de código de corte para COBOL.
- Sequência de pastas calcula o próximo número acima do maior registro existente, inclusive inativo, e atualiza o contador persistente dentro da transação de cadastro.
- OP opcional adicionada ao lote de movimentação, com histórico por placa; migração Alembic aditiva e coluna aplicada ao SQLite local após backup verificado.
- Situação operacional por item adicionada como histórico de eventos (`Recebido`, `Guardado`, `Colado`, `Em máquina`, `Descolado` e `Outro`), sem alterar custódia/disponibilidade das placas nem presumir transições obrigatórias. OP, operador e snapshot da pasta/localização ficam associados ao evento.
- Consulta mostra a situação atual e oferece ação direta para movimentar o item; detalhe do item reúne o registro e o histórico operacional, mantendo o histórico de placas separado.
- Nova tabela de eventos aplicada localmente de forma aditiva após backup SQLite verificado; a migração Alembic foi validada em banco isolado. O backup preservou 13.600 itens e passou nas verificações de integridade e chaves estrangeiras.
- Navegação reorganizada para colocar Consulta, Pastas, Movimentações e Histórico antes das áreas complementares de placas.
- Resumo inicial e navegação priorizam itens, códigos 37/47 e pastas; fontes Google Fonts externas removidas para respeitar a política CSP e evitar dependência de terceiros.
- Validação atual: **55 testes automatizados aprovados**, incluindo concorrência do contador SQLite e os seis estados; compilação Python, sintaxe JavaScript, inicialização/rotas HTTP e migração Alembic em SQLite isolado aprovadas.

## 4.4.0 — 07/12/2026

- Interface renovada com identidade visual industrial PP Print: navegação lateral, área de trabalho clara, busca global e ações orientadas a tarefas.
- Início simplificado com atalhos operacionais e resumo baseado nos dados do banco, sem indicadores ilustrativos.
- Nova área de Aproveitamentos e tela de detalhes do item com par frente/verso, placas compartilhadas, placas exclusivas e itens relacionados.
- A mesma placa física aparece uma única vez no acervo, mesmo quando atende a vários códigos de item; o detalhe mostra todos os códigos que a utilizam.
- Par normal/A é apresentado como frente/verso. Na rotina comum ambos apontam para a mesma pasta; para Ethos/KromiaLabel a frente aparece no parceiro externo e o verso permanece na localização interna.
- Pesquisa aceita códigos de item com ou sem pontos (ex.: `37.545.3` e `375453`); a interface sempre apresenta o formato pontuado. Identificadores físicos de placa, como `30540.01.01`, permanecem independentes e não são reformatados como código de item.
- Consulta, pastas, seleção do Localizador, placas, aprovações e amostras de sincronização padronizam a exibição dos códigos de item.
- Nenhuma migração de banco é necessária. Atualização incremental preserva o banco local, `.env`, ambiente Python e usuário ADM.
- Validação nesta entrega: 29 testes automatizados aprovados; sintaxe Python/JavaScript aprovada; smoke test com o banco real respondeu HTTP 200 para saúde, página, CSS, JavaScript, consulta e relacionamentos.

## 4.2.0 — 07/12/2026

- Fluxo visual reorganizado: Início como lançador de tarefas, Rotina e Acervo separados, Administração concentrada em um Painel ADM.
- Painel ADM reúne sincronização DBFTP, usuários/permissões, revisões pendentes, auditoria e parâmetros da sequência de pastas.
- Sincronização DBFTP nos dois sentidos com prévia somente leitura, aprovação explícita do ADM e validação do SHA-256 do mesmo arquivo antes de aplicar.
- DBFTP → Clichê Control compara e atualiza a base técnica preservando snapshots e conflitos; arquivo com hash já importado não é reaplicado.
- Clichê Control → DBFTP gera cópia de trabalho autorizada; somente endereços elegíveis e confirmados entram na cópia. O original nunca é sobrescrito automaticamente.
- Painel ADM e endpoints de sincronização protegidos por perfil ADM; Operador permanece restrito ao fluxo operacional.
- Sequência de pastas passa a ser atribuída no servidor com contador persistente, maior número existente/importado + 1, sem reutilizar lacunas ou permitir saltos manuais.
- Formulário do DBFTP usa seletores de arquivo explícitos e a página de Início deixa de exibir indicadores pouco úteis, priorizando tarefas do dia a dia.
- Atualização overlay preserva banco, `.env`, ambiente Python e contas existentes.
- Validação: **26 testes automatizados aprovados**, compilação Python e verificação de sintaxe JavaScript aprovadas.

## 4.1.0 — 07/12/2026

- Navegação principal reorganizada em Cadastro, Consulta, Localizador / impressão e Importar / Exportar DBFTP.
- Cadastro ADM permite criar uma pasta e associar códigos, adicionar códigos a um jogo já cadastrado ou editar o armário/gaveta da pasta existente.
- Consulta unificada mostra endereço, armário, gaveta, localização externa e situação da origem técnica.
- Localizador recriado em PDF A4 paisagem inspirado no layout da aba IDENTIFICADOR do DBFTP, com código formatado, descrição, dez posições técnicas e localização destacada.
- Impressão aceita seleção de 1 a 100 códigos por lote e registra cada geração na auditoria.
- Importar / Exportar DBFTP está exposto como área própria; exportação gera cópia de trabalho e nunca sobrescreve o arquivo original.
- Atualização local por overlay preserva `data/cliche_next.db` e `.env`; cria backup dos arquivos de código substituídos.
- FastAPI fixado em 0.128.2 para evitar incompatibilidade da telemetria observada no FastAPI 0.165.1; ReportLab incluído para o PDF.
- Validação automatizada: 21 testes aprovados. Teste de integração com base real confirmou consulta de endereço, geração do PDF e exportação de cópia DBFTP.

## 4.0.0 — 04/12/2026

- Nome e identificação da versão consolidados como Clichê Control 4.0.0.
- Banco SQLite padrão já contém a importação real de DBFTP(2).xlsx e Cliches.xlsx; não exige passo manual de aplicação da base.
- Interface e cadastro de contas usam os perfis ADM e Operador.
- Guia de início refeito para instalação limpa, sem sobrepor a pasta antiga.
- Guia específico de implantação PostgreSQL na rede interna e importação idempotente das fontes originais.
- Teste adicional de abertura/login/consultas usando cópia isolada da base real.
- Paginação em blocos de 100 nas filas de conflitos e placas em revisão; evita truncar milhares de registros.
- Ação real para resolver conflito de localização: o ADM escolhe a pasta conferida e registra justificativa; disponibilidade continua bloqueada até a confirmação física.
- Pendência de Pantone exige confirmação explícita do código ou a declaração “Sem Pantone”; a cor e o Pantone confirmados atualizam os vínculos atuais e geram auditoria.
- Launcher local aguarda o endpoint de saúde antes de abrir o navegador.
- Removidos scaffolds antigos de React/Electron não utilizados pela aplicação integrada.

## 3.1.0 — 04/12/2026 (núcleo funcional incorporado)

- Importador DBFTP preserva linhas originais das abas `DBFTP` e `ENDEREÇO`, duplicidades, campos técnicos e conflitos por lote/hash.
- Importador `Cliches.xlsx` reconhece cabeçalho na linha 2 da aba `Controle Clichês`, preservando as sete colunas e a linha de origem.
- Placas e pastas importadas ficam sem confirmação física; importação técnica não cria estoque disponível fictício.
- Vínculos placa↔código explícitos, compartilhamento parcial e separação de frente/verso.
- Retirada/retorno em lote ou individual, sem OP/PC/máquina.
- Dano, regravação versionada, transferência de vínculos e descarte histórico da antiga.
- Exportação segura de cópia do DBFTP, preservando o original.

## 3.0.0 — base inicial

- Arquitetura FastAPI/SQLAlchemy, PostgreSQL para produção e SQLite local.
- Controle de placas, pastas, movimentos, defeitos, versões, usuários e auditoria.

## Piloto React 0.1 (trilha experimental em 4.8.2)

- Adicionada uma interface React paralela em `/react-pilot`; a SPA estável permanece na rota `/`.
- Piloto conectado à autenticação FastAPI existente, dashboard, consulta operacional e histórico de movimentações, somente leitura para dados de produção.
- Build local via Vite para `app/static/react-pilot`, servido pelo próprio FastAPI sem CDN.
- Nenhuma migração ou alteração de banco. Módulos de pastas, placas, movimentações e administração permanecem na interface estável até homologação.
