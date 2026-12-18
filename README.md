# Clichê Control 4.8.2

Sistema web para controle do **estoque físico de clichês da PP Print**, com instalação local em Windows e implantação web na rede interna usando PostgreSQL.

<details>
<summary>Fotografia da importação inicial (04/12/2026)</summary>

Esta é uma fotografia histórica da base local. O pacote de atualização 4.8.2 não inclui o banco operacional nem os snapshots das planilhas.

Esta versão já abre com uma base real importada, não com um cadastro vazio:

- **13.568** códigos normalizados (13.566 códigos únicos na aba principal, mais 2 códigos preservados por aparecerem somente na aba ENDEREÇO);
- **132.636** referências técnicas;
- **1.294** pastas/endereço de origem e **1.889** vínculos código↔pasta;
- **30.581** candidatos a placa e **65.744** vínculos candidato↔código;
- **30.569** linhas de `Cliches.xlsx` preservadas;
- **3.537** pendências de revisão registradas.

As cópias originais de `DBFTP(2).xlsx` e `Cliches.xlsx` também estão guardadas em `private/uploads/source-snapshots/`, com SHA-256 registrado no banco.

**Importante:** os candidatos a placa permanecem sem conferência física e indisponíveis. Os endereços importados são referências de origem, não confirmação de que a placa está fisicamente naquela pasta.
</details>

A auditoria do banco local em 11/12/2026 encontrou 13.600 itens, 1.299 pastas e 30.654 placas físicas. Consulte `docs/BASE_REAL_IMPORTADA.md` para as contagens atuais, verificação de integridade e limites comprovados dos identificadores.

## React Experience 3.2.0 — Blueprint operacional

A interface React funcional permanece organizada por áreas e utiliza as APIs existentes do FastAPI. Nesta revisão, a referência Blueprint foi incorporada ao dashboard como um mapa do controle físico alimentado pelos totais reais de `GET /api/dashboard`. Ela não simula prensas, máquinas, variações diárias ou movimentações. Busca, catálogo, pastas, placas, movimentações, histórico, localizador, revisões, integrações e administração continuam na aplicação funcional.

O backend/instalação permanece em `4.8.2`. A interface React continua paralela em `/react`; a SPA vanilla em `/` não foi substituída. **Não promova a rota React para a entrada principal antes de homologar os fluxos ADM e Operador.**

Para aplicar a atualização React em instalação 4.8.2, extraia o pacote em uma pasta temporária e execute:

```powershell
.\UPGRADE_REACT_3_2.ps1 -ProjectRoot "D:\SistemasPPP\ClicheControl-4.0.0\ClicheControl-4.0"
```

O atualizador cria snapshot da fonte React e do bundle, executa checagem TypeScript, testes e build e deve restaurar a versão anterior quando alguma validação falhar. Banco, `.env`, FastAPI, SPA vanilla, usuários, snapshots e planilhas oficiais ficam fora do manifesto de atualização.

Validações manuais/automatizadas e limites de liberação estão descritos em `docs/PRODUCTION_READINESS.md`. A decisão visual do mapa está em `docs/BLUEPRINT_OPERATIONAL.md`; a arquitetura da experiência React está em `docs/REACT_EXPERIENCE_2_0.md`.

```powershell
cd frontend-react
npm ci
npm run typecheck
npm test -- --run
npm run build
```

Não confunda build aprovado com liberação de produção: ainda são necessários homologação assistida, validação PostgreSQL multiusuário e restauração real do backup.

## Visual Experience 3.1.1

A versão 3.1 aprofunda o movimento contextual, a seleção animada dos temas, as entradas sequenciadas do dashboard e o recolhimento da sidebar sem `display:none` no desktop. O backend continua em 4.8.2. Consulte `docs/VISUAL_EXPERIENCE_3_1_1.md`.

## Organização do projeto

A estrutura atual, comandos de instalação/desenvolvimento e limites de manutenção estão em [docs/REPOSITORY_STRUCTURE.md](docs/REPOSITORY_STRUCTURE.md). Os critérios de homologação e produção estão em [docs/PRODUCTION_READINESS.md](docs/PRODUCTION_READINESS.md).

## Evolução visual 4.7.0

