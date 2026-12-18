# Validação técnica — Clichê Control 4.0.0

Data: 04/12/2026. Ambiente isolado de teste; nenhuma planilha oficial foi alterada.

## Testes executados nesta montagem

- `pytest -q`: **18 passed**.
- Cópia isolada do banco real (157 MB) aberta pela aplicação.
- `/health/ready`: HTTP 200; banco disponível.
- Página inicial: HTTP 200.
- Login administrativo de teste: HTTP 200.
- Painel: HTTP 200, com 30.581 placas, 1.294 pastas, zero placas liberadas e 30.581 sem conferência.
- Pesquisa por código com duplicidade (`284459`): HTTP 200; item marcado com conflito.
- Pesquisa de pastas (`2934`): HTTP 200.
- Pesquisa reversa de placa (`P.04874`): HTTP 200; segue sem conferência física.
- Histórico de importações e fila de pendências: HTTP 200; 3.537 pendências disponíveis. A paginação retorna todas as 3.537 pendências e as 2.468 placas com revisão, em páginas de 100 registros.
- Gerenciamento de usuários: HTTP 200.
- Backup local via API `sqlite3.Connection.backup`: arquivo de 157 MB criado e `PRAGMA integrity_check` retornou `ok`.

## Testes herdados do núcleo 3.1.0 incluído

A suíte de 18 testes verifica pastas/jogos, vínculos compartilhados, pares sem A/com A, Ethos/KromiaLabel, movimentação em lote e individual, disponibilidade, dano, regravação (`30540.01.01` → `30540.01.02`), permissões, idempotência de importação e exportação de cópia DBFTP.

## Limites ainda não validados

- Docker/PostgreSQL 16 não foi iniciado nesta bancada; Docker não estava disponível.
- Não houve teste de carga ou concorrência em rede corporativa.
- Não houve homologação de HTTPS/proxy, backup/restauração pela TI ou validação em estação gerenciada.
- As 3.537 pendências e a conferência física continuam sendo trabalho administrativo real; o software não resolve essas decisões sozinho.

**Conclusão:** a instalação local com SQLite e a base real foi testada no ambiente desta entrega. A versão está pronta para iniciar homologação local, mas ainda não deve ser considerada homologada para produção multiusuário.
