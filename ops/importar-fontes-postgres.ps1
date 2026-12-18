param(
    [Parameter(Mandatory=$true)]
    [ValidateNotNullOrEmpty()]
    [string]$AdminUsername
)
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $ProjectRoot

$dbftp = Join-Path $ProjectRoot "private\uploads\source-snapshots\dbftp\ed65667df373f7097efafefd1570ba5d39c3076316315b54b38e70f066a2ecff.xlsx"
$cliches = Join-Path $ProjectRoot "private\uploads\source-snapshots\cliches\145d06b96c7c9a05182d892ff197df8798cdf4a3a77bb3b3ad62648a00fa6b41.xlsx"
foreach ($file in @($dbftp, $cliches)) {
    if (-not (Test-Path -LiteralPath $file)) { throw "Arquivo de origem não encontrado: $file" }
}

Write-Host "Copiando DBFTP para o container..." -ForegroundColor Cyan
docker compose cp $dbftp app:/tmp/DBFTP.xlsx
if ($LASTEXITCODE -ne 0) { throw "Falha ao copiar DBFTP." }
Write-Host "Copiando Cliches.xlsx para o container..." -ForegroundColor Cyan
docker compose cp $cliches app:/tmp/Cliches.xlsx
if ($LASTEXITCODE -ne 0) { throw "Falha ao copiar Cliches.xlsx." }
Write-Host "Importando os dois arquivos no PostgreSQL..." -ForegroundColor Cyan
docker compose exec app python -m app.cli import-source-snapshots --dbftp /tmp/DBFTP.xlsx --cliches /tmp/Cliches.xlsx --username $AdminUsername
if ($LASTEXITCODE -ne 0) { throw "A importação falhou. Consulte a mensagem do container." }
Write-Host "Importação concluída. Entre em Administração > Integrações e confira o histórico." -ForegroundColor Green