A versão 4.7.0 introduz uma camada de experiência visual reconstruída sem trocar a arquitetura operacional: nova composição do dashboard, navegação refinada, uso da marca PP Print fornecida no projeto, transições entre telas, estados e componentes com hierarquia mais clara e seis linguagens visuais com materiais e comportamentos distintos. O Liquid Glass passa a usar superfícies translúcidas com reflexos e iluminação que acompanha o ponteiro; os demais temas recebem tratamentos próprios. A interface também deixa de usar o termo “Acervo” na navegação e nos textos operacionais, adotando nomenclatura contextual como Controle físico, Pesquisa geral, Pastas e Placas físicas.



## Motion design 4.8.0

A 4.8.1 aprofunda a linguagem visual sem trocar a arquitetura SPA vanilla. O movimento premium deixa de ser um fade/elevação uniforme e passa a organizar a leitura: hierarquia de título e ações, entrada própria do comando de busca, superfícies com atraso curto e indicador de navegação deslizante. Modais têm ciclo de entrada/saída e gestão de foco acessível; notificações têm saída própria; o realce do ponteiro acompanha apenas superfícies operacionais. A troca de tema usa a View Transitions API nativa como melhoria progressiva. Tudo permanece opt-in, sem dependência externa, respeitando `prefers-reduced-motion` e `animation_intensity=off`. Veja `docs/MOTION_DESIGN_4_8.md`.

## O que existe no sistema

| Área | Funções |
|---|---|
| Início | Lançador de tarefas do fluxo diário: cadastro, consulta, Localizador e movimentações |
| Cadastro | Cadastro de endereço por código; criar pasta, adicionar códigos a uma pasta existente ou editar armário/gaveta do jogo |
| Consulta | Busca prioritária por Código do item e COBOL, além de impressão, GAR, descrição e pasta/endereço |
| Localizador / impressão | Seleção individual ou em lote e geração de PDF A4 paisagem no padrão IDENTIFICADOR do DBFTP |
| Pesquisa geral | Busca por código, código de corte, código anterior, código de impressão, projeto, GAR, descrição, identificação da placa, cor e endereço |
| Pastas e jogos | Cadastro/consulta de pasta, códigos associados e placas do jogo |
| Placas | Identificação física, cor, Pantone, custódia, disponibilidade, vínculo por código e histórico |
| Aproveitamentos | Visualização de placas compartilhadas/exclusivas, itens relacionados e par frente/verso |
| Movimentações | Retirada e retorno em lote por pasta; seleção individual para exceções; OP opcional registrada junto ao movimento |
| Defeitos e regravação | Marcar dano, registrar nova versão, transferir vínculos e manter a antiga descartada no histórico |
| Revisões pendentes | Analisar conflitos de código, cor, compartilhamento, endereços e origem |
| Painel ADM / configurações | Sincronização bidirecional DBFTP, usuários/permissões, revisões, auditoria e sequência de pastas |
| Sincronização DBFTP | Prévia somente leitura + autorização ADM antes da importação ou geração da cópia atualizada |
| Auditoria | Registro de ações administrativas e movimentações |
| Usuários | Perfis ADM e Operador, com contas individuais |

## Regras operacionais já aplicadas

- Uma pasta representa um único jogo. O endereço reúne sequência, armário e gaveta registrados no cadastro.
- Código sem `A` representa frente; código terminado em `A` representa verso. O par não faz as placas serem automaticamente iguais.
- Vínculos placa↔código são individuais: uma placa física pode atender mais de um código, mas o sistema não presume compartilhamento sem vínculo explícito.
- Ethos e KromiaLabel são tratados como custódias externas quando essa informação está identificada; localização e disponibilidade são conceitos separados.
- Retirada e retorno alteram a custódia, não a disponibilidade. Somente dano bloqueia a placa; placa substituída fica descartada.
- A OP é opcional e fica registrada no lote de movimentação e em seus eventos de histórico; não existe módulo independente de OP.
- A situação operacional do item também pode ser registrada como evento independente (`Recebido`, `Guardado`, `Colado`, `Em máquina`, `Descolado` ou `Outro`), com histórico, operador, pasta/localização e OP opcional. Esses eventos não alteram a custódia das placas e não impõem uma sequência de estados.
- Regravação é registrada **depois** de atualizar a ficha e receber/instalar a nova placa. Por padrão, incrementa o último segmento: `30540.01.01` → `30540.01.02`. A nova versão assume os vínculos e a posição da antiga.
- O Código do item e o COBOL são campos separados. No DBFTP, `CÓDIGO CORTE` é a origem do COBOL e não há uma coluna COBOL separada; `CÓDIGO IMPRESSÃO`, GAR, código anterior e projeto também permanecem independentes. Prefixos observados em arquivos históricos não são requisitos nem validações de cadastro.
- Os estados operacionais Recebido, Guardado, Colado, Em máquina, Descolado e Outro podem ser registrados em eventos do item. Eles não alteram a custódia das placas nem impõem uma ordem de transição.

