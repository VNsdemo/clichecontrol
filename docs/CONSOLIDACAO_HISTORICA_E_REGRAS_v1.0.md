# Clichê Control Next — Consolidação histórica e regras de negócio

**Versão:** 1.0  
**Data de consolidação:** 04/12/2026  
**Uso:** interno — PP Print  
**Status:** base consolidada para orientar a próxima implementação; ainda requer homologação operacional e técnica.

---

## 0. Como este documento foi construído e limites da pesquisa

A consolidação cruza:

1. As regras confirmadas pelo usuário na conversa atual;
2. O pacote atual enviado `ClicheControl-2.3.2.zip` e a auditoria técnica feita em cópia isolada;
3. Pacotes históricos disponíveis na Biblioteca, incluindo as linhas 2.1.0 e 3.2.0, seus changelogs, matriz funcional, especificações operacionais, guia rápido e regras operacionais;
4. A planilha atual `DBFTP(2).xlsx`;
5. A planilha histórica/operacional `Cliches.xlsx`;
6. Arquivo histórico `CONTEXTO_HISTORICO_ARTES.md`, usado apenas para preservar semântica e campos de origem — não para ampliar o escopo de cadastro de fichas.

**Limite importante:** não há uma ferramenta disponível nesta sessão que permita pesquisar e ler integralmente todas as transcrições de todos os chats antigos da conta. Portanto, não afirmo ter revisado cada mensagem histórica. A pesquisa recuperou documentos, pacotes, arquivos e decisões salvas relacionadas ao projeto, além do contexto histórico disponível. Onde não há evidência suficiente, o item está marcado como pendente ou hipótese.

### Hierarquia de autoridade das regras

1. **Confirmado na conversa atual:** prevalece sobre comportamentos antigos do software.
2. **Dados atuais do DBFTP/Cliches.xlsx:** evidência da estrutura e conteúdo de origem, mas não prova por si só o estado físico atual.
3. **Documentação e código de versões anteriores:** fonte de funcionalidades históricas; deve ser comparada com a operação atual.
4. **Inferência técnica:** nunca vira regra de produção sem validação.

---

## 1. Missão e limites do produto

O Clichê Control Next é um sistema de **estoque físico, localização e rastreabilidade de placas de clichê** para a PP Print, incluindo placas mantidas em empresas externas.

O cadastro técnico dos itens e a criação das fichas continuam no processo já existente da empresa. O sistema não deve recriar esse processo.

### Dentro do escopo

- Importar e preservar o cadastro técnico já existente no DBFTP;
- Consultar códigos, itens, cores e referências de clichê;
- Controlar placas físicas individualmente, sem duplicar estoque por código relacionado;
- Controlar jogos, pastas, armários e gavetas;
- Relacionar vários códigos à mesma placa e ao mesmo jogo, inclusive compartilhamento parcial;
- Controlar custódia/localização atual por placa;
- Registrar retirada e retorno da Clicheria em lote ou por seleção excepcional;
- Controlar dano, indisponibilidade, descarte e substituição versionada;
- Consultar placas mantidas em Ethos/KromiaLabel;
- Preservar histórico e auditoria;
- Atualizar endereços no DBFTP, por cópia controlada, após homologação.

### Fora do escopo operacional principal

- Criar ficha técnica de item;
- Cadastrar especificações de produção que já são mantidas no DBFTP/ficha;
- Gerenciar pedidos, prazos ou a fila da gravadora;
- Controlar OP, PCS, PC ou máquina durante as movimentações comuns da Clicheria;
- Controlar a produção em si.

A máquina e outros atributos existentes em fontes históricas podem ser preservados para referência, mas não serão obrigatórios na movimentação diária.

### Planilhas que se deseja reduzir ou aposentar

- `Cliches.xlsx`: controle de numeração/referências; deve ser incorporada após classificação exata de seus campos e validação dos registros.
- `Planilha de Distorção PP-PRINT 01.xlsx` e `Planilha de Cálculo-2024.xlsx` (somente aba Passo Compensado): foram mencionadas historicamente como candidatas a consolidação. **Não fazem parte do núcleo de estoque físico confirmado nesta fase.** Avaliar em trilha separada antes de incluí-las no escopo.

Nenhuma planilha auxiliar deve ser desativada antes de a função equivalente estar implementada, conferida e aprovada.

---

## 2. Vocabulário e entidades — não misturar conceitos

