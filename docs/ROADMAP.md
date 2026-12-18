# Evolução e homologação

## Entregue no 4.0.0

- [x] Aplicação web integrada (FastAPI + interface servida pela própria API).
- [x] Base real DBFTP e Cliches.xlsx importada e incluída na instalação local.
- [x] Preservação de linhas originais, duplicidades, snapshots, hashes e pendências de revisão.
- [x] Pastas/jogos, cadastro e vínculos placa↔código, frente/verso e custódia externa.
- [x] Retirada/retorno em lote e seleção individual, com histórico e auditoria.
- [x] Registro de dano, substituição versionada e descarte histórico.
- [x] Pesquisa geral e pesquisa reversa por placa.
- [x] Geração de cópia atualizada do DBFTP, sem sobrescrever o original.
- [x] Perfis ADM e Operador, sessões e proteção CSRF.
- [x] Paginação completa de pendências e placas em revisão.
- [x] Backup local consistente e suíte automatizada.
- [x] Rotina manual de backup externo validado com manifesto SHA-256 e retenção; agendamento corporativo permanece com a TI.

## Homologação ainda necessária no ambiente PP Print

- [ ] Instalação Windows em estação gerenciada e teste com política corporativa.
- [ ] Implantação PostgreSQL/Docker, HTTPS, proxy, DNS e backup sob responsabilidade da TI.
- [ ] Teste de carga e concorrência com o número real de usuários simultâneos.
- [ ] Validação física de amostra de pastas/placas com ADM e Operadores.
- [ ] Aprovação do fluxo de revisão e dos campos/endereço a atualizar na cópia do DBFTP.
- [ ] Exercício documentado de restauração e autorização formal antes do uso de produção.

A implantação na rede e a conferência de estoque não são presumidas como concluídas.
