# Arquitetura

## Princípio

A placa física é a unidade de estoque. O código técnico identifica uma configuração do item; a pasta identifica o jogo físico e agrupa códigos relacionados. O vínculo placa↔código é muitos-para-muitos para permitir compartilhamento parcial e total.

## Camadas

- **Interface:** HTML sem framework pesado, CSS responsivo e ES modules servidos pela própria aplicação. Não depende de CDN, Google Fonts, telemetria ou serviços externos.
- **API:** FastAPI, endpoints REST, validação Pydantic, autorização por dependências. Preferências visuais do próprio usuário em `/api/me/preferences`, com validação enumerada e hexadecimal e sem aceitação de CSS arbitrário.
- **Domínio:** serviços de estoque, versionamento, integração DBFTP e importação de catálogo legado.
- **Persistência:** SQLAlchemy 2 com PostgreSQL em produção e SQLite para uso local/testes.
- **Evolução de esquema:** Alembic; produção não utiliza `create_all` automático.

## Entidades centrais

| Entidade | Finalidade |
|---|---|
| Item | Código do DBFTP, com lado calculado pelo sufixo A e localização externa opcional. |
| Folder | Pasta/jogo físico: sequência, armário e gaveta. |
| FolderItem | Códigos que identificam o jogo armazenado naquela pasta. |
| Plate | Placa física única por identificação, com cor, versão, disponibilidade e custódia. |
| PlateItemLink | Relação de uso entre placa e código, com posição, lado, cor/Pantone de referência. |
| MovementBatch / Movement | Operação em lote e eventos individuais por placa. |
| Defect | Ocorrência de dano e sua resolução. |
| PlateVersion | Relação entre placa descartada e placa nova após regravação. |
| User / AuditLog | Acesso individual, perfil e trilha administrativa. |
| UserPreference | Personalização visual individual por usuário (tema, cor primária e de destaque, intensidade visual, densidade, animações, vidro, gradientes e fundo); uma linha por conta, servida por `GET/PUT /api/me/preferences` e devolvida por login/me, com temas legados remapeados para as seis identidades vigentes. |
| SequenceCounter | Sequências numéricas incorporadas das planilhas de controle. |

## Regras de domínio

- `plate_code` é único. Repetição da identificação física reaproveita o mesmo registro de placa; não cria estoque duplicado.
- Uma placa pode ter diversos vínculos de código. A associação deve ser feita apenas com os códigos que usam aquela placa específica.
- Cada placa pertence a uma pasta lógica/jogo. A pasta pode agrupar códigos com/sem A.
- Código sem A = frente; código terminado em A = verso. A localização externa aplica-se ao código de frente e não altera o endereço do verso.
- Custódia e disponibilidade são campos separados. Movimentação não torna a placa indisponível. Dano altera disponibilidade para `damaged`.
- A substituição cria uma nova identificação versionada, transfere os vínculos para a nova placa e preserva a placa anterior como descartada/inativa.
- Operações de lote bloqueiam as placas selecionadas durante a transação (`SELECT FOR UPDATE`). Chave de idempotência evita duplo envio da mesma movimentação.
- Auditoria registra usuário, ação, entidade, detalhes e endereço IP quando disponível.

## Escala e implantação

PostgreSQL é o banco previsto para operação multiusuário. Pool de conexões, índices em campos de consulta, paginação, API stateless e múltiplos workers permitem escalar horizontalmente atrás de proxy reverso. A escala real depende de dimensionamento do servidor, rede, política de backup, volume de dados e teste de carga no ambiente da empresa.
