# Clear / Liquid Workspace 3.0

## Conceito visual

Recriação visual do frontend React do Clichê Control: uma aplicação operacional clara e minimalista, com conteúdo sólido e legível e vidro reservado à navegação e aos controles flutuantes. A sidebar e a barra superior usam um material translúcido com blur, reflexos e uma lente SVG de refração de baixa intensidade. Tabelas, formulários, resultados e dados continuam em superfícies opacas para preservar contraste.

## Acesso paralelo

A interface nova é ativada por `?ui=fresh`:

- Desenvolvimento: `http://127.0.0.1:5174/?ui=fresh#/dashboard`
- Build local servido pelo FastAPI: `http://127.0.0.1:8000/react?ui=fresh#/dashboard`

Remover o parâmetro `?ui=fresh` retorna à interface anterior. Não há mudança na rota `/` da SPA original.

## Arquitetura preservada

- Reutiliza o router, autenticação, serviços, permissões e módulos React existentes.
- Mantém os endpoints FastAPI e o modelo operacional existentes.
- Não adiciona tabelas, colunas ou migrações.
- Não altera banco, `.env`, uploads, planilhas DBFTP, API nem a SPA original.
- A interface continua a usar a API existente; não há um banco paralelo ou cópia de dados.

## Material Liquid Glass

O efeito usa SVG `feDisplacementMap` com mapa de lente gerado em Canvas para uma refração discreta, separação de canal RGB muito reduzida, reflexos especulares e `backdrop-filter` nas superfícies funcionais. A intensidade foi reduzida para evitar a aparência de acrílico grosso da experiência anterior.

O princípio de composição segue a orientação da Apple: Liquid Glass na camada de controles/navegação, não sobre as superfícies de conteúdo.

## Instalação incremental

Base aceita: backend `4.8.2` e frontend `2.2.3` ou `2.2.4`. Execute `INSTALAR_CLEAR_LIQUID_3_0.ps1` com a raiz do projeto. O script exige dependências npm já instaladas, cria backup dos arquivos e bundle, executa TypeScript, Vitest e Vite build; qualquer falha provoca rollback.

## Limites de verificação nesta entrega

O pacote foi inspecionado e seus fontes passaram por análise sintática de TypeScript/JSX e CSS. A suíte Python usa SQLite temporário e não abre o banco operacional. O build Vite, a suíte Vitest e a inspeção visual em navegador precisam ser executados na estação Windows: as dependências npm não puderam ser instaladas integralmente neste ambiente. Não se afirma que esses testes foram aprovados aqui.