## Perfis

**ADM:** cadastros, pastas, associação e conferência de placas, revisões, integrações, exportação DBFTP, usuários e auditoria. O banco de contas usa os perfis `admin` e `operator`; Artes não é um papel independente e deve receber o perfil administrativo conforme a configuração vigente.

**Operador:** pesquisa operacional, retirada/retorno e consulta de histórico. Não administra cadastros, revisões, integrações nem usuários.

## Sincronização autorizada DBFTP ↔ Clichê Control

A sincronização não roda em segundo plano nem grava silenciosamente em uma pasta de rede. O ADM seleciona a versão do DBFTP, analisa a prévia e autoriza a operação. No sentido **DBFTP → Clichê Control**, os dados técnicos são importados preservando snapshots e conflitos. No sentido **Clichê Control → DBFTP**, o sistema gera uma nova cópia com endereços internos confirmados e vínculos externos reconhecidos; o arquivo oficial permanece intacto até que a cópia seja revisada e substituída conforme o procedimento da empresa.

O backend valida o perfil ADM e o SHA-256 do arquivo que foi analisado. Os Operadores não conseguem executar importações ou exportações. Consulte `docs/SINCRONIZACAO_DBFTP_4_2.md`.

## Uso web na rede interna

A instalação local usa SQLite e é indicada para avaliação ou uso em uma única estação. Para vários operadores simultâneos, use a implantação com **PostgreSQL 16** em um servidor da empresa, por Docker Compose, com HTTPS e proxy reverso gerenciados pela TI.

Roteiro da TI:

1. Extrair o mesmo projeto no servidor gerenciado.
2. Copiar `.env.production.example` para `.env` e definir `POSTGRES_PASSWORD`, `SESSION_SECRET` (40+ caracteres aleatórios) e `APP_DOMAIN` com segredos próprios.
3. Subir com `docker compose up -d --build`.
4. Criar o ADM: `docker compose exec app python -m app.cli create-admin`.
5. Importar a base original para o PostgreSQL conforme `docs/IMPLANTACAO_REDE.md`.
6. Publicar somente por HTTPS interno; a porta 8000 fica vinculada a `127.0.0.1` no servidor para uso pelo proxy.

Na instalação local existente, o SQLite mantém a base usada naquela estação e **não é automaticamente compartilhado com o PostgreSQL**. Os ZIPs de atualização 4.8.2 não distribuem esse banco. A TI precisa executar a importação documentada para a instância central.

## Segurança e preservação dos arquivos oficiais

- `DBFTP(2).xlsx` e `Cliches.xlsx` originais não são alterados pela importação.
- A atualização do DBFTP gera uma **cópia para revisão**; nunca sobrescreve o arquivo oficial.
- A exportação só deve ser aprovada depois de conferir as diferenças e os endereços fisicamente.
- Não compartilhe `.env`, banco SQLite ou snapshots fora do ambiente autorizado da empresa.
- Faça backup pela rotina `ops\backup-local.ps1` antes de atualizações na instalação local (o backup usa a API de cópia consistente do SQLite). Em rede, faça backup e teste de restauração do PostgreSQL.

## Testes e limites da versão 4.8.2

A revisão 4.8.2 foi preparada a partir do código-fonte 4.8.1 em cópia isolada. Nesta auditoria, passaram **169 testes automatizados**: 85 testes de frontend, preferências, segurança, migrações, backups e utilitários; 84 testes operacionais executados em grupos menores devido ao tempo de execução. Também passaram compilação Python, `node --check` do JavaScript e validação da proteção CSS do sidebar. Os testes usam SQLite temporário definido em `tests/conftest.py` e não abrem o banco operacional.

