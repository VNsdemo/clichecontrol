$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Ambiente não instalado. Execute .\INSTALAR_LOCAL.ps1 primeiro." }
& $python -m app.cli create-admin
if ($LASTEXITCODE -ne 0) { throw "Não foi possível criar o administrador." }
