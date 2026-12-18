# Guia operacional — Clichê Control 4.6.0

## Primeiro acesso

1. O ADM cria a conta inicial em `CRIAR_ADMIN.ps1`.
2. Depois de entrar, abra **Revisões pendentes** para entender os conflitos já importados. A tela separa conflitos da fonte e placas cuja identificação/cor precisa de conferência. Cada lista é paginada em 100 registros; use Anterior/Próxima para percorrer todos os registros, sem truncamento dos milhares de itens importados.
3. Crie os acessos de cada pessoa em **Usuários e acessos**. Use somente ADM para quem realmente pode alterar cadastros e aprovar endereços. Os demais recebem perfil **Operador**.

## Conferir placa e endereço físico

A importação traz referências técnicas e candidatos a placa; ela não comprova que a placa está na empresa ou naquela pasta.

1. Pesquise o código, número de placa ou pasta em **Pesquisa geral**.
2. Abra **Placas** ou entre na pasta correspondente.
3. Resolva primeiro qualquer pendência de cor/identificação exibida para a placa.
4. Use **Conferir físico** e selecione a custódia verdadeira: guardada na pasta, com a Clicheria ou em empresa externa.
5. Para placa guardada internamente, informe a pasta que foi conferida. Para custódia externa, informe Ethos/KromiaLabel conforme o caso.
6. Só depois da confirmação a placa passa a contar como disponível.

Não confirme em massa só porque a linha aparece no DBFTP. A conferência é da placa física individual.

## Cadastrar pasta e associar placa

1. Em **Pastas e jogos**, ADM seleciona **Nova pasta**.
2. Informe sequência, armário e gaveta; inclua os códigos que identificam aquele mesmo jogo.
3. No detalhe da pasta, confira **Frente** e **Verso** e use **Definir Ethos/KromiaLabel** no código de frente que fica em uma dessas empresas. Código do item e COBOL permanecem campos separados; ao salvar, o sistema registra a custódia externa das placas de frente vinculadas, sem declará-las disponíveis.
4. Use **Imprimir identificadores** para emitir um localizador por código vinculado. Cada folha distingue produto, corte/COBOL, código de impressão e lado; a localização externa da frente é identificada separadamente do endereço interno do verso.
5. Para cadastrar placas, escolha **Associar placa**.
6. Informe o código físico completo, cor, Pantone se houver, posição e os códigos que realmente usam aquela placa.
7. Não marque automaticamente todos os códigos da pasta como usuários de todas as placas. Compartilhamento deve ser explícito por placa/posição.

## Retirada e retorno

1. Operador abre **Movimentações**.
2. Busca a pasta por número, endereço ou código e seleciona o jogo.
3. Escolhe **Retirada da pasta → Clicheria** ou **Retorno → pasta**.
4. O padrão é **Tudo de uma vez**. Para uma exceção, escolha **Selecionar placas específicas**.
5. Confirma a operação. O sistema registra usuário, data/hora, placa e histórico.

A OP pode ser informada no lote quando fizer parte do processo. Retirada e retorno não mudam a disponibilidade da placa; mudam apenas sua custódia. O histórico do item também permite registrar Recebido, Guardado, Colado, Em máquina, Descolado ou Outro sem criar um módulo separado de OP.

## Dano e regravação

1. Quando uma placa apresentar dano, use **Registrar dano** e descreva o problema. A placa fica indisponível.
2. Atualize a identificação na ficha técnica fora do Clichê Control e envie a ficha atualizada à gravadora, conforme o processo da PP Print.
3. Aguarde a nova placa chegar e ser colocada no lugar da antiga.
4. ADM abre **Substituir** na placa danificada. O campo já sugere a próxima versão, incrementando o último segmento: `30540.01.01` → `30540.01.02`.
5. Confirme o código novo e registre observação. A nova versão assume os vínculos, cor e custódia/localização da anterior; a antiga fica descartada e continua visível no histórico.

Não registre a substituição antes da chegada/instalação física da nova placa. O sistema interpreta essa ação como confirmação da substituição concluída.

## Pesquisa e conflitos

- **Pesquisa geral** reúne resultados de código, placa e pasta.
- Código duplicado ou com localização/cor conflitante deve ser resolvido em **Revisões pendentes**. Registrar análise cria trilha de auditoria, mas não reescreve automaticamente a linha da planilha.
- Para conflito de localização da placa, o ADM informa a única pasta que conferiu e registra uma justificativa; isso não libera a placa. Depois, ainda é obrigatório usar **Conferir físico**.
- Para divergência de Pantone, o ADM informa o código conferido ou `Sem Pantone`; a revisão não pode ser encerrada apenas com a cor.
- A coluna `Antiga localização` permanece preservada.
- Sequência, armário e gaveta divergentes não devem ser resolvidos por palpite.

## Atualização do DBFTP

1. ADM abre **Integrações** e seleciona uma cópia atual do DBFTP.
2. Gera **cópia atualizada do DBFTP**.
3. Confere o total de linhas atualizadas e as ambiguidades que permaneceram sem alteração.
4. Abre a cópia gerada, verifica as abas `DBFTP` e `ENDEREÇO`, revisa diferenças e obtém aprovação interna.
5. Somente a equipe responsável decide se a cópia aprovada será adotada como nova fonte oficial.

O Clichê Control não sobrescreve o DBFTP original.
