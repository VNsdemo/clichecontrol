$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Ambiente não instalado. Execute INSTALAR_LOCAL.ps1." }
& $python -m pip install -r .\requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependências de teste." }
& $python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Testes automatizados falharam." }
if (Get-Command node -ErrorAction SilentlyContinue) {
    node --check .\app\static\js\app.js
    if ($LASTEXITCODE -ne 0) { throw "Validação JavaScript do app falhou." }
    node --check .\app\static\js\api.js
    if ($LASTEXITCODE -ne 0) { throw "Validação JavaScript da API falhou." }
} else {
    Write-Host "Node.js não encontrado; validação JavaScript ignorada." -ForegroundColor Yellow
}
Write-Host "Validações concluídas." -ForegroundColor Green