| Entidade | Significado |
|---|---|
| Item/código | Registro técnico existente no DBFTP. Um item pode ter mais de um código/processo. |
| Código sem A | Identifica a frente quando há o par frente/verso descrito pelo usuário. |
| Código com A | Identifica o verso quando existe o par frente/verso. |
| Referência técnica | Campo/posição/cor/Pantone/número encontrado na ficha ou DBFTP; pode ou não ser uma placa física individual. |
| Placa física | Unidade real de estoque. O mesmo identificador físico compartilhado por códigos diferentes deve existir uma única vez no estoque. |
| Vínculo código–placa | Relação entre uma placa e cada código/posição que a utiliza. Permite compartilhamento total ou parcial. |
| Jogo | Conjunto lógico de placas associado a um item/processo ou conjunto de códigos relacionados. |
| Pasta | Recipiente físico identificado por número sequencial, armário e gaveta. Uma pasta só pode conter um jogo. |
| Custódia/localização | Onde a placa está fisicamente agora: guardada na pasta, fora da pasta/sob Clicheria ou em parceiro externo. |
| Condição/disponibilidade | Se a placa está apta a ser utilizada. É independente da custódia. |
| Versão física | Relação entre a placa danificada anterior e a placa nova que a substitui. |
| Evento de movimentação | Registro imutável de retirada, retorno ou outra mudança física, com usuário e horário. |

### Identificadores distintos que não podem ser confundidos

Há ao menos três sequências/numerações diferentes nas fontes:

1. **Número da placa:** identificador da placa física (ex.: referências `P.01031`, ou versão física `30540.01.01`).
2. **Sequência da placa dentro do item:** coluna `SEQUÊNCIA` em `Cliches.xlsx`, aparentemente usada para indicar a posição/ordem dentro do conjunto (valores observados de 1 a 10; interpretação a validar).
3. **Número sequencial da pasta:** `SEQ.` da aba `ENDEREÇO` do DBFTP, combinado com `ARMÁRIO` e `GAVETA` (ex.: `2934 - D4`).

Esses campos não podem ser tratados como uma mesma sequência.

---

## 3. Regras confirmadas pelo usuário na conversa atual

### 3.1 Identidade e compartilhamento das placas

- Uma mesma arte/item pode ter vários códigos de produção por diferenças de processo, sentido de impressão, verniz ou outra característica.
- Códigos diferentes podem utilizar todas as mesmas placas ou apenas parte delas.
- A ficha do item identifica reaproveitamento pelo mesmo número de clichê na mesma cor.
- O usuário confirmou que números de placas diferentes não podem ser iguais; o identificador repetido entre códigos representa a mesma placa física, não uma segunda unidade de estoque.
- A cor deve ser preservada e usada como validação. Se o mesmo número aparecer com cor divergente na origem, gerar conflito para análise; não criar duas placas nem escolher uma cor automaticamente.
- Uma placa compartilhada deve ter um único registro físico e vários vínculos técnicos.
- Compartilhar uma placa não implica que todas as placas dos códigos sejam iguais.

### 3.2 Pastas e localização

- Exemplo de endereço: `2934 - D4`.
- `2934` = número sequencial da pasta.
- `D` = armário.
- `4` = gaveta.
- A sequência identifica a pasta e é diferente do número/identificador da placa.
- Cada pasta guarda somente placas de um único jogo; não misturar jogos diferentes.
- Uma pasta/jogo pode listar vários códigos relacionados, inclusive código normal e código com A.
- Se uma placa for retirada, ela continua vinculada à pasta de origem para rastreabilidade e retorno, mas sua custódia passa a indicar que está fora da pasta.

### 3.3 Códigos normal e A

- O código sem A representa a frente.
- O código terminado em A representa o verso.
- Quando o item roda em duas etapas na Comexi ou Bravia, há os dois processos; o par deve continuar identificável.
- Para trabalhos na KromiaLabel ou Ethos:
  - a frente (código sem A) vai diretamente da gravadora para a empresa externa e permanece lá;
  - o verso (código com A) vai para a PP Print;
  - a pasta física da PP Print deve apresentar ambos os identificadores;
  - para a frente, a localização exibida é o nome do parceiro (`Ethos` ou `KromiaLabel`), não o endereço do armário;
  - para o verso, aparece o endereço interno da pasta.
- Os dois códigos continuam distintos no DBFTP; não fundir registros.
- O pareamento automático deve ocorrer somente quando a variante normal e a variante com A forem correspondentes segundo regra validada. Formas literais como `/A` não devem ser emparelhadas automaticamente.
- Não presumir que todo código sem A esteja fora da PP Print; local externo precisa de evidência ou classificação explícita do ADM.

### 3.4 Ciclo físico

1. As placas chegam da gravadora ao responsável da PP Print (exceto frente de Ethos/KromiaLabel, que vai diretamente ao parceiro externo).
2. O responsável confere as placas, define/cria a localização e encaminha o material à Clicheria.
3. A Clicheria cria/prepara a pasta física e guarda os clichês.
4. Quando necessário, retira as placas da pasta e as cola/prepara nos PCs.
5. As placas vão e voltam da máquina; depois são descoladas e guardadas novamente.
6. O sistema não precisa perguntar em qual PC ou máquina cada placa foi colada. Para o fluxo diário, basta registrar que saiu da pasta e depois retornou.

### 3.5 Movimentações

- Padrão: selecionar a pasta e movimentar todas as placas guardadas nela de uma vez.
- Exceção: permitir selecionar uma ou algumas placas específicas.
- A mesma lógica vale para retirada e retorno.
- Registrar usuário, data/hora, lista de placas e origem/destino.
- Não exigir OP, PC, PCS ou máquina na movimentação diária.
- A movimentação não altera a disponibilidade da placa.

