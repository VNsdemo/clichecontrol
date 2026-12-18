$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$PatchRoot = Join-Path $ProjectRoot 'update'

if (-not (Test-Path (Join-Path $PatchRoot 'app\api\routes.py'))) {
    throw 'Pasta update não encontrada. Extraia todo o conteúdo do ZIP ATUALIZACAO para dentro da pasta ClicheControl-4.0 e execute novamente.'
}
if (-not (Test-Path '.\data\cliche_next.db')) {
    throw 'Banco local não encontrado em .\data\cliche_next.db. Esta atualização foi feita para preservar uma instalação existente.'
}
if (-not (Test-Path '.\.venv\Scripts\python.exe')) {
    throw 'Ambiente Python .venv não encontrado. Execute a instalação local antes de aplicar esta atualização.'
}
try {
    $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) { throw 'O Clichê Control ainda está aberto na porta 8000. Volte à janela do servidor, pressione Ctrl+C e execute a atualização novamente.' }
} catch {
    if ($_.Exception.Message -like '*ainda está aberto*') { throw }
}

$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupRoot = Join-Path $ProjectRoot "backups\pre-4.1.0-$timestamp"
New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
$relativeFiles = @(
    'VERSION.txt', 'requirements.txt', 'README.md', 'CHANGELOG.md',
    'app\main.py', 'app\core\config.py', 'app\api\routes.py',
    'app\static\index.html', 'app\static\js\app.js',
    'INICIAR_LOCAL.ps1', 'INSTALAR_LOCAL.ps1', '.env.example', '.env.production.example',
    'LEIA-ME-PRIMEIRO.txt', 'docs\GUIA_CADASTRO_CONSULTA_LOCALIZADOR.md'
)
foreach ($relative in $relativeFiles) {
    $source = Join-Path $PatchRoot $relative
    if (-not (Test-Path -LiteralPath $source)) { continue }
    $target = Join-Path $ProjectRoot $relative
    if (Test-Path -LiteralPath $target) {
        $backup = Join-Path $backupRoot $relative
        $backupDir = Split-Path -Parent $backup
        New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
        Copy-Item -LiteralPath $target -Destination $backup -Force
    }
    $targetDir = Split-Path -Parent $target
    New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
    Copy-Item -LiteralPath $source -Destination $target -Force
}

$python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
Write-Host 'Instalando dependências compatíveis da versão 4.1.0...' -ForegroundColor Cyan
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependências. O backup dos arquivos anteriores está em backups\pre-4.1.0-*.' }
& $python -m compileall -q app
if ($LASTEXITCODE -ne 0) { throw 'A verificação de sintaxe Python falhou.' }
& $python -c "import fastapi, reportlab; print('FastAPI', fastapi.__version__); print('ReportLab', reportlab.Version)"
if ($LASTEXITCODE -ne 0) { throw 'As dependências obrigatórias não foram carregadas.' }

Write-Host ''
Write-Host 'Atualização 4.1.0 aplicada.' -ForegroundColor Green
Write-Host 'Banco data\cliche_next.db e arquivo .env não foram modificados.' -ForegroundColor Green
Write-Host "Backup do código anterior: $backupRoot" -ForegroundColor Yellow
Write-Host 'Próximo passo: .\INICIAR_LOCAL.ps1' -ForegroundColor Cyan
