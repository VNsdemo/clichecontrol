# Regras operacionais incorporadas

## Estoque físico

- A pasta é identificada por número sequencial + armário + gaveta. Exemplo: `2934 - D 4`.
- Cada pasta representa somente um jogo. Não misturar jogos diferentes na mesma pasta.
- A pasta deve exibir os códigos identificadores do jogo. Quando existir o par, são incluídos código sem A e código com A.
- Endereço importado do DBFTP é uma referência de origem; não confirma sozinho a custódia física de cada placa. As placas importadas permanecem `Sem conferência` até validação do ADM.
- As placas podem ser retiradas todas de uma vez ou individualmente em situações específicas. O retorno usa a mesma lógica.
- O operador registra que a placa saiu da pasta/está com a Clicheria e quando retornou. Não registra PC nem máquina.
- Retirada/retorno não altera disponibilidade.

## Disponibilidade

- `available`: placa utilizável, mesmo se estiver na pasta, fora dela ou sob custódia externa.
- `damaged`: placa danificada e indisponível.
- `discarded`: placa física substituída/descartada, fora do estoque ativo.

## Códigos A e localização externa

- Código sem A: frente.
- Código com A: verso.
- Nos casos Ethos/KromiaLabel, a frente pode estar fora da PP Print desde a gravadora; o verso vem para PP Print.
- Os dois códigos continuam associados à mesma pasta lógica. A localização exibida/exportada pode ser diferente por código: empresa externa na frente e endereço físico da pasta no verso.
- A placa física tem custódia própria. Uma placa individual não pode estar simultaneamente em dois locais diferentes.

## Compartilhamento

- O mesmo número de clichê, quando é a mesma placa física e mesma cor, representa uma unidade física compartilhada.
- O vínculo placa↔código deve ser individual, não assumir que todos os códigos da pasta usam todas as placas.
- Diferença de cor para uma mesma identificação exige conferência e bloqueia associação automática.

## Regravação

- O ADM atualiza a ficha fora do Clichê Control antes de enviar para a gravadora.
- A nova identificação incrementa a versão final, por exemplo `30540.01.01` → `30540.01.02`.
- A placa antiga é descartada; a nova ocupa o lugar físico dela.
- A nova placa herda vínculos técnicos e localização/custódia da antiga. Os códigos que a utilizavam passam a apontar para a versão nova.
- A versão antiga permanece no histórico e não é contada como estoque disponível.