**Complemento da instrução atual (11/12/2026):** além da custódia física das placas acima, cada item pode receber eventos operacionais com os estados `Recebido`, `Guardado`, `Colado`, `Em máquina`, `Descolado` e `Outro`. Esses estados pertencem ao histórico do item e não alteram a custódia nem a disponibilidade das placas. O registro pode incluir OP, observação e snapshot da pasta/localização. Não se impõe uma sequência obrigatória entre estados; os eventos preservam a ordem e o estado anterior observado.

### 3.6 Condição e disponibilidade

- Guardada na pasta: disponível.
- Fora da pasta/sob a Clicheria: disponível.
- Colada ou em uso: disponível.
- Em parceiro externo: disponível, desde que não esteja danificada.
- Danificada: indisponível.
- Disponibilidade não pode ser inferida da localização.
- Placa descartada após substituição não é estoque ativo; permanece apenas no histórico.

### 3.7 Dano, regravação e substituição

- Quando uma placa danifica, a PP Print atualiza primeiro a ficha técnica fora do Clichê Control, mudando a última parte da identificação (ex.: `30540.01.01` → `30540.01.02`).
- A ficha atualizada é enviada à gravadora. O Clichê Control não gerencia o fluxo/prazo da gravadora.
- Quando a placa nova retorna, a placa antiga é descartada e a nova ocupa seu lugar físico.
- A nova versão assume todos os vínculos/códigos que utilizavam a antiga.
- O histórico da placa antiga deve ser preservado, sem contar a versão antiga como estoque ativo/disponível.
- A substituição deve preservar o endereço/local físico anterior, salvo mudança explicitamente registrada.
- A nova versão não deve ser contada como segunda placa disponível junto da antiga.

### 3.8 Perfis de uso

- Dois perfis/ambientes fundamentais: **ADM** e **Produção/Clicheria**.
- ADM administra regras, pastas, endereços, conflitos, compartilhamentos, danos, versões e sincronização DBFTP.
- Produção/Clicheria consulta e executa movimentações físicas simplificadas.
- Funcionalidades históricas de Artes/Qualidade devem ser distribuídas no ADM, sem criar terceiro perfil operacional nesta fase, salvo nova decisão.

### 3.9 DBFTP

- O DBFTP é a fonte técnica já existente; não recadastrar os itens.
- O Clichê Control deve preservar códigos, descrições, cores, referências técnicas e vínculos.
- Quando o endereço da pasta/jogo mudar, atualizar os códigos relacionados no DBFTP, respeitando localizações diferentes para frente externa e verso interno.
- A atualização deve abranger o campo `INVENTÁRIO CLICHÊ` em `DBFTP` e a tabela estruturada `ENDEREÇO`, após aprovação/homologação.
- Preservar `Antiga localização` como histórico; não sobrescrever.
- A escrita oficial deve ser segura, com cópia de backup, prévia de diferenças, confirmação humana, log de antes/depois e possibilidade de restauração.

---

## 4. O que as versões antigas já faziam — inventário histórico de capacidades

Os documentos das versões históricas (linha 1.2.1 a 3.2.0, arquivos disponíveis de outubro/novembro de 2026) mostram estas capacidades. A presença no changelog prova que foram planejadas/implementadas naquela versão segundo a documentação; não prova por si só que continuam funcionando na instalação 2.3.2.

| Linha/versão histórica | Capacidade registrada | Decisão para o Next |
|---|---|---|
| 1.2.1 | Exibição de códigos de seis dígitos pontuados (`XX.XXX.X`), busca com/sem pontuação e PDF com código formatado | Preservar a chave original sem pontuação; avaliar manter apresentação formatada e busca tolerante |
| 1.3.0 | Identificadores A4; contas; permissões granulares; auditoria de login, consulta, impressão, edição e importação; ajustes locais na base | Preservar auditoria, contas individuais e impressão se ainda utilizada; tirar edição de ficha/item do fluxo do produto |
| 1.4.0 | Grupos físicos com vários códigos; pareamento normal+A; regra KromiaLabel/Ethos; busca reversa por placa P. | Preservar grupo e pesquisa reversa; ampliar regra externa para Ethos e KromiaLabel conforme confirmação atual |
| 1.5.0 | Eventos de recebimento, armazenamento, retirada, colagem, descolagem, devolução, gravação, conferência, ocorrência e correção; snapshots de evento | Preservar trilha de auditoria e histórico; reduzir os estados obrigatórios do fluxo diário conforme regra atual |
| 1.6.0 | Navegação modular, identidade visual, tema claro/escuro e responsividade | Reaproveitar apenas princípios de UX; fazer redesenho consistente e funcional |
| 1.7.0 | Movimentação por grupo/item/placa, endereços múltiplos, retorno parcial de gravação, rascunhos e permissões de ocorrência | Preservar granularidade e tratamento de conflitos; rascunhos só se necessários e sem alterar custódia antes da confirmação |
| 2.0.0 | Custódia individual por placa, histórico append-only, movimentos parciais, defeitos, regravação e versionamento | Preservar núcleo técnico de custódia, histórico, defeitos e versões, mas simplificar fluxo operacional |
| 2.2.0 / 2.2.1 | Máquina de estados Recebido → Guardado → Colado → Em produção → Guardado; OP e máquina; Outros | Regras de transição obrigatória e máquina não são presumidas. A instrução atual restabelece os seis estados como eventos opcionais por item; OP opcional é registrada no evento, sem módulo próprio. Custódia de placas permanece separada. |
| 3.0.0 | UI orientada a tarefas; normal+A; localização externa; busca separada por item e placa | Preservar busca e clareza do par; refazer experiência para dois ambientes |
| 3.1.0 | Command Desk; painel operacional; monitoramento DBFTP somente leitura, checagem periódica | Preservar observabilidade e prévia de sincronização; mudar para escrita controlada aprovada |
| 3.2.0 | Edição híbrida consolidando consulta, grupos, placas, impressão, auditoria, Artes/Qualidade, administração e DBFTP | Usar como referência de recursos históricos, não como especificação atual sem filtro |