A migração Alembic foi validada em SQLite temporário; nenhum esquema ou dado da instalação PP Print foi alterado pela 4.8.2. Não foi possível homologar o PowerShell no Windows desta estação nem executar teste visual automatizado no navegador por restrição do ambiente de navegador. A atualização deve ser aplicada primeiro com backup validado e conferência manual das telas na estação Windows.

Continuam fora do escopo desta entrega: implantação PostgreSQL/Docker com HTTPS, teste de carga e concorrência real, definição/agendamento do destino de backup externo pela TI, restauração ensaiada e conferência física de pastas/placas. O sistema não deve ser considerado liberado para múltiplas estações com SQLite compartilhado.

Consulte `docs/GUIA_CADASTRO_CONSULTA_LOCALIZADOR.md`, `docs/RELACIONAMENTOS_APROVEITAMENTOS_4_4.md`, `docs/SINCRONIZACAO_DBFTP_4_2.md`, `docs/BASE_REAL_IMPORTADA.md` e `docs/IMPLANTACAO_REDE.md`.


## Histórico da atualização 4.4.0 — interface e relacionamentos

A interface foi reorganizada com busca global, navegação lateral e telas orientadas às tarefas. A área de Aproveitamentos mostra as placas usadas pelo item atual, quais outros itens compartilham cada placa, quais placas são exclusivas e o resumo de frente/verso.

Códigos de item podem ser pesquisados com ou sem a pontuação apresentada pela interface; prefixos observados em fontes históricas não são obrigatórios. Identificadores físicos de placa mantêm seu formato próprio e não recebem a máscara do Código do item. O par normal/A aponta para a mesma pasta na rotina comum; em Ethos/KromiaLabel, a frente é exibida na localização externa e o verso na PP Print.

A atualização 4.4.0 não requeria alteração de esquema e não substituía banco, `.env`, ambiente Python nem contas. Esse procedimento histórico foi substituído pelo atualizador 4.8.2 descrito acima.

## Atualização 4.2.0 — fluxo e sincronização autorizada

A navegação principal foi simplificada para o trabalho diário. A tela Início agora é um lançador de tarefas, enquanto o Painel ADM concentra sincronização DBFTP, contas/permissões, revisões e auditoria.

A sincronização DBFTP funciona nos dois sentidos com prévia e autorização explícita: DBFTP → Clichê Control importa somente após o ADM confirmar o hash do arquivo analisado; Clichê Control → DBFTP gera uma cópia atualizada somente após prévia e autorização. O arquivo oficial não é sobrescrito silenciosamente. Operadores não podem executar ações administrativas; o backend reforça essa permissão.

A sequência de pastas usa o contador persistente como marca d'água. Pastas ativas/inativas, auditoria e snapshots DBFTP reservam números já usados; um número alto isolado não empurra o contador, importações DBFTP não alteram a sequência e o contador não retrocede. Ajustes administrativos exigem justificativa.

Leia `docs/SINCRONIZACAO_DBFTP_4_2.md` antes de executar uma sincronização. A atualização local 4.2.0 substitui apenas arquivos de aplicação e documentação; mantém `.env`, `.venv`, `data/cliche_next.db` e o ADM já criado.


## Histórico da correção de navegação e rolagem 4.8.1

A 4.8.1 introduziu o reset da rolagem ao trocar de seção e manteve a posição em filtros e paginação. A revisão 4.8.2 complementa essa correção ao eliminar a causa do sidebar perder seu posicionamento fixo: a animação da casca da aplicação não aplica mais `transform` ao ancestral da barra lateral. Não há migração nem alteração de dados.
> React Experience 2.1.0 / Visual Experience 3.1.1: consulte `docs/VISUAL_EXPERIENCE_3_1_1.md` para as melhorias recentes de motion e temas. A versão de backend continua registrada em `VERSION.txt`.


## Hotfix 3.1.1
O pacote incremental inclui `frontend-react/src/motion/context.tsx`, omitido por engano na distribuição 3.1. O atualizador valida a presença desse módulo antes de fazer qualquer alteração.

### Liquid Glass 3.3.0

O tema Liquid Glass usa uma camada de refração óptica dedicada na navegação e na barra superior. A implementação cria uma cópia visual não interativa do conteúdo, acompanha a rolagem e aplica refração de borda via SVG `feDisplacementMap`, separação cromática discreta e reflexos especulares. Não altera dados nem endpoints. A aparência é uma aproximação web do material da Apple; não utiliza o compositor nativo do iOS/macOS.
