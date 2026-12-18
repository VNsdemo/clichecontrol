$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$sourceRoot = Join-Path $ProjectRoot "update"
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$dbPath = Join-Path $ProjectRoot "data\cliche_next.db"
$currentVersionFile = Join-Path $ProjectRoot "VERSION.txt"

if (-not (Test-Path $python -PathType Leaf)) { throw "Ambiente Python não encontrado. Abra o PowerShell na pasta da instalação 4.2.0; não execute a instalação do zero." }
if (-not (Test-Path $dbPath -PathType Leaf)) { throw "Banco data\cliche_next.db não encontrado. Atualização cancelada para proteger os dados." }
if (-not (Test-Path (Join-Path $sourceRoot "app\api\routes.py") -PathType Leaf)) { throw "Pasta update não encontrada. Extraia o ZIP 4.4.0 na raiz da instalação e tente novamente." }

$currentVersion = if (Test-Path $currentVersionFile) { (Get-Content $currentVersionFile -Raw).Trim() } else { "versão não identificada" }
if ($currentVersion -ne "4.2.0") { throw "Esta atualização foi preparada para a instalação 4.2.0. Versão identificada: $currentVersion. Nenhum arquivo foi alterado." }

$listener = $null
try { $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction Stop | Select-Object -First 1 } catch {}
if ($listener) { throw "O Clichê Control ainda parece estar rodando na porta 8000. Pressione Ctrl+C na janela do servidor e execute novamente." }

$manifest = @(
    "VERSION.txt",
    "README.md",
    "CHANGELOG.md",
    "LEIA-ME-PRIMEIRO.txt",
    "INICIAR_LOCAL.ps1",
    "INSTALAR_LOCAL.ps1",
    ".env.example",
    ".env.production.example",
    "app\__init__.py",
    "app\main.py",
    "app\cli.py",
    "app\core\config.py",
    "app\api\routes.py",
    "app\services\identity.py",
    "app\services\inventory.py",
    "app\static\index.html",
    "app\static\js\app.js",
    "app\static\css\app.css",
    "tests\test_workflow.py",
    "docs\RELACIONAMENTOS_APROVEITAMENTOS_4_4.md"
)

foreach ($relative in $manifest) {
    $src = Join-Path $sourceRoot $relative
    if (-not (Test-Path $src -PathType Leaf)) { throw "Arquivo do pacote está faltando: update\$relative. Nada foi alterado." }
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupRoot = Join-Path $ProjectRoot "backups\pre-4.4.0-$stamp"
New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
$existed = @{}

Write-Host "Clichê Control: preparando atualização de $currentVersion para 4.4.0" -ForegroundColor Cyan
Write-Host "Banco, .env, ambiente Python e contas serão preservados." -ForegroundColor Yellow
Write-Host "Backup dos arquivos substituídos: $backupRoot" -ForegroundColor Yellow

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
    if ($fastApiVersion.Trim() -ne "0.128.2") { throw "FastAPI instalado é $($fastApiVersion.Trim()); esperado 0.128.2 para evitar a incompatibilidade de telemetria corrigida no hotfix. Atualização cancelada." }

    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if ($nodeCommand) {
        Push-Location $ProjectRoot
        try {
            node --check .\app\static\js\app.js
            if ($LASTEXITCODE -ne 0) { throw "Falha na validação JavaScript." }
        } finally { Pop-Location }
    } else {
        Write-Host "Node.js não encontrado; validação JavaScript local foi ignorada. A sintaxe foi validada antes da entrega." -ForegroundColor DarkYellow
    }

    $env:CC_DB_PATH = $dbPath
    $dbCheck = & $python -c "import os,sqlite3; c=sqlite3.connect(os.environ['CC_DB_PATH']); c.execute('PRAGMA query_only=ON'); print(c.execute('PRAGMA quick_check').fetchone()[0]); c.close()"
    Remove-Item Env:\CC_DB_PATH -ErrorAction SilentlyContinue
    if ($LASTEXITCODE -ne 0 -or $dbCheck.Trim() -ne "ok") { throw "A verificação de leitura do banco não retornou ok: $dbCheck" }

    Write-Host "Atualização 4.4.0 aplicada e validada." -ForegroundColor Green
    Write-Host "Versão anterior: $currentVersion" -ForegroundColor Gray
    Write-Host "Versão atual: 4.4.0" -ForegroundColor Green
    Write-Host "FastAPI: $($fastApiVersion.Trim())" -ForegroundColor Gray
    Write-Host "Banco (somente leitura): PRAGMA quick_check = $($dbCheck.Trim())" -ForegroundColor Gray
    Write-Host "Backup do código: $backupRoot" -ForegroundColor Gray
    Write-Host "Agora inicie com .\INICIAR_LOCAL.ps1" -ForegroundColor Cyan
}
catch {
    Remove-Item Env:\CC_DB_PATH -ErrorAction SilentlyContinue
    Write-Host "A validação falhou. Restaurando os arquivos anteriores." -ForegroundColor Red
    foreach ($relative in $manifest) {
        $dest = Join-Path $ProjectRoot $relative
        if ($existed[$relative]) {
            $backup = Join-Path $backupRoot $relative
            if (Test-Path $backup -PathType Leaf) { Copy-Item -LiteralPath $backup -Destination $dest -Force }
        } elseif (Test-Path $dest -PathType Leaf) {
            Remove-Item -LiteralPath $dest -Force
        }
    }
    Write-Host "Código anterior restaurado. Banco, .env, ambiente Python e usuário ADM não foram tocados." -ForegroundColor Yellow
    Write-Host "Backup preservado em: $backupRoot" -ForegroundColor Yellow
    throw
}
