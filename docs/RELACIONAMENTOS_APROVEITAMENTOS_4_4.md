# Relacionamentos e aproveitamentos — Clichê Control 4.6.0

## Identidade do código do item

O Código do item é distinto do identificador físico da placa. Quando o valor segue o formato numérico de seis dígitos, a interface separa os grupos para facilitar a leitura e também aceita a forma sem pontuação. O valor de origem do DBFTP permanece preservado. Prefixos presentes em arquivos históricos não definem o formato obrigatório do cadastro. Sufixos reconhecidos são mantidos após a formatação.

Os campos de origem `CÓDIGO`, `CÓDIGO IMPRESSÃO`, `CÓDIGO CORTE`, `GAR`, código anterior e projeto são armazenados e exibidos separadamente. `CÓDIGO CORTE` é a origem usada para localizar pelo COBOL; a planilha não tem uma coluna COBOL separada. A busca por qualquer valor de corte encontra os itens relacionados, sem transformar um corte compartilhado em vínculo individual nem sobrescrever os valores originais.

Identificadores físicos de placa, como `30540.01.01`, são exibidos sem aplicar a máscara do código do item.

## Frente e verso

Um código normal e seu correspondente terminado em `A` formam o par técnico frente/verso quando o par de seis dígitos é confirmado. Na situação comum, ambos são vinculados ao mesmo jogo e à mesma pasta/endereço. O sistema apresenta os dois códigos lado a lado.

Quando a frente estiver em Ethos ou KromiaLabel, a frente aparece com a localização externa e o verso permanece na localização da PP Print. O relacionamento entre os códigos continua visível. Localização externa não deve ser propagada para o verso.

## Compartilhamento / aproveitamento

A placa física é a unidade de estoque. Uma placa vinculada a vários códigos aparece uma vez no estoque e uma vez na contagem de placas. A tela de detalhes mostra:

- Placas utilizadas pelo código consultado;
- Quais outros códigos utilizam cada placa;
- Quais placas são compartilhadas e quais são exclusivas do item;
- Quantidade de placas em comum com cada item relacionado;
- Custódia, disponibilidade, localização e indicação de revisão física/técnica.

O sistema não infere compartilhamento só porque dois itens têm códigos parecidos, pertencem ao mesmo par frente/verso ou têm a mesma descrição. O relacionamento vem dos vínculos placa↔código registrados no catálogo.

## Segurança e dados

A tela é de consulta sobre os vínculos existentes. Alterações de cadastro, localização externa, sincronização DBFTP e confirmações físicas continuam sujeitas às permissões e trilhas de auditoria já existentes. A atualização não modifica dados ou planilhas oficiais automaticamente.
