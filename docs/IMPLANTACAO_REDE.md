# Implantação web na rede interna — PostgreSQL

Esta instalação é para a TI. O banco SQLite incluído no ZIP é a instalação local já carregada; o servidor PostgreSQL é uma base separada e precisa receber os arquivos originais por importação.

## 1. Preparar o servidor

Requisitos: Windows Server ou Linux administrado pela TI, Docker Engine e Docker Compose v2, DNS interno, proxy reverso HTTPS e armazenamento com backup.

1. Extraia o pacote numa pasta controlada, por exemplo `C:\Sistemas\ClicheControl-4.0` ou `/opt/cliche-control`.
2. Copie `.env.production.example` para `.env`.
3. Gere segredos próprios para `POSTGRES_PASSWORD` e `SESSION_SECRET`; use uma senha PostgreSQL hexadecimal para evitar caracteres especiais na URL e `SESSION_SECRET` com pelo menos 40 caracteres aleatórios. Não use as credenciais de exemplo.
4. Defina `APP_DOMAIN` com o DNS interno que o proxy HTTPS irá publicar.
5. Suba os serviços:

```powershell
docker compose up -d --build
```

6. Crie a primeira conta ADM:

```powershell
docker compose exec app python -m app.cli create-admin
```

7. Configure o proxy reverso para encaminhar o domínio HTTPS para `http://127.0.0.1:8000` no próprio servidor. A porta 8000 não deve ser publicada diretamente para a rede ou internet.

## 2. Importar os arquivos reais no PostgreSQL

Os arquivos originais já acompanham o pacote em:

- `private/uploads/source-snapshots/dbftp/ed65667df373f7097efafefd1570ba5d39c3076316315b54b38e70f066a2ecff.xlsx`
- `private/uploads/source-snapshots/cliches/145d06b96c7c9a05182d892ff197df8798cdf4a3a77bb3b3ad62648a00fa6b41.xlsx`

No Windows, execute o script fornecido com o nome do ADM recém-criado:

```powershell
.\ops\importar-fontes-postgres.ps1 -AdminUsername "usuario.adm"
```

O script copia os dois arquivos para o container e chama o importador oficial. Também é possível executar manualmente:

```powershell
docker compose cp .\private\uploads\source-snapshots\dbftp\ed65667df373f7097efafefd1570ba5d39c3076316315b54b38e70f066a2ecff.xlsx app:/tmp/DBFTP.xlsx
docker compose cp .\private\uploads\source-snapshots\cliches\145d06b96c7c9a05182d892ff197df8798cdf4a3a77bb3b3ad62648a00fa6b41.xlsx app:/tmp/Cliches.xlsx
docker compose exec app python -m app.cli import-source-snapshots --dbftp /tmp/DBFTP.xlsx --cliches /tmp/Cliches.xlsx --username "usuario.adm"
```

A importação é idempotente por SHA-256. Repetir com os mesmos arquivos não cria lotes duplicados. A importação preserva as linhas originais, cria os conflitos e mantém placas sem conferência física.

## 3. Homologar antes de liberar

1. Abra o endereço HTTPS interno e valide login ADM/Operador.
2. Confirme que o histórico de importações mostra DBFTP e Cliches.xlsx.
3. Revise a fila de pendências, começando por conflitos de código, cor e endereço.
4. Faça uma conferência física controlada de poucas pastas/placas.
5. Teste retirada/retorno em lote e individual.
6. Gere uma cópia do DBFTP, confira o comparativo e obtenha aprovação antes de enviar qualquer cópia para substituir a fonte oficial.
7. Configure backup, restauração testada, monitoramento e responsáveis por atualização.

## 4. Observações de infraestrutura

- O Compose usa PostgreSQL 16 e executa `alembic upgrade head` antes de iniciar a aplicação.
- A porta do serviço web fica em `127.0.0.1:8000` no host; o acesso da rede ocorre pelo proxy HTTPS.
- Não use a base SQLite do pacote como banco compartilhado por várias estações.
- `private/uploads` guarda snapshots e uploads feitos pela aplicação; restrinja permissões e inclua essa pasta na política de backup quando relevante.
- O pacote não contém senha ADM padrão. Cada instalação cria sua própria conta inicial.
