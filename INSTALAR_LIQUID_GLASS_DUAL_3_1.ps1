[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectRoot
)

$ErrorActionPreference = 'Stop'
$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$payloadRoot = Join-Path $scriptRoot 'payload'
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$frontendRoot = Join-Path $ProjectRoot 'frontend-react'
$packagePath = Join-Path $frontendRoot 'package.json'
$versionPath = Join-Path $ProjectRoot 'VERSION.txt'
$bundleRelative = 'app\static\react-comparativo'
$bundlePath = Join-Path $ProjectRoot $bundleRelative
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupPath = Join-Path $ProjectRoot ('backups\pre-liquid-glass-dual-3.1.0-' + $timestamp)
$files = @(
    'frontend-react\src\app\App.tsx',
    'frontend-react\src\main.tsx',
    'frontend-react\src\components\layout\LiquidGlassOptics.tsx',
    'frontend-react\src\styles\clean-liquid.css',
    'frontend-react\src\styles\liquid-glass-modes.css',
    'frontend-react\src\features\preferences\Appearance.tsx',
    'frontend-react\package.json',
    'frontend-react\package-lock.json',
    'docs\LIQUID-GLASS-DUAL-3_1.md'
)
$existingFiles = @()
$bundleExisted = Test-Path -LiteralPath $bundlePath
$locationPushed = $false
$backupCreated = $false

function Write-Step([string]$Message) {
    Write-Host ("`n==> " + $Message) -ForegroundColor Cyan
}

try {
    Write-Step 'Validando instalação e versão do backend'
    if (!(Test-Path -LiteralPath $versionPath)) { throw 'VERSION.txt não encontrado. Informe a raiz do projeto.' }
    $backendVersion = (Get-Content -LiteralPath $versionPath -Raw).Trim()
    if ($backendVersion -ne '4.8.2') { throw ('Base incompatível: esperado backend 4.8.2; encontrado ' + $backendVersion + '.') }
    if (!(Test-Path -LiteralPath $packagePath)) { throw 'frontend-react\package.json não encontrado.' }

    $package = Get-Content -LiteralPath $packagePath -Raw | ConvertFrom-Json
    $currentFrontendVersion = [string]$package.version
    if ($currentFrontendVersion -eq '3.1.0') {
        Write-Host 'Liquid Glass Dual 3.1.0 já está instalado.' -ForegroundColor Green
        exit 0
    }
    if ($currentFrontendVersion -ne '3.0.0') {
        throw ('Versão React não suportada: ' + $currentFrontendVersion + '. Este pacote atualiza somente 3.0.0.')
    }
    if (!(Test-Path -LiteralPath (Join-Path $frontendRoot 'node_modules'))) {
        throw 'Dependências npm não encontradas. Execute npm ci em frontend-react antes de instalar.'
    }
    if (!(Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw 'npm.cmd não está disponível no PATH.' }

    Write-Step 'Conferindo os arquivos do novo frontend'
    foreach ($relative in $files) {
        $source = Join-Path $payloadRoot $relative
        if (!(Test-Path -LiteralPath $source -PathType Leaf)) {
            throw ('Arquivo ausente no pacote: ' + $relative)
        }
    }

    Write-Step 'Criando backup do frontend e do bundle atual'
    New-Item -ItemType Directory -Path $backupPath -Force | Out-Null
    $backupCreated = $true
    foreach ($relative in $files) {
        $current = Join-Path $ProjectRoot $relative
        if (Test-Path -LiteralPath $current -PathType Leaf) {
            $backupFile = Join-Path $backupPath $relative
            $backupDirectory = Split-Path -Parent $backupFile
            New-Item -ItemType Directory -Path $backupDirectory -Force | Out-Null
            Copy-Item -LiteralPath $current -Destination $backupFile -Force
            $existingFiles += $relative
        }
    }
    if ($bundleExisted) {
        $bundleBackup = Join-Path $backupPath $bundleRelative
        $bundleBackupParent = Split-Path -Parent $bundleBackup
        New-Item -ItemType Directory -Path $bundleBackupParent -Force | Out-Null
        Copy-Item -LiteralPath $bundlePath -Destination $bundleBackup -Recurse -Force
    }

    Write-Step 'Instalando a nova experiência visual'
    foreach ($relative in $files) {
        $source = Join-Path $payloadRoot $relative
        $destination = Join-Path $ProjectRoot $relative
        $destinationDirectory = Split-Path -Parent $destination
        New-Item -ItemType Directory -Path $destinationDirectory -Force | Out-Null
        Copy-Item -LiteralPath $source -Destination $destination -Force
    }

    Push-Location $frontendRoot
    $locationPushed = $true

    Write-Step 'Executando TypeScript typecheck'
    & npm.cmd run typecheck
    if ($LASTEXITCODE -ne 0) { throw ('TypeScript typecheck falhou (código ' + $LASTEXITCODE + ').') }

    Write-Step 'Executando testes automatizados do frontend'
    & npm.cmd test
    if ($LASTEXITCODE -ne 0) { throw ('Testes do frontend falharam (código ' + $LASTEXITCODE + ').') }

    Write-Step 'Gerando o bundle React de produção'
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw ('Build Vite falhou (código ' + $LASTEXITCODE + ').') }

    Pop-Location
    $locationPushed = $false
    Write-Host ''
    Write-Host 'Liquid Glass Dual 3.1.0 instalado com sucesso.' -ForegroundColor Green
    Write-Host ('Acesso de desenvolvimento: http://127.0.0.1:5174/?ui=fresh#/appearance')
    Write-Host ('Acesso de produção:       http://127.0.0.1:8000/react?ui=fresh#/appearance')
    Write-Host ('Backup: ' + $backupPath)
    Write-Host 'A interface antiga continua disponível sem o parâmetro ?ui=fresh.'
}
catch {
    if ($locationPushed) {
        Pop-Location
        $locationPushed = $false
    }
    Write-Host ''
    Write-Host ('FALHA: ' + $_.Exception.Message) -ForegroundColor Red
    if ($backupCreated) {
        Write-Step 'Restaurando os arquivos anteriores'
        foreach ($relative in $files) {
            $current = Join-Path $ProjectRoot $relative
            $backupFile = Join-Path $backupPath $relative
            if (Test-Path -LiteralPath $backupFile -PathType Leaf) {
                $parent = Split-Path -Parent $current
                New-Item -ItemType Directory -Path $parent -Force | Out-Null
                Copy-Item -LiteralPath $backupFile -Destination $current -Force
            } elseif ($existingFiles -notcontains $relative) {
                if (Test-Path -LiteralPath $current -PathType Leaf) { Remove-Item -LiteralPath $current -Force }
            }
        }
        if (Test-Path -LiteralPath $bundlePath) { Remove-Item -LiteralPath $bundlePath -Recurse -Force }
        if ($bundleExisted) {
            $bundleBackup = Join-Path $backupPath $bundleRelative
            if (Test-Path -LiteralPath $bundleBackup) {
                $bundleParent = Split-Path -Parent $bundlePath
                New-Item -ItemType Directory -Path $bundleParent -Force | Out-Null
                Copy-Item -LiteralPath $bundleBackup -Destination $bundlePath -Recurse -Force
            }
        }
        Write-Host 'Rollback concluído. O bundle anterior foi restaurado.' -ForegroundColor Yellow
    }
    exit 1
}