### Recursos históricos que merecem avaliação explícita

- Busca universal por código, Código de Corte/COBOL, GAR, descrição, endereço e número de placa;
- Pesquisa reversa: a partir de uma placa, localizar todos os itens/códigos que a utilizam;
- PDF/etiquetas A4 e histórico de impressões;
- Dashboard de estoque e pendências;
- Lista de grupos/pastas e detalhes de composição;
- Lista de defeitos, histórico e resolução documentada;
- Gestão de usuários, permissões e auditoria;
- Exportação de relatórios;
- Ajustes locais de descrição/campos auxiliares — somente se forem necessários e sem sobrescrever dados técnicos do DBFTP;
- Tema claro/escuro e responsividade.

A impressão de identificadores e o formato pontuado de códigos são funcionalidades históricas, ainda não reconfirmadas pelo usuário no escopo atual. Mantê-las em análise, não assumir obrigatoriedade.

---

## 5. Regras antigas que foram superadas e não devem voltar por acidente

As versões 2.2.1/3.2.0 documentavam etapas Colado, Em produção, OP, máquina, Outros e, em algumas rotinas, envio/recebimento de regravação. O usuário confirmou agora uma operação mais simples.

| Regra histórica | Situação no Next |
|---|---|
| Exigir OP ao colar | Não usar no fluxo diário |
| Exigir máquina para Em produção | Não usar no fluxo diário |
| Registrar em qual PC/PCS a placa foi colada | Não usar |
| Fazer sequência obrigatória Recebido/Guardado/Colado/Em produção | Simplificar para retirada da pasta e retorno à pasta |
| Tornar placa indisponível por estar fora da pasta/em produção | Não; somente dano torna indisponível |
| Gerenciar envio/retorno da gravadora | Fora do escopo; registrar condição e substituição conforme necessário |
| Perfil separado Artes | Consolidar em ADM na primeira arquitetura de dois perfis |
| DBFTP somente leitura | Regra histórica; usuário agora deseja atualizar endereços, com controles de segurança |
| KromiaLabel como única exceção externa | Ampliar para Ethos e KromiaLabel, segundo confirmação atual |

**Histórico não deve ser apagado:** eventos antigos com OP, máquina, estados de colagem/produção e demais campos continuam consultáveis. A simplificação afeta apenas os novos fluxos e a interface operacional.

---

## 6. Fontes atuais e estrutura de dados observada

### 6.0 Banco incluído no pacote 2.3.2

A auditoria do SQLite que veio dentro do ZIP 2.3.2 encontrou: 13.538 itens, 24.804 identificadores de placas, 45.041 referências item–placa e 12.491 placas associadas a mais de um código/item. Foram identificados 2.401 pares normal/A no catálogo. Esses números demonstram que o banco já contém uma base técnica e relacionamentos que devem ser aproveitados.

As tabelas de grupos/pastas, custódias físicas e movimentações estavam sem registros no banco enviado. Isso significa que o arquivo contém catálogo e referências, mas não prova que o estoque físico já foi conferido. **Não significa que seja necessário recadastrar os itens.**

O pacote atual 2.3.2 deve ser tratado como baseline de funções e dados a preservar, não como fonte isolada de verdade quando houver divergência com o DBFTP mais novo. A reconciliação deve comparar os dois e manter snapshots dos valores de cada origem.

A primeira versão Next 3.0.0 gerada antes desta consolidação é um protótipo técnico inicial. Seu importador ainda não preserva integralmente todas as linhas/abas do DBFTP, não reconcilia de forma segura duplicidades conflitantes e não implementa o contrato completo de Cliches.xlsx. **Não usar como versão homologada nem como importador oficial.** A regra consolidada neste documento deve orientar a correção antes da implantação.

### 6.1 DBFTP(2).xlsx

Abas encontradas:

- `DBFTP`
- `ENDEREÇO`
- `IDENTIFICADOR`
- `ETIQUETA CARTELA`

