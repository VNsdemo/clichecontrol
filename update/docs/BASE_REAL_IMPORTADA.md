# Base real incluída nesta entrega

Este documento registra fotografias históricas das planilhas e do banco em datas indicadas abaixo. Prefixos e amostras descrevem somente os arquivos lidos naquela data; não estabelecem formatos obrigatórios de Código do item ou COBOL.

**Data da fotografia da fonte:** 04/12/2026. Arquivos lidos em modo somente leitura; as fontes oficiais não foram editadas.

| Fonte | Dados preservados | SHA-256 |
|---|---:|---|
| `DBFTP(2).xlsx` — aba `DBFTP` | 13.567 linhas; 13.566 códigos únicos e 1 grupo duplicado conflitante | `ed65667df373f7097efafefd1570ba5d39c3076316315b54b38e70f066a2ecff` |
| `DBFTP(2).xlsx` — aba `ENDEREÇO` | 1.689 linhas preenchidas | Mesmo arquivo acima |
| `Cliches.xlsx` — aba `Controle Clichês` | 30.569 linhas; 30.569 preservadas, 28.677 números numéricos únicos | `145d06b96c7c9a05182d892ff197df8798cdf4a3a77bb3b3ad62648a00fa6b41` |

## Conteúdo já carregado no banco local

| Tabela / entidade | Registros |
|---|---:|
| Itens normalizados | 13.568 |
| Referências técnicas | 132.636 |
| Pastas/endereço de origem | 1.294 |
| Vínculos código↔pasta | 1.889 |
| Candidatos a placa | 30.581 |
| Vínculos candidato↔código | 65.744 |
| Linhas originais preservadas (`SourceRecord`) | 45.825 |
| Pendências de revisão | 3.537 |
| Lotes de importação | 2 |

O banco não contém contas de usuário. O primeiro ADM deve ser criado pelo comando `CRIAR_ADMIN.ps1`.

## Interpretação segura

- Os 30.581 registros de placa permanecem `unverified`, `physical_verified=false`; disponibilidade confirmada = zero.
- Endereços importados são referências de origem e não conferência de presença física.
- O grupo duplicado `284459` foi preservado como conflito, sem escolher uma das linhas.
- Divergências de cor, localização externa, endereços múltiplos e números de pasta compartilhados permanecem na fila ADM.
- Próximo número simples sugerido a partir de `Cliches.xlsx`: `30718`. Isso não compõe automaticamente um identificador pontuado como `30540.01.01`.
- `SEQUÊNCIA` da planilha Cliches.xlsx não é a sequência da pasta.

As cópias byte-a-byte das duas planilhas estão em `private/uploads/source-snapshots/`, e os hashes correspondem aos registrados nos lotes de importação.

## Auditoria do banco local — 11/12/2026

Os números acima descrevem a fotografia de importação da entrega, não o estado atual do banco. A auditoria posterior encontrou:

| Entidade | Registros atuais |
|---|---:|
| Itens | 13.600 |
| Itens cujo código começa com 37 / 47 | 824 / 0 |
| Referências técnicas | 398.318 |
| Pastas (ativas / inativas) | 1.299 (1.297 / 2) |
| Maior número de pasta registrado | 21.120 |
| Vínculos item↔pasta | 1.895 |
| Placas físicas | 30.654 |
| Vínculos placa↔item | 65.896 |
| Registros de origem / pendências / lotes de importação | 106.956 / 10.603 / 5 |
| Lotes de movimentação / eventos | 0 / 0 |

O SQLite passou em `PRAGMA integrity_check` e `PRAGMA foreign_key_check`. Não foram encontrados códigos de item duplicados, números de pasta duplicados ou itens vinculados a várias pastas. A sequência persistida estava em `3.032`. A regra anterior sugeria incorretamente `21.121` por usar a maior pasta inativa como marca d'água; essa lógica foi substituída sem renumerar registros.

Na base carregada, `Item.code` tem 824 valores começando com 37 e nenhum começando com 47. Isso não significa ausência de cortes 47: os identificadores ficam em colunas distintas no DBFTP.

## Atualização: revisão do DBFTP atual e sequência de pastas

A regra operacional confirmada pela PP Print é: `CÓDIGO` identifica o produto (normalmente 37); `CÓDIGO CORTE` identifica corte/COBOL (normalmente 47). Não há coluna COBOL separada. `CÓDIGO IMPRESSÃO`, GAR, código anterior e projeto continuam independentes. A busca por um corte pode retornar vários produtos; não se presume associação um-para-um.

