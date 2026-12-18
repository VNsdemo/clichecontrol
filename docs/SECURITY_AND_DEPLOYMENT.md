# Segurança e implantação

## Controles já incluídos

- Senhas armazenadas com Argon2id.
- Sessão assinada em cookie `HttpOnly`, `SameSite=Lax` e duração configurável.
- Cookie `Secure` obrigatório em produção.
- CSRF por token de cookie + header nas operações que alteram dados.
- Perfis `admin` e `operator`, com autorização aplicada na API.
- Incremento de versão de sessão em desativação/alteração de usuário e redefinição de senha.
- Cabeçalhos de segurança e CSP restritiva para recursos locais.
- Auditoria de operações administrativas e movimentos.
- Limite de tamanho em uploads.
- Escrita de DBFTP apenas em cópia exportada.
- Origem SQLite antiga lida em modo somente leitura.

## Requisitos de operação segura

- HTTPS via proxy reverso corporativo.
- `SESSION_SECRET` gerenciado como segredo; nunca versionar `.env`.
- PostgreSQL com senha forte, rede restrita e acesso ao banco limitado ao app e TI.
- Backup diário + retenção + teste de restauração.
- Monitoramento de `/health/live` e `/health/ready`.
- Atualizações primeiro em homologação, backup antes de migração.
- Não publicar `/api/docs` em produção.
- Conceder perfil ADM somente a usuários responsáveis pela gestão.

## Aviso de homologação

A existência destes controles no código não substitui análise de segurança independente, hardening do servidor, política de identidade corporativa, teste de carga, revisão de logs e validação de restauração. A primeira implantação deve ser tratada como piloto controlado.