Aba `DBFTP`: 13.567 linhas de dados observadas, com 13.566 códigos únicos após considerar uma duplicidade conflitante. Campos técnicos incluem código, descrição, cliente, fornecedor, cores, pantones, números de clichê, campo `INVENTÁRIO CLICHÊ` e `Antiga localização`.

Aba `ENDEREÇO`: 1.689 linhas preenchidas na amostra analisada, com campos `CÓDIGO`, `ITEM`, `SEQ.`, `ARMÁRIO`, `GAVETA`, `MÁQUINA`. A coluna `SEQ.` pode conter texto especial (ex.: parceiros externos) e não deve ser forçada sempre a inteiro.

Aba `IDENTIFICADOR`: referência existente para identificação/etiqueta; avaliar preservação do layout histórico.

Aba `ETIQUETA CARTELA`: template existente que não deve ser perdido.

### 6.2 Alertas de qualidade encontrados no DBFTP

Estes números são resultados de triagem da planilha enviada, não correções aprovadas:

- Código `284459` aparece em duas linhas com dados técnicos divergentes; manter as duas candidatas e abrir conflito.
- Foram identificados 2.668 pares potenciais de código numérico de seis dígitos e código correspondente com A.
- Em 334 pares, o conteúdo de inventário difere ou falta em um dos lados; isso reforça que localização por código precisa ser independente.
- Há sequências de pasta associadas a mais de uma combinação de armário/gaveta (78 números/172 linhas na análise anterior); não escolher endereço automaticamente.
- Há códigos com múltiplos endereços, incluindo casos com endereço interno e valor especial.
- Foram identificadas referências de placa associadas a rótulos de cor divergentes; devem virar conflito de integridade.
- Seis códigos com padrão `/A` não devem ser pareados automaticamente com o código sem barra.
- `INVENTÁRIO CLICHÊ` e a aba `ENDEREÇO` nem sempre concordam. Preservar ambos como fontes e exigir revisão quando divergirem.

A importação não deve:

1. Eliminar duplicatas antes de guardar as linhas originais;
2. Deduplicar item apenas por GAR;
3. Tratar `STATUS` ou `SITUAÇÃO` isoladamente como verdade operacional;
4. Converter toda string não vazia da coluna de clichê em placa física;
5. Descartar referência sem cor ou número;
6. Sobrescrever `Antiga localização`;
7. Escolher automaticamente um endereço quando existem múltiplos conflitos.

### 6.3 Cliches.xlsx

Abas encontradas: `Gráfico1` (gráfico) e `Controle Clichês`.

Cabeçalhos da aba `Controle Clichês`:

`NÚMERO | ITEM | SEQUÊNCIA | MÁQUINA | PERÍMETRO | ESPESSURA | PASTA`

Indicadores analisados:

- 30.569 linhas com `NÚMERO` preenchido;
- 30.564 valores distintos em `NÚMERO`;
- dentro da parte estritamente numérica, foram lidos 28.680 registros, 28.677 números distintos, mínimo 1 e máximo 30.717; existem 2.040 lacunas em relação à faixa 1–30.717. `30.718` é apenas o próximo candidato por regra max+1, não uma autorização automática para reservar sem validar a política de lacunas;
- três identificadores aparecem repetidos em mais de uma linha: `P.01031`, `P.01032` e `1210`;
- 28.652 linhas com `SEQUÊNCIA` preenchida, com valores observados de 1 a 10 (e alguns valores excepcionais);
- 28.582 linhas com `MÁQUINA` preenchida;
- 25.051 com `PERÍMETRO`;
- 23.691 com `ESPESSURA`;
- a coluna `PASTA` tem pouquíssimos registros úteis na planilha enviada (26 valores, todos `-`).

**Interpretação a validar:** `NÚMERO` parece ser o identificador/controle numérico histórico da placa; `SEQUÊNCIA` parece indicar a posição da placa dentro do conjunto/item. Não confundir com `ENDEREÇO.SEQ.` (sequencial da pasta). `MÁQUINA`, `PERÍMETRO` e `ESPESSURA` devem ser preservados como dados históricos de referência, mas não são obrigatórios na movimentação da Clicheria.

Os números repetidos nessa planilha não devem ser removidos automaticamente: uma linha pode ser uma referência de uso da mesma placa em mais de um item/posição. A chave física precisa ser reconciliada com a cor e as referências do DBFTP. Onde houver conflito, abrir revisão.

A planilha deve ser importada de forma integral, guardando linha original, número da linha, valores brutos e identificador do lote de importação. Depois da homologação, sua função de sequência/controle poderá ser absorvida e ela poderá ser aposentada.

---

## 7. Arquitetura de dados recomendada

A nova arquitetura deve separar origem, catálogo técnico e estoque físico.

### Camada de origem / importações

- `ImportBatch`: arquivo, hash, data, usuário, origem e contagens;
- `SourceItemRow`: linha bruta integral da aba DBFTP, incluindo número da linha e payload completo;
- `SourceAddressRow`: linha bruta integral da aba ENDEREÇO, incluindo duplicatas e valores textuais;
- `SourcePlateRegistryRow`: linha integral de Cliches.xlsx;
- `ImportConflict`: conflito tipado, origem, linhas relacionadas, gravidade e status de resolução.

