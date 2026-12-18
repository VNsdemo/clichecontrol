# Validação técnica — Clichê Control Next 3.1.0

Data da validação: 04/12/2026  
Escopo: testes automatizados, migrações, importação dos arquivos reais recebidos e geração de uma cópia do DBFTP.  
Ambiente: bancada isolada; nenhum arquivo oficial foi sobrescrito.

## 1. Fontes usadas

- `DBFTP(2).xlsx` enviado para análise.
- `Cliches.xlsx` localizado na Biblioteca do usuário.
- Banco e código-fonte do pacote `ClicheControl-2.3.2.zip`.
- Materiais históricos das versões anteriores encontrados na Biblioteca, incluindo 2.1.0 e 3.2.0, além da documentação/changelogs disponíveis.

A pesquisa direta de todas as transcrições antigas da conta não está disponível nesta bancada. As regras históricas usadas no projeto vieram do contexto de conversas preservado e dos arquivos históricos acessíveis. Este documento não afirma que todas as conversas tenham sido lidas integralmente.

## 2. Importação real em banco temporário

### DBFTP(2).xlsx

| Medida | Resultado |
|---|---:|
| Linhas de origem preservadas na aba `DBFTP` | 13.567 |
| Códigos únicos | 13.566 |
| Grupo de código duplicado conflitante | 1 (`284459`) |
| Linhas preenchidas preservadas da aba `ENDEREÇO` | 1.689 |
| Registros/linhas técnicas preservadas em `SourceRecord` para DBFTP + ENDEREÇO | 15.256 |
| Posições/referências técnicas preservadas | 132.636 |
| Candidatos a identificador de placa criados para reconciliação | 30.581 |
| Vínculos candidato-placa/código | 65.744 |
| Pastas/endereço de origem identificados | 1.294 |
| Vínculos de códigos às pastas de origem | 1.889 |

O grupo duplicado `284459` é preservado como conflito com seus candidatos de origem. Nenhuma versão foi selecionada automaticamente.

### Cliches.xlsx

- Aba reconhecida: `Controle Clichês`.
- Cabeçalho na linha 2; registros a partir da linha 3.
- 30.569 linhas de origem preservadas, mantendo `NÚMERO`, `ITEM`, `SEQUÊNCIA`, `MÁQUINA`, `PERÍMETRO`, `ESPESSURA` e `PASTA`.
- 28.680 linhas com número em formato numérico reconhecível.
- 28.677 números numéricos únicos.
- Maior número reconhecido: `30.717`.
- Próximo número sugerido: `30.718`.
- O número é incorporado ao contador; a importação não cria automaticamente uma placa física para cada linha nem confunde número da placa com sequência de pasta ou sequência dentro do item.

### Estado físico após importação

- 30.581 candidatos a placa permaneceram sem conferência física.
- Nenhum candidato importado foi marcado como fisicamente conferido ou disponível pela simples presença no DBFTP/SQLite antigo.
- 771 candidatos possuem referência de custódia externa na fonte; ainda assim, a disponibilidade continua sem conferência até confirmação administrativa.
- Referência técnica, endereço de origem e custódia física são três conceitos distintos.

Foram criadas 3.537 ocorrências de revisão/pendência considerando os dois lotes de importação. Distribuição observada:

| Tipo | Ocorrências |
|---|---:|
| `plate_color_conflict` | 2.184 |
| `inventory_address_mismatch` | 1.035 |
| `shared_plate_location_conflict` | 178 |
| `folder_sequence_location_conflict` | 78 |
| `unclassified_inventory_location` | 44 |
| `incomplete_folder_address` | 5 |
| `address_code_missing_from_dbftp` | 2 |
| `code_multiple_source_locations` | 2 |
| `external_location_requires_review` | 2 |
| `front_reverse_folder_mismatch` | 2 |
| `sequence_number_shared_across_items` | 2 |
| `address_without_code` | 1 |
| `duplicate_code_conflict` | 1 |
| `same_number_multiple_positions_in_item` | 1 |

Elas não são correções automáticas e precisam ser tratadas no painel ADM. O total de 13.568 registros normalizados de item inclui dois placeholders necessários para preservar códigos que aparecem na aba `ENDEREÇO` mas não constam na aba principal `DBFTP`; as linhas originais continuam preservadas em `SourceRecord`.

## 3. Exportação de cópia do DBFTP

O exportador foi exercitado contra o arquivo real em modo de cópia. A fonte não foi alterada.

| Resultado no teste de exportação | Quantidade |
|---|---:|
| Linhas `INVENTÁRIO CLICHÊ` atualizadas | 238 |
| Linhas existentes de `ENDEREÇO` atualizadas | 73 |
| Linhas novas acrescentadas em `ENDEREÇO` | 165 |
| Itens com localização ambígua | 3 |
| Ambiguidades totais consideradas pelo exportador | 5 |

A saída foi reaberta e validada como XLSX, preservando as quatro abas. Comparação dos componentes internos do pacote XLSX mostrou que somente os XMLs das planilhas `DBFTP` e `ENDEREÇO` foram alterados. Os demais componentes/abas foram preservados. A coluna `MÁQUINA` existente foi mantida; `Antiga localização` não foi sobrescrita.

**Limite importante:** esse teste foi feito com a base física sem placas confirmadas. Portanto, atualizações de localização interna dependem da conferência e confirmação das pastas/placas no piloto. Os números acima descrevem uma execução de teste, não uma atualização geral aprovada pelo usuário.

## 4. Testes de software

- `pytest -q`: 15 testes aprovados.
- `python -m compileall -q app`: concluído.
- `node --check app/static/js/app.js`: concluído.
- `node --check app/static/js/api.js`: concluído.
- Alembic `upgrade head`: concluído em banco SQLite isolado.
- Alembic `check`: nenhuma operação de migração pendente.
- Alembic `downgrade base` e novo `upgrade head`: concluídos em banco temporário.

Os testes cobrem compartilhamento, pasta exclusiva por jogo, par normal/A sem duplicar placas fisicamente, Ethos/KromiaLabel, movimentação em lote e individual, disponibilidade, dano, regravação, permissões, importação idempotente, importação sem estoque físico fictício e exportação de cópia.

## 5. Não executado / ainda necessário

Esta versão **não está homologada para produção**. Ainda não foram executados:

- implantação em servidor corporativo real com Docker/Compose;
- validação em estação Windows gerenciada pela TI;
- teste de carga multiusuário no ambiente da empresa;
- homologação de HTTPS/proxy reverso corporativo;
- teste de backup e restauração em infraestrutura da PP Print;
- reconciliação/aprovação administrativa de todos os 3.537 conflitos;
- inventário físico real por pasta e placa;
- aprovação de uma cópia DBFTP por ADM/TI e adoção dessa cópia como nova fonte oficial;
- teste final da rotina de atualização do DBFTP enquanto o arquivo oficial está aberto por outros usuários.

## 6. Critério para liberar piloto

1. Fazer backup da base e arquivos que serão usados no piloto.
2. Importar DBFTP e Cliches.xlsx em ambiente isolado.
3. Resolver os conflitos prioritários de identificação, cor e endereço.
4. Conferir fisicamente um grupo pequeno de pastas, confirmando placa por placa.
5. Testar retirada/retorno com operador e ADM.
6. Gerar cópia de DBFTP e revisar diferença por código.
7. Homologar backup/restauração e concorrência antes de ampliar para toda a Clicheria.

**Conclusão:** 3.1.0 está validada tecnicamente na bancada para iniciar homologação controlada. Não deve ser usada como inventário oficial nem substituir a 2.3.2 antes do piloto aprovado.
