# Blueprint operacional — React Experience 3.2.0

## Decisão de produto

A referência Blueprint foi aproveitada como linguagem de leitura técnica, não como substituição do sistema. O painel React preserva as funcionalidades reais da experiência 3.1 e incorpora um mapa compacto do controle físico.

O componente `OperationalSchematic` recebe o objeto `totals` que já vem de `GET /api/dashboard`. Ele apresenta cinco dimensões do estoque: itens cadastrados, pastas ativas, placas físicas, placas aguardando conferência e placas em revisão.

## O que foi deliberadamente descartado

- Prensas, linhas de produção e máquinas que não existem como entidades no Clichê Control.
- Valores fictícios, contadores que mudam por `setInterval`/`Math.random`, variações diárias e status "online" não comprovados.
- Navegação de demonstração que substitua catálogo, pastas, consulta, placas, movimentações, histórico, localizador, revisões e administração.
- Promover automaticamente uma tela experimental para a rota principal.

## Comportamento e semântica

Os indicadores refletem o retorno da API no momento da leitura do dashboard. Um endereço importado/cadastrado é referência operacional e não comprova presença física. Somente a conferência física registra essa confirmação; o mapa comunica essa diferença explicitamente.

O mapa é responsivo, usa os tokens do tema ativo e intensifica a linguagem de desenho técnico no tema Blueprint Studio. A preferência do sistema por movimento reduzido continua prevalecendo. Não foram adicionadas dependências, endpoints ou migrações.

## Rotas

- `/`: SPA vanilla estável, mantida como entrada principal.
- `/react`: experiência React paralela, usando o FastAPI e as APIs existentes.
- `/react-assets/`: bundle compilado servido pela aplicação.

A promoção de `/react` para `/` exige homologação assistida dos fluxos ADM e Operador e os critérios de `PRODUCTION_READINESS.md`.
