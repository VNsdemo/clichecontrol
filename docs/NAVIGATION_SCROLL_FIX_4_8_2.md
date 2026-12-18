# Correção de layout e rolagem — 4.8.2

## Causa

O movimento premium aplicava `ccn-rise` diretamente em `.app-shell`. O keyframe incluía `transform: translateY(...)` e a animação usava `fill-mode: both`; assim, o `transform` permanecia aplicado após a entrada. Um ancestral transformado estabelece um containing block para descendentes `position: fixed`, fazendo o sidebar deixar de se posicionar em relação à viewport e rolar junto com o documento em determinados cenários.

## Correção

A casca `.app-shell` agora usa `ccn-shell-enter`, que anima somente `opacity`. Os movimentos com `transform` permanecem confinados aos componentes internos e não ancestrais do sidebar. O sidebar continua `position: fixed` no desktop e mantém o comportamento overlay responsivo em telas menores.

## Cobertura

`tests/test_navigation_scroll.py` inclui uma regressão que verifica que o shell usa a animação opacity-only, e que o keyframe de shell não inclui `transform`, `filter` ou `perspective`.

## Escopo

CSS/JS estáticos e versão. Sem alteração de banco, migração, regra operacional ou dado de produção.
