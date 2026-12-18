$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Ambiente não instalado. Execute .\INSTALAR_LOCAL.ps1 primeiro." }
$url = "http://127.0.0.1:8000"
$version = (Get-Content -LiteralPath (Join-Path $ProjectRoot "VERSION.txt") -Raw).Trim()
Write-Host "Clichê Control $version iniciando em $url" -ForegroundColor Cyan
Write-Host "O navegador será aberto assim que o serviço responder." -ForegroundColor Yellow
Write-Host "Para encerrar, pressione Ctrl+C nesta janela." -ForegroundColor Yellow
# Poll the local health endpoint in a background job so the browser never opens
# before Uvicorn is listening (the previous launcher had a startup race).
$browserJob = Start-Job -ArgumentList $url -ScriptBlock {
    param($target)
    for ($i = 0; $i -lt 45; $i++) {
        try {
            $response = Invoke-WebRequest -Uri "$target/health/ready" -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200) { Start-Process $target; return }
        } catch {}
        Start-Sleep -Seconds 1
    }
}
try {
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
} finally {
    if ($browserJob) { Stop-Job $browserJob -ErrorAction SilentlyContinue; Remove-Job $browserJob -Force -ErrorAction SilentlyContinue }
}
