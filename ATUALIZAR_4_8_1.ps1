$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
Set-Location -LiteralPath $ProjectRoot
$sourceRoot = Join-Path $ProjectRoot "update"
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$dbPath = Join-Path $ProjectRoot "data\cliche_next.db"
$versionFile = Join-Path $ProjectRoot "VERSION.txt"
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw "Ambiente Python da instalação existente não encontrado. Atualização cancelada." }
if (-not (Test-Path -LiteralPath $dbPath -PathType Leaf)) { throw "Banco data\cliche_next.db não encontrado. Atualização cancelada para proteger os dados." }
if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot "app\static\css\app.css") -PathType Leaf)) { throw "Pasta update incompleta. Extraia o ZIP 4.8.1 na raiz da instalação 4.8.0 e tente novamente." }
$currentVersion = if (Test-Path -LiteralPath $versionFile -PathType Leaf) { (Get-Content -LiteralPath $versionFile -Raw).Trim() } else { "versão não identificada" }
if ($currentVersion -ne "4.8.0") { throw "Esta atualização exige a versão 4.8.0. Versão identificada: $currentVersion. Nenhum arquivo foi alterado." }
$listener = $null
try { $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction Stop | Select-Object -First 1 } catch {}
if ($listener) { throw "O Clichê Control ainda está rodando na porta 8000. Pressione Ctrl+C no servidor e execute novamente." }
$manifest = @(
  "VERSION.txt", "README.md", "CHANGELOG.md",
  "app\__init__.py", "app\main.py", "app\core\config.py", "app\cli.py", "app\static\index.html", "app\static\css\app.css", "app\static\js\app.js",
  "docs\NAVIGATION_SCROLL_FIX_4_8_1.md",
  "tests\test_frontend_static.py", "tests\test_navigation_scroll.py"
)
foreach ($relative in $manifest) { if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot $relative) -PathType Leaf)) { throw "Arquivo do pacote ausente: update\$relative. Nada foi alterado." } }
$dbSize = (Get-Item -LiteralPath $dbPath).Length
$drive = [System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($dbPath))
$requiredSpace = $dbSize + 67108864
if ($drive.AvailableFreeSpace -lt $requiredSpace) { throw "Espaço livre insuficiente para snapshot SQLite. Nenhum arquivo foi alterado." }
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupRoot = Join-Path $ProjectRoot "backups\pre-4.8.1-$stamp"
if (Test-Path -LiteralPath $backupRoot) { throw "A pasta de backup já existe. Nenhum arquivo foi alterado." }
New-Item -ItemType Directory -Path $backupRoot | Out-Null
$databaseBackup = Join-Path $backupRoot "cliche_next.db"
$existed = @{}
Write-Host "Clichê Control: preparando atualização de $currentVersion para 4.8.1" -ForegroundColor Cyan
Write-Host "O backup do banco e dos arquivos substituídos ficará em: $backupRoot" -ForegroundColor Yellow
Write-Host "Nenhuma migração será executada; o banco será lido somente para snapshot e integridade." -ForegroundColor Yellow
try {
  $env:CC_SOURCE_DB_PATH = $dbPath
  $env:CC_BACKUP_DB_PATH = $databaseBackup
  $snapshotCheck = & $python -c "import os,sqlite3; src=sqlite3.connect(os.environ['CC_SOURCE_DB_PATH']); src.execute('PRAGMA query_only=ON'); dst=sqlite3.connect(os.environ['CC_BACKUP_DB_PATH']); src.backup(dst); dst.commit(); result=dst.execute('PRAGMA integrity_check').fetchone()[0]; fk=dst.execute('PRAGMA foreign_key_check').fetchall(); dst.close(); src.close(); print(result); print(len(fk)); raise SystemExit(0 if result=='ok' and not fk else 2)"
  if ($LASTEXITCODE -ne 0 -or $snapshotCheck[0].Trim() -ne "ok" -or $snapshotCheck[1].Trim() -ne "0") { throw "Snapshot SQLite não passou em integrity_check/foreign_key_check. Código não alterado. Snapshot preservado." }
  foreach ($relative in $manifest) {
    $destination = Join-Path $ProjectRoot $relative
    $existed[$relative] = Test-Path -LiteralPath $destination -PathType Leaf
    if ($existed[$relative]) { $backupFile = Join-Path (Join-Path $backupRoot "code") $relative; New-Item -ItemType Directory -Path (Split-Path -Parent $backupFile) -Force | Out-Null; Copy-Item -LiteralPath $destination -Destination $backupFile }
  }
  foreach ($relative in $manifest) { $source = Join-Path $sourceRoot $relative; $destination = Join-Path $ProjectRoot $relative; New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null; Copy-Item -LiteralPath $source -Destination $destination -Force }
  & $python -m compileall -q (Join-Path $ProjectRoot "app")
  if ($LASTEXITCODE -ne 0) { throw "Falha na compilação Python." }
  $appVersion = & $python -c "from app.main import app; print(app.version)"
  if ($LASTEXITCODE -ne 0 -or $appVersion.Trim() -ne "4.8.1") { throw "A aplicação não carregou na versão 4.8.1." }
  if (Get-Command node -ErrorAction SilentlyContinue) { Push-Location $ProjectRoot; try { node --check .\app\static\js\app.js; if ($LASTEXITCODE -ne 0) { throw "Falha na validação JavaScript." } } finally { Pop-Location } }
  $env:CC_DB_PATH = $dbPath
  $dbCheck = & $python -c "import os,sqlite3; c=sqlite3.connect(os.environ['CC_DB_PATH']); c.execute('PRAGMA query_only=ON'); print(c.execute('PRAGMA quick_check').fetchone()[0]); c.close()"
  if ($LASTEXITCODE -ne 0 -or $dbCheck.Trim() -ne "ok") { throw "A verificação somente leitura do banco falhou: $dbCheck" }
  Write-Host "Atualização 4.8.1 aplicada e validada." -ForegroundColor Green
  Write-Host "Banco operacional preservado; nenhuma migração ou escrita de registros." -ForegroundColor Gray
  Write-Host "Backup de reversão: $backupRoot" -ForegroundColor Gray
  Write-Host "Inicie com .\INICIAR_LOCAL.ps1" -ForegroundColor Cyan
} catch {
  Write-Host "Validação falhou. Restaurando os arquivos de programa/documentação." -ForegroundColor Red
  foreach ($relative in $manifest) {
    $destination = Join-Path $ProjectRoot $relative
    if ($existed.ContainsKey($relative) -and $existed[$relative]) { $backupFile = Join-Path (Join-Path $backupRoot "code") $relative; if (Test-Path -LiteralPath $backupFile -PathType Leaf) { Copy-Item -LiteralPath $backupFile -Destination $destination -Force } }
    elseif ($existed.ContainsKey($relative) -and (Test-Path -LiteralPath $destination -PathType Leaf)) { Remove-Item -LiteralPath $destination -Force }
  }
  Write-Host "Código anterior restaurado. Banco e snapshot preservados." -ForegroundColor Yellow
  Write-Host "Backup: $backupRoot" -ForegroundColor Yellow
  throw
} finally {
  Remove-Item Env:\CC_SOURCE_DB_PATH -ErrorAction SilentlyContinue
  Remove-Item Env:\CC_BACKUP_DB_PATH -ErrorAction SilentlyContinue
  Remove-Item Env:\CC_DB_PATH -ErrorAction SilentlyContinue
}
