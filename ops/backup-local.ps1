$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Ambiente local não encontrado. Execute .\INSTALAR_LOCAL.ps1 primeiro." }
& $python .\ops\backup_local.py
if ($LASTEXITCODE -ne 0) { throw "O backup local falhou." }