A carga precisa ser idempotente e conservar todas as linhas de origem. A reimportação não pode apagar correções locais nem substituir endereço físico confirmado sem uma revisão de diferenças.

### Catálogo técnico normalizado

- `ItemCode`: código DBFTP exato, preservado como texto;
- `ItemSourceSnapshot`: campos técnicos completos importados, sem fundir CÓDIGO (produto, normalmente 37), CÓDIGO CORTE (corte/COBOL, normalmente 47), CÓDIGO IMPRESSÃO, CÓD. ANTERIOR ou GAR; a fonte não possui coluna COBOL separada;
- `TechnicalReference`: posição, sequência, cor, Pantone e identificador bruto; cada referência classificada sem perda do texto original;
- `CodePair`: associação normal/A quando comprovada, sem fundir códigos;
- `PlateCodeLink`: relação muitos-para-muitos entre placa física e código/posição.

### Estoque físico

- `PhysicalPlate`: identidade estável da placa, número, cor validada, versão vigente, condição e status de estoque;
- `PlateVersion`: anterior → nova, motivo, data, confirmação e vínculo substituído;
- `Game`: agrupamento lógico de códigos e composição física;
- `Folder`: sequencial de pasta, armário e gaveta, com restrição de exclusividade de um jogo;
- `FolderPlate`: placas atualmente atribuídas à pasta;
- `PlateCustody`: localização/custódia atual individual por placa;
- `PlateMovement`: evento imutável de retirada/retorno/movimentação;
- `PlateIssue`: dano, descrição, situação e resolução pelo ADM;
- `ExternalLocation`: Ethos, KromiaLabel e outras empresas autorizadas pelo ADM.

### Regras de integridade

- Uma placa física pode estar ligada a diversos códigos, mas só existe uma vez no estoque.
- Um jogo pode ter vários códigos; uma pasta só pode conter um jogo.
- Uma placa retirada mantém sua associação de origem para rastrear retorno.
- A custódia atual é individual por placa; não presumir que todas as placas da pasta estão no mesmo estado após exceções.
- Eventos confirmados são imutáveis; correções criam novo evento.
- Ações em lote validam a seleção inteira antes de gravar (transação atômica).
- A mesma placa não pode ter duas custódias atuais simultâneas.
- Placa danificada fica indisponível; placa substituída fica descartada/histórica.

---

## 8. Perfis e telas

### ADM

- Painel geral do acervo: total de placas ativas, disponíveis, danificadas, externas, fora da pasta e pendências de dados;
- pesquisa universal por código, número da placa, pasta, cor, descrição e campos legados úteis;
- detalhes do item/código com referências técnicas, códigos relacionados, processo frente/verso e placas compartilhadas;
- gestão de jogos, pastas, armário e gaveta;
- revisão de endereço e conflitos de importação;
- controle de localização externa por código/processo;
- registro de dano, troca de versão e descarte histórico;
- sincronização DBFTP com prévia, diff e aprovação;
- usuários e permissões;
- auditoria e relatórios.

### Produção / Clicheria

- tela operacional enxuta, adequada a computador e tela menor;
- pesquisa por código, placa ou pasta;
- visualizar endereço, placas da pasta e disponibilidade;
- ação padrão de retirar todas as placas guardadas na pasta;
- ação padrão de devolver todas as placas fora da pasta que retornaram;
- exceção para selecionar uma ou algumas placas;
- confirmação única para o lote;
- registro automático de usuário, data/hora, lista e origem/destino;
- consulta de histórico sem permissão de alterar cadastro técnico/integração.

Não pedir PC, OP ou máquina na movimentação.

---

## 9. Fluxos de aceitação

### 9.1 Importação inicial

1. Abrir arquivo DBFTP e Cliches.xlsx como fontes, sem alterar os originais.
2. Gerar prévia com contagem de linhas/códigos/referências/endereços.
3. Preservar todas as linhas brutas e duplicatas.
4. Normalizar códigos para pesquisa sem alterar os valores originais.
5. Classificar referências confiáveis de placa; manter incertas como referências pendentes.
6. Reconciliar relações compartilhadas usando número, cor e posição técnica.
7. Gerar conflitos para duplicidades, cor divergente, endereços múltiplos e formatos desconhecidos.
8. Exigir aprovação do ADM antes de efetivar a importação.
9. Reimportar o mesmo arquivo não pode duplicar registros.

### 9.2 Criar/atribuir pasta

1. ADM pesquisa um código.
2. O sistema mostra códigos vinculados e placas do jogo.
3. O ADM define uma pasta sequencial, armário e gaveta.
4. O sistema impede misturar outro jogo na pasta.
5. Os códigos vinculados ficam associados à pasta, mas a localização exibida pode variar por processo.
6. Um código normal e seu A aparecem como identificadores do mesmo jogo quando o par é válido.

