$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$sourceRoot = Join-Path $ProjectRoot "update"
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$dbPath = Join-Path $ProjectRoot "data\cliche_next.db"

if (-not (Test-Path $python)) { throw "Ambiente Python não encontrado. Não execute a instalação do zero; confira se está na pasta ClicheControl-4.0 da instalação existente." }
if (-not (Test-Path $dbPath)) { throw "Banco data\cliche_next.db não encontrado. A atualização foi cancelada para proteger os dados." }
if (-not (Test-Path (Join-Path $sourceRoot "app\api\routes.py"))) { throw "Pasta update não encontrada. Extraia o ZIP 4.2.0 na raiz da instalação e tente novamente." }

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) { throw "O Clichê Control ainda parece estar rodando na porta 8000. Volte à janela do servidor, pressione Ctrl+C e execute a atualização novamente." }

$currentVersionFile = Join-Path $ProjectRoot "VERSION.txt"
$currentVersion = if (Test-Path $currentVersionFile) { (Get-Content $currentVersionFile -Raw).Trim() } else { "versão não identificada" }
if ($currentVersion -eq "4.2.0") { throw "Esta instalação já está marcada como 4.2.0. Nenhum arquivo foi alterado." }

$manifest = @(
    "VERSION.txt",
    "README.md",
    "CHANGELOG.md",
    "INICIAR_LOCAL.ps1",
    "app\api\routes.py",
    "app\services\dbftp.py",
    "app\schemas\base.py",
    "app\static\index.html",
    "app\static\js\app.js",
    "app\static\css\app.css",
    "docs\GUIA_CADASTRO_CONSULTA_LOCALIZADOR.md",
    "docs\SINCRONIZACAO_DBFTP_4_2.md",
    "tests\test_workflow.py"
)

foreach ($relative in $manifest) {
    $src = Join-Path $sourceRoot $relative
    if (-not (Test-Path $src -PathType Leaf)) { throw "Arquivo do pacote está faltando: update\$relative. Nada foi alterado." }
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupRoot = Join-Path $ProjectRoot "backups\pre-4.2.0-$stamp"
New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
$existed = @{}

Write-Host "Clichê Control: preparando atualização de $currentVersion para 4.2.0" -ForegroundColor Cyan
Write-Host "Banco e contas serão preservados. Backup do código: $backupRoot" -ForegroundColor Yellow

foreach ($relative in $manifest) {
    $dest = Join-Path $ProjectRoot $relative
    if (Test-Path $dest -PathType Leaf) {
        $existed[$relative] = $true
        $backup = Join-Path $backupRoot $relative
        $backupDir = Split-Path -Parent $backup
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        Copy-Item -LiteralPath $dest -Destination $backup -Force
    } else {
        $existed[$relative] = $false
    }
}

try {
    foreach ($relative in $manifest) {
        $src = Join-Path $sourceRoot $relative
        $dest = Join-Path $ProjectRoot $relative
        $destDir = Split-Path -Parent $dest
        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        Copy-Item -LiteralPath $src -Destination $dest -Force
    }

    & $python -m compileall -q (Join-Path $ProjectRoot "app")
    if ($LASTEXITCODE -ne 0) { throw "Falha na validação de sintaxe Python." }

    $fastApiVersion = & $python -c "import fastapi; print(fastapi.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "Não foi possível carregar FastAPI no ambiente já instalado." }
    if ($fastApiVersion.Trim() -ne "0.128.2") { throw "FastAPI instalado é $($fastApiVersion.Trim()); esperado 0.128.2 para evitar o erro 500 da telemetria. Rode: .\.venv\Scripts\python.exe -m pip install fastapi==0.128.2" }

    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if ($nodeCommand) {
        Push-Location $ProjectRoot
        try {
            node --check .\app\static\js\app.js
            if ($LASTEXITCODE -ne 0) { throw "Falha na validação JavaScript." }
        } finally { Pop-Location }
    }

    $dbCheck = & $python -c "import sqlite3; c=sqlite3.connect(r'$dbPath'); print(c.execute('PRAGMA quick_check').fetchone()[0]); c.close()"
    if ($LASTEXITCODE -ne 0 -or $dbCheck.Trim() -ne "ok") { throw "A verificação de leitura do banco não retornou ok: $dbCheck" }

    Write-Host "Atualização 4.2.0 aplicada e validada." -ForegroundColor Green
    Write-Host "Versão anterior: $currentVersion" -ForegroundColor Gray
    Write-Host "Versão atual: 4.2.0" -ForegroundColor Green
    Write-Host "FastAPI: $($fastApiVersion.Trim())" -ForegroundColor Gray
    Write-Host "Banco: PRAGMA quick_check = $($dbCheck.Trim())" -ForegroundColor Gray
    Write-Host "Backup do código: $backupRoot" -ForegroundColor Gray
    Write-Host "Agora inicie com .\INICIAR_LOCAL.ps1" -ForegroundColor Cyan
}
catch {
    Write-Host "A validação falhou. Tentando restaurar somente os arquivos de programa/documentação." -ForegroundColor Red
    foreach ($relative in $manifest) {
        $dest = Join-Path $ProjectRoot $relative
        if ($existed[$relative]) {
            $backup = Join-Path $backupRoot $relative
            if (Test-Path $backup -PathType Leaf) { Copy-Item -LiteralPath $backup -Destination $dest -Force }
        } elseif (Test-Path $dest -PathType Leaf) {
            Remove-Item -LiteralPath $dest -Force
        }
    }
    Write-Host "Código anterior restaurado. Banco e .env não foram tocados." -ForegroundColor Yellow
    Write-Host "Backup preservado em: $backupRoot" -ForegroundColor Yellow
    throw
}
