$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$databaseFile = Join-Path $ProjectRoot "data\cliche_next.db"
if (-not (Test-Path -LiteralPath $databaseFile)) {
    throw "Banco com a base real não encontrado em .\data\cliche_next.db. Extraia o ZIP completo novamente."
}
if ((Get-Item -LiteralPath $databaseFile).Length -lt 100MB) {
    throw "O banco incluído está menor que o esperado; a extração pode estar incompleta. Extraia o ZIP completo novamente."
}

function Test-PythonVersion($Command, $Arguments) {
    try {
        $output = & $Command @Arguments -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
        $parts = $output.Trim().Split('.')
        $major = [int]$parts[0]; $minor = [int]$parts[1]
        if ($major -eq 3 -and $minor -ge 12 -and $minor -le 13) { return $output.Trim() }
    } catch {}
    return $null
}

$pythonCommand = $null
$pythonArgs = @()
$pythonVersion = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($version in @("3.13", "3.12")) {
        $candidate = Test-PythonVersion "py" @("-$version")
        if ($candidate) { $pythonCommand = "py"; $pythonArgs = @("-$version"); $pythonVersion = $candidate; break }
    }
}
if (-not $pythonCommand -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $candidate = Test-PythonVersion "python" @()
    if ($candidate) { $pythonCommand = "python"; $pythonVersion = $candidate }
}
if (-not $pythonCommand) {
    throw "Python 3.12 ou 3.13 (64-bit) não foi encontrado. Instale uma versão suportada e execute novamente."
}

Write-Host "Usando Python $pythonVersion" -ForegroundColor Cyan
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $pythonCommand @pythonArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Não foi possível criar o ambiente virtual." }
}
$venvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Falha ao atualizar pip." }
& $venvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependências de execução." }
New-Item -ItemType Directory -Force -Path ".\data", ".\private\uploads", ".\backups" | Out-Null
if (-not (Test-Path ".env")) {
    $bytes = New-Object byte[] 48
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $secret = [Convert]::ToBase64String($bytes)
    $content = @"
APP_NAME=Clichê Control 4.6.0
ENVIRONMENT=development
DATABASE_URL=sqlite:///./data/cliche_next.db
SESSION_SECRET=$secret
AUTO_CREATE_SCHEMA=true
COOKIE_SECURE=false
UPLOAD_DIR=./private/uploads
MAX_UPLOAD_MB=40
SESSION_MAX_AGE_HOURS=10
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
WEB_CONCURRENCY=1
"@
    [System.IO.File]::WriteAllText((Join-Path $ProjectRoot ".env"), $content.Trim(), (New-Object System.Text.UTF8Encoding($false)))
}
& $venvPython -m app.cli create-schema
if ($LASTEXITCODE -ne 0) { throw "Falha ao preparar o banco local." }
Write-Host "Instalação local concluída." -ForegroundColor Green
Write-Host "Próximo passo: .\CRIAR_ADMIN.ps1 e depois .\INICIAR_LOCAL.ps1" -ForegroundColor Yellow