### 9.3 Compartilhamento parcial

1. Código A e B contêm algumas placas em comum e outras exclusivas.
2. O sistema vincula a mesma placa física às duas relações compartilhadas.
3. As placas exclusivas mantêm registros separados.
4. Consulta por qualquer código lista a composição completa do código e sinaliza as placas compartilhadas.
5. O estoque total conta cada placa uma única vez.

### 9.4 Ethos/KromiaLabel

1. ADM identifica qual parceiro externo recebe a frente.
2. Código sem A mostra `Ethos` ou `KromiaLabel` como localização externa.
3. Código com A mostra o endereço interno da pasta.
4. Ambos os códigos continuam visíveis na pasta/jogo.
5. Não assumir que todo código sem A é externo.

### 9.5 Retirada e retorno

- Padrão em lote por pasta;
- opção de exceção para placa(s) específica(s);
- validar elegibilidade e custódia de todas as placas antes de confirmar;
- registrar um evento de lote e os eventos/itens por placa para rastreabilidade;
- retirada não bloqueia disponibilidade;
- retorno restaura custódia na pasta de origem, salvo endereço alterado explicitamente.

### 9.6 Dano e substituição

1. Registrar dano na placa específica e torná-la indisponível.
2. A atualização da ficha técnica ocorre fora do Clichê Control.
3. Importar/confirmar a nova referência `.02` após a revisão da ficha.
4. Registrar a substituição da versão anterior `.01` pela nova `.02`.
5. Transferir todos os vínculos de códigos/posições para a nova placa.
6. Nova placa assume a posição física anterior após conferência.
7. Placa `.01` permanece apenas no histórico como descartada, sem contar no estoque ativo.

### 9.7 Sincronização DBFTP

1. Gerar prévia de alterações por código.
2. Atualizar `DBFTP.INVENTÁRIO CLICHÊ` e a aba `ENDEREÇO` de forma coerente.
3. Atualizar todos os códigos que usam a mesma placa/jogo.
4. Preservar regra de localização diferenciada frente externa/verso interno.
5. Preservar `Antiga localização`, campos que não são endereço, fórmulas, estilos e abas auxiliares.
6. Gerar cópia de saída e log de antes/depois; nunca sobrescrever original sem backup e confirmação explícita.

---

## 10. Conflitos e dados pendentes de revisão

A aplicação deve possuir uma fila administrativa de pendências. Exemplos já identificados:

- duplicidade de código `284459` com dados de origem divergentes;
- sequenciais de pasta com mais de um armário/gaveta;
- diferenças entre `INVENTÁRIO CLICHÊ` e `ENDEREÇO`;
- códigos com vários endereços;
- pares normal/A com localização incompleta ou divergente;
- formas `/A` sem regra de pareamento automática;
- identificadores de placa repetidos com cor/posição divergente;
- `Rolo Aplicador`, reservas, textos, valores compostos ou referências sem número/cor;
- duplicatas/repetições em Cliches.xlsx que podem representar reutilização legítima ou conflito;
- registros sem item, sem sequência ou sem máquina;
- endereço externo textual que não pode ser tratado como número de pasta.

Cada conflito deve guardar fonte, aba, linha original, campo, valores conflitantes, regra aplicada e decisão do ADM. Nenhuma decisão deve apagar a informação bruta.

---

## 11. Requisitos não funcionais para empresa média/grande

- PostgreSQL em produção; SQLite apenas para desenvolvimento/testes locais;
- suporte a múltiplos usuários simultâneos e transações atômicas;
- autenticação individual, senhas com hash forte e sessões seguras;
- autorização validada no backend, não apenas ocultando botões na interface;
- HTTPS, configuração de segredo por ambiente e controle de acesso por rede/infraestrutura;
- trilha de auditoria imutável para ações de estoque e sincronização;
- backup automático, teste periódico de restauração e retenção definida pelo TI;
- migrações de banco versionadas e reversíveis quando tecnicamente possível;
- importação idempotente, snapshots de origem e relatório de diferenças;
- logs estruturados, saúde do serviço e monitoramento;
- paginação e filtros para dezenas de milhares de códigos/referências;
- UX rápida, responsiva e com acessibilidade operacional;
- empacotamento sem credenciais, `.env`, banco real ou ambiente virtual;
- implantação documentada em servidor interno, com atualização e rollback.

---

## 12. Critérios mínimos para considerar o produto pronto para piloto

1. Importação de DBFTP preserva 100% das linhas de origem, incluindo duplicatas e colunas não mapeadas.
2. Importação de ENDEREÇO preserva múltiplos locais, sequências textuais e conflitos.
3. Importação de Cliches.xlsx preserva todas as linhas e não confunde número de placa, sequência do item e sequência da pasta.
4. Pesquisa normaliza acentos/pontuação/formatos sem alterar a chave de origem.
5. Placa compartilhada entre códigos aparece uma única vez no estoque.
6. Compartilhamento parcial mantém as placas exclusivas e compartilhadas corretamente.
7. Uma pasta não aceita jogos diferentes.
8. Normal/A mantém códigos distintos e localizações separadas nos cenários externos.
9. Retirada/retorno em lote e parcial funcionam, com auditoria por placa.
10. Retirada não muda disponibilidade; dano muda para indisponível.
11. Substituição de versão atualiza todos os vínculos e mantém placa antiga no histórico.
12. DBFTP exporta cópia com diff verificável sem alterar o original.
13. Perfis ADM/Produção têm permissões distintas aplicadas no servidor.
14. Backup e restauração foram testados.
15. Homologação com uma amostra física da Clicheria foi aprovada antes da expansão.

