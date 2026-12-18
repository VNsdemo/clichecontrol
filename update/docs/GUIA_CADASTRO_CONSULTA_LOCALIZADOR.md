# Fluxo operacional — Clichê Control 4.6.0

## Navegação principal

O menu foi separado por frequência de uso:

- **Rotina**: Início, Consulta, Pastas e jogos, Movimentações, Histórico e Localizador / impressão.
- **Controle físico**: Aproveitamentos e Placas físicas.
- **Administração**: Painel ADM / configurações (somente ADM).

A tela Início funciona como um lançador de tarefas, não como um painel de indicadores. Ela apresenta o caminho mais comum: cadastrar, consultar, imprimir e movimentar. Os números e controles administrativos ficam no Painel ADM.

## 1. Cadastro de localização

Disponível para ADM. O endereço pertence à pasta/jogo, não ao código isolado. Há três tarefas:

1. Criar a próxima pasta e associar um ou mais códigos.
2. Adicionar códigos a uma pasta existente.
3. Alterar armário/gaveta da pasta existente.

A sequência usa um contador persistente e crescente. O servidor pula qualquer número reservado por pastas ativas/inativas, auditoria ou snapshots da aba `ENDEREÇO`; um número alto isolado não avança o contador. Importar o DBFTP preserva as referências, mas não muda a sequência. O ADM pode avançá-la com justificativa, nunca retrocedê-la ou reutilizar números. Se outra pessoa gerar uma pasta entre a abertura do formulário e o salvamento, atualize o cadastro e tente novamente.

Uma pasta representa um jogo. Alterar o armário/gaveta da pasta altera o endereço de todos os códigos vinculados. A operação fica na auditoria.

Cadastrar endereço não significa ter visto fisicamente todas as placas. A conferência física é independente.

## 2. Consulta

Pesquise pelo Código do item ou COBOL, com ou sem a pontuação apresentada pelo sistema. A busca também aceita códigos de impressão, GAR, código anterior, projeto, descrição, número da pasta, armário e gaveta. No DBFTP, `CÓDIGO` e `CÓDIGO CORTE` são colunas distintas; não confunda `CÓDIGO IMPRESSÃO` ou GAR com qualquer uma delas. Prefixos encontrados em arquivos são observações da fonte, não um formato obrigatório. A prévia identifica cortes compartilhados e divergências para revisão, sem escolher vínculos nem corrigir dados automaticamente. A consulta mostra o endereço e a situação da origem, inclusive quando o endereço importado ainda precisa ser conferido.

A localização externa (por exemplo, Ethos/KromiaLabel) é exibida separadamente do endereço interno. Localização e disponibilidade são conceitos diferentes.

## 3. Localizador / impressão

Pesquise e selecione um ou vários códigos para preparar o PDF A4 paisagem. O lote aceita até 100 códigos, cada um em sua própria página. O modelo destaca código, descrição, até dez posições técnicas e endereço/localização. Também é possível abrir o Localizador a partir da Consulta. A geração é registrada na auditoria.

## 4. Movimentações

Identifique o código do item ou a pasta para chegar ao jogo correspondente. Retirada e retorno podem ser feitas por pasta (lote) ou individualmente para exceções. A OP é opcional e fica vinculada ao lote e aos eventos do histórico; não há módulo independente de OP. Essas ações atualizam a custódia, não a disponibilidade. Placa danificada fica indisponível; uma placa substituída fica no histórico como descartada.

O histórico do item também permite registrar os estados Recebido, Guardado, Colado, Em máquina, Descolado e Outro. Esses eventos não alteram a custódia da placa. A OP pode ser informada no registro de movimentação quando necessário; não existe um módulo independente de OP.

## 5. Painel ADM / configurações

Concentra as ações administrativas:

- sincronização DBFTP nos dois sentidos;
- usuários e permissões (somente perfis ADM e Operador);
- conflitos e pendências de conferência;
- auditoria e sequência automática de pastas.

Consulte `docs/SINCRONIZACAO_DBFTP_4_2.md` antes de importar ou gerar cópia atualizada do DBFTP.
