$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendRoot = Join-Path $ProjectRoot 'frontend-react'
$BuildOutput = Join-Path $ProjectRoot 'app\static\react-pilot'

Write-Host ''
Write-Host 'Cliche Control - Build do piloto React' -ForegroundColor Cyan
Write-Host "Projeto: $ProjectRoot"

$NodeCommand = Get-Command node -ErrorAction SilentlyContinue
$NpmCommand = Get-Command npm -ErrorAction SilentlyContinue
if (-not $NodeCommand -or -not $NpmCommand) {
    throw 'Node.js e npm nao foram encontrados. Instale Node.js 22.12 ou superior (ou 20.19+ compatível com Vite 8) e abra um novo PowerShell.'
}

$NodeText = (& node --version).Trim().TrimStart('v')
try { $NodeVersion = [version]$NodeText } catch { throw "Versao do Node invalida: $NodeText" }
$SupportedNode = (($NodeVersion.Major -eq 20) -and ($NodeVersion -ge [version]'20.19.0')) -or (($NodeVersion.Major -ge 22) -and ($NodeVersion -ge [version]'22.12.0'))
if (-not $SupportedNode) {
    throw "Node.js $NodeText nao atende ao requisito do Vite 8. Use Node 20.19+ ou 22.12+."
}

if (-not (Test-Path (Join-Path $FrontendRoot 'package.json'))) {
    throw "package.json nao encontrado em $FrontendRoot"
}

Push-Location $FrontendRoot
try {
    Write-Host "Node.js: $NodeText" -ForegroundColor Green
    Write-Host 'Instalando dependencias do frontend...' -ForegroundColor Yellow
    & npm install --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw "npm install terminou com codigo $LASTEXITCODE" }

    Write-Host 'Compilando React para o FastAPI...' -ForegroundColor Yellow
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build terminou com codigo $LASTEXITCODE" }
} finally {
    Pop-Location
}

$BuiltIndex = Join-Path $BuildOutput 'index.html'
$AssetDirectory = Join-Path $BuildOutput 'assets'
if (-not (Test-Path $BuiltIndex) -or -not (Test-Path $AssetDirectory)) {
    throw 'Build terminou sem gerar index.html e assets; verifique a saida do Vite.'
}
$AssetCount = @(Get-ChildItem -LiteralPath $AssetDirectory -File -Recurse).Count
if ($AssetCount -lt 2) { throw "Build incompleto: apenas $AssetCount asset(s) encontrado(s)." }

Write-Host ''
Write-Host 'Build React concluido.' -ForegroundColor Green
Write-Host "Arquivos compilados: $AssetCount"
Write-Host 'Reinicie o Cliche Control e abra http://127.0.0.1:8000/react-pilot'
Write-Host 'A interface estavel continua em http://127.0.0.1:8000/'