---

## 13. Questões ainda abertas — não bloquear o desenho, mas exigir validação antes de produção

1. **Semântica completa de `Cliches.xlsx`:** confirmar com a equipe se `NÚMERO` é a identidade física definitiva para todos os formatos e se `SEQUÊNCIA` é sempre posição da placa no item. O arquivo contém campos adicionais e repetições que precisam ser preservados.
2. **Política da coluna `MÁQUINA` em ENDEREÇO:** manter como dado histórico importado; não editar no fluxo de movimentos. Confirmar se a exportação futura deve preservá-la integralmente ou atualizar em algum caso excepcional.
3. **Conflitos de localização:** resolver os 78 números de pasta conflitantes, e os casos múltiplos, mediante fonte confiável/checagem física.
4. **Localização externa:** determinar como o ADM seleciona Ethos versus KromiaLabel por código, e se existem outros parceiros.
5. **Disponibilidade após dano:** confirmar quem tem permissão para marcar/retirar o estado danificado e qual perfil pode desfazer uma marcação incorreta.
6. **Etiqueta/identificador:** confirmar se a impressão A4 antiga continua sendo usada e se `ETIQUETA CARTELA` deve ser mantida no Next.
7. **Outras planilhas:** confirmar se cálculos de Distorção e Passo Compensado ficam fora do Clichê Control ou serão incorporados em fase posterior.
8. **Retirada parcial:** quando só algumas placas retornam, a tela precisa mostrar exatamente quais ainda estão fora da pasta; a regra para retorno de subconjunto segue a mesma ação parcial já confirmada.
9. **Correções físicas:** definir o fluxo de correção quando o operador registra retirada/retorno incorretamente; histórico não deve ser apagado.
10. **Migração da versão 2.3.2:** estabelecer precedência de dados entre DBFTP atual, registros locais e os históricos de versões anteriores, sem permitir que snapshot antigo sobrescreva fonte atual.

---

## 14. Diretriz de implementação

Ordem obrigatória de desenvolvimento:

1. **Importação e preservação:** snapshots integrais de DBFTP, ENDEREÇO e Cliches.xlsx; contagens e idempotência.
2. **Reconciliação:** código duplicado, referências técnicas, cores, normal/A, endereços múltiplos e conflitos.
3. **Modelo físico:** placa, vínculo, jogo, pasta, localização externa e custódia individual.
4. **Telas ADM e Produção:** fluxos separados, lote como padrão e exceções individuais.
5. **Danos e versões:** substituição de placa e propagação de vínculos.
6. **Sincronização DBFTP:** prévia, cópia, log, aprovação e restauração.
7. **Homologação:** primeiro piloto pequeno, inventário físico conferido, depois expansão.
8. **Aposentadoria de planilhas:** somente depois da validação formal das funções absorvidas.

### Regra de qualidade do projeto

Uma funcionalidade só está concluída quando existe diferença observável no produto, regra de negócio documentada, teste automatizado e critério de aceitação aprovado. Alteração cosmética ou aumento de versão sem ganho funcional não conta como entrega.

---

## 15. Fontes consultadas nesta consolidação

- `ClicheControl-2.3.2.zip` — pacote enviado pelo usuário em 04/12/2026; auditoria técnica em cópia.
- `DBFTP(2).xlsx` — arquivo enviado pelo usuário em 04/12/2026.
- `Cliches.xlsx` — arquivo disponível na Biblioteca e analisado em 04/12/2026.
- `Cliche_Control_PP_Print_2_1_0.zip` — pacote histórico disponível na Biblioteca.
- `Cliche_Control_PP_Print_3_2_0.zip` — pacote histórico disponível na Biblioteca; documentação de versões 1.2.1 a 3.2.0.
- `DECISOES_MVP.md`, `REGRAS_OPERACIONAIS.md`, `ESPECIFICACAO_OPERACIONAL_1_1.md`, `ESPECIFICACAO_OPERACIONAL_2_0.md`, `MATRIZ_FUNCIONAL_3_2_0.md`, `GUIA_RAPIDO_3_2.md` e changelogs históricos.
- `CONTEXTO_HISTORICO_ARTES.md` — contexto de DBFTP e fichas técnicas salvo anteriormente; usado para separar campos e evitar misturar cadastro de fichas com estoque.
- `Cliche_Control_Next_Especificacao_Funcional_v0.1.docx` e `Analise_DBFTP_ClicheControl_2.3.2_Plano_Next.md` — artefatos produzidos durante este projeto.

