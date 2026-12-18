$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
Set-Location -LiteralPath $ProjectRoot

$sourceRoot = Join-Path $ProjectRoot "update"
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$dbPath = Join-Path $ProjectRoot "data\cliche_next.db"
$versionFile = Join-Path $ProjectRoot "VERSION.txt"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw "Ambiente Python da instalação existente não encontrado. Atualização cancelada." }
if (-not (Test-Path -LiteralPath $dbPath -PathType Leaf)) { throw "Banco data\cliche_next.db não encontrado. Atualização cancelada para proteger os dados." }
if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot "app\api\routes.py") -PathType Leaf)) { throw "Pasta update não encontrada. Extraia o ZIP 4.6.0 na raiz da instalação e tente novamente." }

$currentVersion = if (Test-Path -LiteralPath $versionFile -PathType Leaf) { (Get-Content -LiteralPath $versionFile -Raw).Trim() } else { "versão não identificada" }
if ($currentVersion -ne "4.5.0") { throw "Esta atualização exige a versão 4.5.0. Versão identificada: $currentVersion. Nenhum arquivo foi alterado." }

$listener = $null
try { $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction Stop | Select-Object -First 1 } catch {}
if ($listener) { throw "O Clichê Control ainda está rodando na porta 8000. Pressione Ctrl+C no servidor e execute novamente." }

$manifest = @(
    "VERSION.txt", "README.md", "CHANGELOG.md", "LEIA-ME-PRIMEIRO.txt",
    ".env.production.example", "INICIAR_LOCAL.ps1", "INSTALAR_LOCAL.ps1", "app\__init__.py",
    "app\main.py", "app\cli.py", "app\core\config.py", "app\api\routes.py",
    "app\static\index.html", "app\static\js\app.js", "app\static\css\app.css",
    "docs\ARCHITECTURE.md", "docs\GUIA_CADASTRO_CONSULTA_LOCALIZADOR.md", "docs\GUIA_OPERACIONAL.md",
    "docs\SINCRONIZACAO_DBFTP_4_2.md", "docs\RELACIONAMENTOS_APROVEITAMENTOS_4_4.md", "docs\BASE_REAL_IMPORTADA.md",
    "tests\test_workflow.py", "tests\test_frontend_static.py", "tests\test_theme_migration.py"
)

foreach ($relative in $manifest) {
    if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot $relative) -PathType Leaf)) {
        throw "Arquivo do pacote ausente: update\$relative. Nada foi alterado."
    }
}

