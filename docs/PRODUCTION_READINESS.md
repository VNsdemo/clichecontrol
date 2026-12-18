# Reta final — critérios de liberação para produção

Este documento separa o que existe no código do que ainda precisa ser comprovado no ambiente PP Print. A compilação ou a suíte automatizada, isoladamente, não constituem homologação de produção.

## 1. Gate automático

Execute em cópia de trabalho, com Node.js 24 e Python 3.12/3.13.

Backend:

```powershell
..venvScriptspython.exe -m pytest -q
..venvScriptspython.exe -m compileall -q app
node --check .appstaticjsapp.js
node --check .appstaticjsapi.js
```

Frontend React:

```powershell
cd frontend-react
npm ci
npm run typecheck
npm test -- --run
npm run build
```

Os testes Python importam `tests/conftest.py`, que força SQLite temporário, `AUTO_CREATE_SCHEMA=false` e diretório temporário de uploads. Confirme que a variável de ambiente não foi sobrescrita antes de executar testes manualmente. Nunca aponte a suíte para `data/cliche_next.db`.

## 2. Gate de homologação assistida

Use uma cópia de homologação com backup validado e dados representativos. Um ADM e um Operador devem executar, acompanhados, pelo menos:

- Login, expiração de sessão, logout, permissões e proteção CSRF.
- Busca pelo Código do item, COBOL, impressão, GAR e descrição; abertura da ficha e histórico.
- Cadastro de pasta, inclusão/remoção de códigos, alteração de endereço e sequência.
- Cadastro de placa, vínculo com item, conferência física, dano, regravação/substituição e consulta de aproveitamentos.
- Retirada e retorno em lote e individual, com OP opcional, repetição de envio e histórico idempotente.
- Revisões, auditoria, usuários e preferências do operador.
- Prévia DBFTP, análise de diferenças, importação autorizada, geração de cópia, conferência de SHA-256 e recusa de arquivo alterado entre prévia e confirmação.
- Localizador, relatórios e impressão em PDF, conferindo papel, orientação, margens e identificadores.

As planilhas oficiais nunca devem ser sobrescritas pelo sistema. A exportação gera uma cópia para revisão; a substituição da fonte é uma decisão externa, aprovada e executada conforme o processo interno.

## 3. Gate de infraestrutura multiusuário

Para vários operadores simultâneos, implantar PostgreSQL 16 por Docker Compose em servidor administrado, com proxy reverso HTTPS. Não usar SQLite compartilhado em pasta de rede.

Antes de abrir o acesso:
- definir segredos exclusivos em `.env`, restringir permissões e manter `AUTO_CREATE_SCHEMA=false`;
- aplicar migrações Alembic no banco PostgreSQL de homologação e validar a importação idempotente dos arquivos-fonte autorizados;
- validar acesso simultâneo, transações, sessão, reinício e indisponibilidade temporária do banco;
- configurar backup do PostgreSQL e dos uploads/snapshots conforme política da empresa;
- realizar restauração real em ambiente separado e conferir integridade, vínculos, anexos e tempo de recuperação;
- verificar TLS, DNS interno, logs, monitoramento, firewall e exposição restrita da porta 8000 ao proxy local.

## 4. Política de dados

- Não substituir nem editar `.env`, banco operacional, snapshots, planilhas oficiais ou uploads de produção durante uma atualização de código.
- Criar e conferir backup antes de atualizar; guardar o snapshot de rollback até a aceitação.
- Nunca considerar endereço importado como prova de conferência física.
- Não liberar movimentações ou disponibilidade com base em valores demonstrativos.
- Preservar histórico e auditoria; correções de dados devem ser explícitas, autorizadas e rastreáveis.

## 5. Critério de conclusão

A entrega pode ser marcada como liberada somente quando os gates automático, de homologação, infraestrutura e restauração estiverem registrados como aprovados pela TI/ADM responsável. Até lá, tratar a versão como candidata à produção e manter a entrada estável em `/`.
