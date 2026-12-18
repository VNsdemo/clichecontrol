# Sincronização autorizada DBFTP ↔ Clichê Control — 4.2.0

## Princípio

A sincronização é bidirecional, mas não automática e não silenciosa. Somente um usuário **ADM** pode abrir a área de integração, calcular uma prévia e autorizar a aplicação. O Operador não tem permissão para importar ou exportar a base.

Cada operação exige duas ações independentes:

1. **Analisar**: o servidor lê o arquivo selecionado, calcula o SHA-256 e apresenta a comparação. A prévia não altera o banco nem o arquivo.
2. **Autorizar e aplicar**: o ADM marca a autorização explícita e confirma. O servidor valida que o arquivo recebido é exatamente o mesmo da prévia, usando o SHA-256 enviado na confirmação.

Se o arquivo for trocado depois da prévia, a autorização não corresponde ao conteúdo e a operação é recusada.

## DBFTP → Clichê Control

1. Abra **Painel ADM / configurações → Sincronização DBFTP**.
2. Em **DBFTP atualiza o Clichê Control**, selecione o arquivo DBFTP atual.
3. Clique em **Analisar alterações**.
4. Confira quantidade de códigos novos, alterados, sem mudança, conflitos, linhas de ENDEREÇO e posições técnicas. A prévia distingue `CÓDIGO` de `CÓDIGO CORTE` (origem do COBOL) e mostra divergências, valores compartilhados e formatos observados para conferência. Prefixos encontrados nas planilhas são apenas descrições dos dados de origem; não são requisitos de cadastro nem critérios para rejeitar uma busca.
5. Leia os exemplos e conflitos. Linhas duplicadas e divergentes não são escolhidas automaticamente; permanecem preservadas como pendências.
6. Marque **Autorizo atualizar o Clichê Control com este arquivo** e confirme a aplicação.

A aplicação grava uma nova importação, preserva snapshots das linhas de origem, mantém histórico e registra a ação na auditoria. Um arquivo com o mesmo SHA-256 já importado não é reaplicado desnecessariamente.

A importação atualiza a informação técnica de origem. Ela **não confirma fisicamente** uma placa, não libera disponibilidade e não transforma texto livre do inventário em localização física por adivinhação.

Os diagnósticos de identificadores são somente de leitura. Códigos, sufixos, códigos de impressão, GAR e relações múltiplas não são corrigidos automaticamente. Os endereços DBFTP ficam preservados como origem e não elevam o contador de pastas por causa do maior `SEQ.` encontrado.

## Clichê Control → DBFTP

1. Na mesma tela, em **Clichê Control atualiza o DBFTP**, selecione a versão do DBFTP que servirá de base.
2. Clique em **Analisar o que será atualizado**.
3. Confira quantas linhas do inventário serão atualizadas, quantos endereços estruturados serão alterados ou incluídos e quantos casos ambíguos ficarão sem alteração.
4. Marque **Autorizo gerar a cópia atualizada do DBFTP** e confirme.
5. O navegador baixa um novo arquivo `_ATUALIZADO_CLICHE_CONTROL.xlsx`.

A cópia atualiza somente endereços internos confirmados pelo ADM e vínculos externos reconhecidos e não ambíguos. Conflitos de código/localização, dados não mapeados e demais linhas permanecem preservados. A coluna de antiga localização, fórmulas e dados técnicos não relacionados não são apagados.

**O arquivo oficial não é sobrescrito pelo sistema.** O ADM/gestor da base deve comparar a cópia gerada, fazer backup do DBFTP compartilhado e somente então substituir a versão oficial conforme o procedimento interno da PP Print. Essa etapa externa é intencional: o programa não deve gravar silenciosamente em um arquivo da rede sem uma aprovação operacional final.

## Permissões e rastreabilidade

- **ADM**: prévia, autorização/aplicação da importação, geração de cópia de saída, gestão de contas, revisão de conflitos e auditoria.
- **Operador**: rotina de consulta, movimentação e impressão, sem acesso às operações administrativas.
- O backend valida o perfil, não apenas a visibilidade dos botões.
- Importações e exportações autorizadas geram registro de auditoria.
- A prévia é somente leitura.

## Sequência de pastas

A sequência de pastas é atribuída pelo servidor a partir do contador persistente. Pastas ativas/inativas, auditoria de criação e números `SEQ.` em snapshots da aba `ENDEREÇO` reservam valores já usados; registros de origem não avançam o contador pelo maior número isolado. O ADM pode avançá-lo com justificativa, mas não retroceder nem reutilizar valor reservado. Se outro ADM cadastrar uma pasta antes da confirmação, o sistema devolve conflito e solicita atualizar o cadastro.