A prévia somente leitura da planilha DBFTP atual encontrou 4 códigos novos, 78 códigos com alterações, 165 endereços novos, 12 divergências de endereço e um grupo de códigos duplicados conflitantes. Na aba `ENDEREÇO`, o maior valor isolado é 21.120, mas a sequência operacional confirmada pelo usuário termina em 3.037. A planilha **não foi importada**.

Na mesma planilha, 825 registros têm `CÓDIGO` iniciado em 37; 821 deles têm `CÓDIGO CORTE` iniciado em 47. Foram preservadas para revisão 4 exceções com corte iniciado em 37, 2 divergências entre produto e impressão e 6 códigos de corte 47 compartilhados por produtos diferentes. A aba `ENDEREÇO` contém 78 números associados a mais de uma localização; nenhum deles foi resolvido por heurística.

Na leitura detalhada do arquivo atual, há 815 valores distintos iniciados por 47 em `CÓDIGO CORTE`, incluindo `47064A`, que foge ao formato mais comum de seis dígitos. A busca também aceita sua forma pontuada `47.064.A`, mas a prévia sinaliza o valor para revisão e não altera a fonte. O código primário `284459` aparece em duas linhas com cortes diferentes (`384453` e `384526`); ambas permanecem em conflito, sem escolha automática. A planilha segue sem importação.

O arquivo também contém sufixos `B`, `C` e `/A` (por exemplo, `300012B` e `281840/A`). A pesquisa aceita as formas pontuadas correspondentes, sem alterar os valores originais nem tratar esses sufixos como equivalentes. O pareamento legado continua restrito ao padrão de seis dígitos com sufixo terminal `A`.

A prévia de endereço agora detalha os 2 códigos válidos com múltiplas localizações e todos os 78 números de `SEQ.` que apontam para mais de um armário/gaveta na base atual; mostra os locais, códigos e linhas de origem para revisão antes da autorização (até 100 conflitos por arquivo). Também identifica 3 linhas da origem sem código utilizável (uma célula vazia e duas com `-`), em vez de tratar `-` como identificador de produto. Nesta comparação, nenhuma dessas sequências colidiu com o endereço de uma pasta já cadastrada. Nenhuma localização é escolhida automaticamente.

A mesma prévia sinaliza 5 linhas da planilha atual com `SEQ.` numérica sem armário e/ou gaveta (linhas 1.092, 1.093 e 1.536–1.538). Elas não formam uma localização interna completa; o sistema mostra código, sequência e linha para revisão, sem completar o endereço nem criar pastas a partir dessas linhas.

O contador local foi avançado com registro de auditoria de `3.032` para `3.038`, conforme a confirmação operacional do último número usado. Os números históricos das 1.299 pastas, incluindo as duas inativas e a pasta 21.120, foram preservados sem alteração. O alocador usa o contador persistente, pula números já presentes em pastas, auditoria ou snapshots ENDEREÇO e não permite retrocesso/reutilização; importar um DBFTP não avança o contador pelo maior `SEQ.` isolado.

## Atualização: códigos relacionados pelo conjunto de placas

Ao sugerir códigos para uma pasta, o sistema agora inclui o par legado com sufixo `A` e procura outros itens que compartilham **o conjunto completo e atual de placas técnicas**. Sobreposição parcial de placas, produto, código de corte/COBOL ou GAR, isoladamente, não cria vínculo. Isso preserva conjuntos distintos que compartilham apenas a mesma GAR. A prévia informa os códigos e as placas que justificam cada grupo antes do cadastro.

Na base local atual, 3.109 itens têm placas técnicas ativas e atuais; foram encontrados 746 conjuntos idênticos compartilhados, com no máximo 10 códigos por conjunto. Para `37.901.2` (`379012`, GAR `BR-000440`), o DBFTP relaciona seis placas de frente (`P.30612.01.01` a `P.30617.01.01`), idênticas às de `37.902.5` (`379025`). Os sufixos `A` desses dois códigos usam em comum a placa de verso `P.30618.01.01`. Assim, o grupo resolvido contém `379012`, `379012A`, `379025` e `379025A`. Outros itens na mesma GAR usam conjuntos diferentes e não são incluídos por causa da GAR.

A pasta `3038` já existente continua sem alteração automática: no momento da verificação, contém `379012` e `379012A`; `379025` e `379025A` ainda não estão vinculados. Um administrador pode usar **Incluir códigos com placas iguais** no detalhe da pasta para completar esses vínculos com validação e auditoria. As placas mostradas como técnicas representam uso no cadastro e não confirmam presença física na pasta; nenhuma placa foi movida nem marcada como conferida por essa funcionalidade.
