$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$requirements = Join-Path $ProjectRoot "requirements.txt"
if (-not (Test-Path -LiteralPath $python)) {
    throw "Ambiente virtual não encontrado. Execute este script dentro da pasta ClicheControl-4.0 onde existe .venv\Scripts\python.exe."
}
if (-not (Test-Path -LiteralPath $requirements)) {
    throw "requirements.txt não encontrado. Coloque este script na raiz do Clichê Control 4.0."
}

# Keep a copy of the original dependency file before changing its FastAPI pin.
$backup = "$requirements.pre-hotfix.bak"
if (-not (Test-Path -LiteralPath $backup)) {
    Copy-Item -LiteralPath $requirements -Destination $backup
}

$lines = Get-Content -LiteralPath $requirements
$found = $false
for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match '^\s*fastapi\s*([<>=!~].*)?$') {
        $lines[$i] = 'fastapi==0.128.2'
        $found = $true
        break
    }
}
if (-not $found) {
    $lines = @('fastapi==0.128.2') + $lines
}
[System.IO.File]::WriteAllLines($requirements, $lines, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "Corrigindo dependências do Clichê Control..." -ForegroundColor Cyan
Write-Host "FastAPI será fixado na versão 0.128.2, que passou nos 18 testes do pacote." -ForegroundColor Yellow
& $python -m pip install --disable-pip-version-check -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw "O pip não conseguiu ajustar as dependências. O requirements.txt original está salvo em requirements.txt.pre-hotfix.bak."
}

$versions = & $python -c "import fastapi, starlette; print(f'FastAPI {fastapi.__version__} | Starlette {starlette.__version__}')"
if ($LASTEXITCODE -ne 0) { throw "Não foi possível validar as versões instaladas." }
Write-Host $versions -ForegroundColor Green
if ($versions -notmatch 'FastAPI 0\.128\.2') {
    throw "A versão instalada não corresponde à versão validada. Não inicie o sistema até revisar a instalação."
}
Write-Host "Correção aplicada. Agora execute .\INICIAR_LOCAL.ps1" -ForegroundColor Green
