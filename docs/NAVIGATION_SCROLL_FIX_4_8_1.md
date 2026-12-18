# Correção de navegação e rolagem — 4.8.1

## Sintoma
Ao sair de uma seção longa e abrir outra, a nova seção podia herdar a posição de rolagem anterior. Como o DOM da tela é substituído sem recarregar o documento, o navegador pode manter/clamp a posição antiga e apresentar o início da nova tela fora do viewport.

## Causa raiz confirmada
A camada de motion adicionou `.sidebar { position: relative; }`, sobrescrevendo a regra original `.sidebar { position: fixed; }`. Como a navegação lateral é longa, ela passou a participar do fluxo normal do documento e deslocou a área principal para baixo.

## Correção
- Removida a sobrescrita de `position: relative`; a barra lateral volta a permanecer fixa, e a área principal começa no topo como previsto.
- `resetMainScroll()` zera a rolagem do elemento raiz, `html`, `body`, `.main-area` e `#content`.
- `setActive()` executa o reset somente quando `currentView` muda. Paginação, filtros e atualização de dados dentro da mesma seção não são afetados.
- Dois `requestAnimationFrame` repetem o reset após o navegador recalcular o layout, evitando preservação automática de âncora após substituição do conteúdo.
- `overflow-anchor:none` na área de conteúdo evita que uma âncora DOM antiga determine a posição depois da substituição.

## Segurança e escopo
Alteração exclusiva de frontend e metadados de versão. Não modifica banco, tabelas, migrações, APIs, arquivos de origem, pastas, placas, movimentações ou histórico.

## Validação
A validação automatizada inclui contrato de regressão e sintaxe JavaScript. A conferência visual na estação PP Print deve confirmar as diferentes alturas de tela e rolagem no desktop.