$dbSize = (Get-Item -LiteralPath $dbPath).Length
$drive = [System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($dbPath))
$requiredSpace = $dbSize + 134217728
if ($drive.AvailableFreeSpace -lt $requiredSpace) {
    throw "Espaço livre insuficiente para criar o snapshot SQLite completo e validá-lo. Nenhum arquivo foi alterado."
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupRoot = Join-Path $ProjectRoot "backups\pre-4.6.0-$stamp"
if (Test-Path -LiteralPath $backupRoot) { throw "A pasta de backup já existe: $backupRoot. Nenhum arquivo foi alterado." }
New-Item -ItemType Directory -Path $backupRoot | Out-Null
$databaseBackup = Join-Path $backupRoot "cliche_next.db"
$existed = @{}

Write-Host "Clichê Control: preparando atualização de $currentVersion para 4.6.0" -ForegroundColor Cyan
Write-Host "O backup completo do banco e os arquivos substituídos ficarão em: $backupRoot" -ForegroundColor Yellow
Write-Host "O banco operacional não será aberto para escrita nem migrado por esta atualização." -ForegroundColor Yellow

try {
    $env:CC_SOURCE_DB_PATH = $dbPath
    $env:CC_BACKUP_DB_PATH = $databaseBackup
    $snapshotCheck = & $python -c "import os,sqlite3; src=sqlite3.connect(os.environ['CC_SOURCE_DB_PATH']); src.execute('PRAGMA query_only=ON'); dst=sqlite3.connect(os.environ['CC_BACKUP_DB_PATH']); src.backup(dst); dst.commit(); result=dst.execute('PRAGMA integrity_check').fetchone()[0]; fk=dst.execute('PRAGMA foreign_key_check').fetchall(); dst.close(); src.close(); print(result); print(len(fk)); raise SystemExit(0 if result=='ok' and not fk else 2)"
    if ($LASTEXITCODE -ne 0 -or $snapshotCheck[0].Trim() -ne "ok" -or $snapshotCheck[1].Trim() -ne "0") {
        throw "O snapshot SQLite não passou em integrity_check/foreign_key_check. O código não foi alterado. Snapshot preservado: $databaseBackup"
    }

    foreach ($relative in $manifest) {
        $destination = Join-Path $ProjectRoot $relative
        $existed[$relative] = Test-Path -LiteralPath $destination -PathType Leaf
        if ($existed[$relative]) {
            $backupFile = Join-Path (Join-Path $backupRoot "code") $relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $backupFile) -Force | Out-Null
            Copy-Item -LiteralPath $destination -Destination $backupFile
        }
    }

    foreach ($relative in $manifest) {
        $source = Join-Path $sourceRoot $relative
        $destination = Join-Path $ProjectRoot $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
        Copy-Item -LiteralPath $source -Destination $destination -Force
    }

    & $python -m compileall -q (Join-Path $ProjectRoot "app")
    if ($LASTEXITCODE -ne 0) { throw "Falha na validação de sintaxe Python." }
    $appVersion = & $python -c "from app.main import app; print(app.version)"
    if ($LASTEXITCODE -ne 0 -or $appVersion.Trim() -ne "4.6.0") { throw "A aplicação não carregou na versão 4.6.0." }

    if (Get-Command node -ErrorAction SilentlyContinue) {
        Push-Location $ProjectRoot
        try {
            node --check .\app\static\js\app.js
            if ($LASTEXITCODE -ne 0) { throw "Falha na validação JavaScript." }
            node --check .\app\static\js\api.js
            if ($LASTEXITCODE -ne 0) { throw "Falha na validação do cliente da API." }
        } finally { Pop-Location }
    }

    $runtimeConfig = & $python -c "from app.core.config import settings; print(settings.environment.lower()); print(str(settings.auto_create_schema).lower())"
    if ($LASTEXITCODE -ne 0) { throw "Não foi possível conferir a configuração de inicialização." }
    if ($runtimeConfig[0].Trim() -eq "production" -and $runtimeConfig[1].Trim() -ne "false") {
        throw "Produção exige AUTO_CREATE_SCHEMA=false. Corrija a configuração antes de iniciar."
    }

    $env:CC_DB_PATH = $dbPath
    $dbCheck = & $python -c "import os,sqlite3; c=sqlite3.connect(os.environ['CC_DB_PATH']); c.execute('PRAGMA query_only=ON'); print(c.execute('PRAGMA quick_check').fetchone()[0]); c.close()"
    if ($LASTEXITCODE -ne 0 -or $dbCheck.Trim() -ne "ok") { throw "A verificação somente leitura do banco falhou: $dbCheck" }

    Write-Host "Atualização 4.6.0 aplicada e validada." -ForegroundColor Green
    Write-Host "Banco operacional: preservado e consultado somente para leitura." -ForegroundColor Gray
    Write-Host "AUTO_CREATE_SCHEMA: $($runtimeConfig[1].Trim()) (ambiente $($runtimeConfig[0].Trim()))." -ForegroundColor Gray
    Write-Host "Backup de reversão: $backupRoot" -ForegroundColor Gray
    Write-Host "Inicie com .\INICIAR_LOCAL.ps1" -ForegroundColor Cyan
}
catch {
    Write-Host "A validação falhou. Restaurando somente os arquivos de programa/documentação." -ForegroundColor Red
    foreach ($relative in $manifest) {
        $destination = Join-Path $ProjectRoot $relative
        if ($existed.ContainsKey($relative) -and $existed[$relative]) {
            $backupFile = Join-Path (Join-Path $backupRoot "code") $relative
            if (Test-Path -LiteralPath $backupFile -PathType Leaf) { Copy-Item -LiteralPath $backupFile -Destination $destination -Force }
        } elseif ($existed.ContainsKey($relative) -and (Test-Path -LiteralPath $destination -PathType Leaf)) {
            Remove-Item -LiteralPath $destination -Force
        }
    }
    Write-Host "Código anterior restaurado. Banco e snapshot não foram alterados/removidos." -ForegroundColor Yellow
    Write-Host "Backup preservado em: $backupRoot" -ForegroundColor Yellow
    throw
}
finally {
    Remove-Item Env:\CC_SOURCE_DB_PATH -ErrorAction SilentlyContinue
    Remove-Item Env:\CC_BACKUP_DB_PATH -ErrorAction SilentlyContinue
    Remove-Item Env:\CC_DB_PATH -ErrorAction SilentlyContinue
}
