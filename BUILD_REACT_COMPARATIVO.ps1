param(
    [string]$ProjectRoot = '',
    [switch]$ForceInstall
)
$ErrorActionPreference = 'Stop'
$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($ProjectRoot)) { $ProjectRoot = $ScriptRoot }
if (!(Test-Path -LiteralPath $ProjectRoot -PathType Container)) { throw "Raiz do projeto não encontrada: $ProjectRoot" }
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$FrontendRoot = Join-Path $ProjectRoot 'frontend-react'
$OutputRoot = Join-Path $ProjectRoot 'app\static\react-comparativo'
$OutputIndex = Join-Path $OutputRoot 'index.html'

if (!(Test-Path (Join-Path $FrontendRoot 'package.json'))) {
    throw "Não encontrei frontend-react/package.json em $ProjectRoot"
}

$nodeCommand = Get-Command node -ErrorAction SilentlyContinue
$npmCommand = Get-Command npm -ErrorAction SilentlyContinue
if (!$nodeCommand -or !$npmCommand) { throw 'Node.js e npm são necessários para compilar o React.' }
$nodeVersionText = (& node --version).Trim().TrimStart('v')
try { $nodeVersion = [version]$nodeVersionText } catch { throw "Não consegui identificar a versão do Node.js: $nodeVersionText" }
$nodeOk = (($nodeVersion.Major -eq 20 -and $nodeVersion -ge [version]'20.19.0') -or ($nodeVersion.Major -ge 22 -and $nodeVersion -ge [version]'22.12.0'))
if (!$nodeOk) { throw "Node.js $nodeVersionText não é compatível. Instale Node.js 22.12+ ou 20.19+." }

$VitePackage = Join-Path $FrontendRoot 'node_modules\vite\package.json'
$ShouldInstall = $ForceInstall -or !(Test-Path $VitePackage)
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$backupRoot = Join-Path $ProjectRoot "backups\react-build-pre-$stamp"
$hadOutput = Test-Path $OutputRoot
if ($hadOutput) {
    New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    Copy-Item -LiteralPath $OutputRoot -Destination (Join-Path $backupRoot 'react-comparativo') -Recurse -Force
}

Push-Location $FrontendRoot
try {
    if ($ShouldInstall) {
        Write-Host 'Instalando dependências React/Vite (requer internet na primeira execução)...' -ForegroundColor Cyan
        npm install --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw 'npm install falhou. Confira a conexão e tente novamente.' }
    } else {
        Write-Host 'Dependências já instaladas; mantendo node_modules e evitando novo download.' -ForegroundColor DarkCyan
    }

    Write-Host 'Compilando a interface React para o FastAPI...' -ForegroundColor Cyan
    npm run build
    if ($LASTEXITCODE -ne 0) { throw 'A compilação Vite falhou.' }

    if (!(Test-Path $OutputIndex)) { throw "Build terminou sem gerar $OutputIndex" }
    $html = Get-Content -LiteralPath $OutputIndex -Raw -Encoding UTF8
    $assetMatches = [regex]::Matches($html, '(?:src|href)="(?<url>/react-assets/assets/[^"]+)"')
    $jsAssets = @($assetMatches | ForEach-Object { $_.Groups['url'].Value } | Where-Object { $_ -match '\.js($|\?)' })
    $cssAssets = @($assetMatches | ForEach-Object { $_.Groups['url'].Value } | Where-Object { $_ -match '\.css($|\?)' })
    if ($jsAssets.Count -lt 1) { throw 'O index.html compilado não referencia bundle JavaScript em /react-assets/.' }
    if ($cssAssets.Count -lt 1) { throw 'O index.html compilado não referencia arquivo CSS em /react-assets/.' }
    foreach ($assetUrl in @($jsAssets + $cssAssets)) {
        $fileName = Split-Path (($assetUrl -split '\?')[0]) -Leaf
        $assetPath = Join-Path (Join-Path $OutputRoot 'assets') $fileName
        if (!(Test-Path -LiteralPath $assetPath)) { throw "Asset compilado referenciado, mas ausente: $assetPath" }
    }
} catch {
    if ($hadOutput -and (Test-Path (Join-Path $backupRoot 'react-comparativo'))) {
        if (Test-Path $OutputRoot) { Remove-Item -LiteralPath $OutputRoot -Recurse -Force }
        Copy-Item -LiteralPath (Join-Path $backupRoot 'react-comparativo') -Destination $OutputRoot -Recurse -Force
        Write-Warning "Build anterior restaurado a partir de $backupRoot"
    } elseif (Test-Path $OutputRoot) {
        Remove-Item -LiteralPath $OutputRoot -Recurse -Force
    }
    throw
} finally {
    Pop-Location
}

Write-Host ''
Write-Host 'React Experience compilado e assets verificados.' -ForegroundColor Green
Write-Host 'Interface React: http://127.0.0.1:8000/react' -ForegroundColor Green
Write-Host 'Interface original preservada: http://127.0.0.1:8000/' -ForegroundColor Green
if ($hadOutput) { Write-Host "Build anterior disponível em: $backupRoot" -ForegroundColor DarkCyan }
