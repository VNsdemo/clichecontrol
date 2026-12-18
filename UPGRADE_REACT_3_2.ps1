[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectRoot
)

$ErrorActionPreference = 'Stop'
$PackageRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
if (!(Test-Path -LiteralPath $ProjectRoot -PathType Container)) { throw "Raiz do projeto não encontrada: $ProjectRoot" }
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path

function Get-CheckedTarget([string]$Root, [string]$RelativePath) {
    $target = [System.IO.Path]::GetFullPath((Join-Path $Root $RelativePath))
    $prefix = $Root.TrimEnd([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
    if (!$target.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Caminho fora da raiz autorizada: $RelativePath"
    }
    return $target
}

$versionFile = Get-CheckedTarget $ProjectRoot 'VERSION.txt'
if (!(Test-Path -LiteralPath $versionFile -PathType Leaf)) { throw 'VERSION.txt não encontrado. Atualização cancelada.' }
$backendVersion = (Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8).Trim()
if ($backendVersion -ne '4.8.2') { throw "A atualização React 3.2 exige backend 4.8.2. Encontrado: $backendVersion." }

$frontendRoot = Get-CheckedTarget $ProjectRoot 'frontend-react'
$sourceFrontendRoot = Get-CheckedTarget $PackageRoot 'frontend-react'
$targetPackagePath = Get-CheckedTarget $ProjectRoot 'frontend-react\package.json'
$sourcePackagePath = Get-CheckedTarget $PackageRoot 'frontend-react\package.json'
foreach ($required in @($targetPackagePath, $sourcePackagePath)) {
    if (!(Test-Path -LiteralPath $required -PathType Leaf)) { throw "package.json ausente: $required" }
}
$installedPackage = Get-Content -LiteralPath $targetPackagePath -Raw -Encoding UTF8 | ConvertFrom-Json
$targetPackage = Get-Content -LiteralPath $sourcePackagePath -Raw -Encoding UTF8 | ConvertFrom-Json
if ([string]$installedPackage.version -ne '3.1.0') {
    throw "Base React incompatível: esperado 3.1.0, encontrado $($installedPackage.version). Nenhum arquivo foi alterado."
}
if ([string]$targetPackage.version -ne '3.2.0') {
    throw "Pacote de origem não é React 3.2.0 (encontrado $($targetPackage.version))."
}

$manifest = @(
    'frontend-react\src',
    'frontend-react\index.html',
    'frontend-react\package.json',
    'frontend-react\package-lock.json',
    'frontend-react\vite.config.js',
    'frontend-react\vitest.config.js',
    'frontend-react\tsconfig.json',
    'BUILD_REACT_COMPARATIVO.ps1',
    'UPGRADE_REACT_3_2.ps1',
    'INSTRUCOES-REACT-3.2.txt',
    'README.md',
    'CHANGELOG.md',
    'docs\BLUEPRINT_OPERATIONAL.md',
    'docs\PRODUCTION_READINESS.md',
    'docs\REPOSITORY_STRUCTURE.md',
    'docs\REACT_EXPERIENCE_2_0.md',
    'docs\AUDITORIA_TECNICA_REACT_2_0.md',
    'docs\REACT_COMPARATIVO.md'
)

foreach ($relative in $manifest) {
    $source = Get-CheckedTarget $PackageRoot $relative
    if (!(Test-Path -LiteralPath $source)) { throw "Pacote React 3.2 incompleto. Arquivo ausente: $relative" }
    [void](Get-CheckedTarget $ProjectRoot $relative)
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$backupRoot = Get-CheckedTarget $ProjectRoot ("backups\pre-react-blueprint-3.2-$stamp")
if (Test-Path -LiteralPath $backupRoot) { throw "Snapshot já existe: $backupRoot" }
$backupCode = Join-Path $backupRoot 'code'
$bundlePath = Get-CheckedTarget $ProjectRoot 'app\static\react-comparativo'
$hadBundle = Test-Path -LiteralPath $bundlePath -PathType Container
$existed = @{}
$backupCreated = $false
$locationPushed = $false

$node = Get-Command node -ErrorAction SilentlyContinue
$npm = Get-Command npm -ErrorAction SilentlyContinue
if (!$node -or !$npm) { throw 'Node.js 24.x e npm são necessários para aplicar a atualização React.' }
$nodeVersionText = (& node --version).Trim().TrimStart('v')
try { $nodeVersion = [version]$nodeVersionText } catch { throw "Versão Node inválida: $nodeVersionText" }
if ($nodeVersion.Major -ne 24) { throw "Esta atualização foi preparada para Node.js 24.x; encontrado $nodeVersionText." }
$listener = $null
try { $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction Stop | Select-Object -First 1 } catch {}
if ($listener) { throw 'Encerre o Clichê Control (Ctrl+C) antes de atualizar; a porta 8000 ainda está em uso.' }

New-Item -ItemType Directory -Path $backupCode -Force | Out-Null
$backupCreated = $true
if ($hadBundle) {
    Copy-Item -LiteralPath $bundlePath -Destination (Join-Path $backupRoot 'react-comparativo') -Recurse -Force
}
foreach ($relative in $manifest) {
    $destination = Get-CheckedTarget $ProjectRoot $relative
    $existed[$relative] = Test-Path -LiteralPath $destination
    if ($existed[$relative]) {
        $backup = Join-Path $backupCode $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $backup) -Force | Out-Null
        Copy-Item -LiteralPath $destination -Destination $backup -Recurse -Force
    }
}

Write-Host 'Clichê Control: atualizando a experiência React 3.1.0 -> 3.2.0.' -ForegroundColor Cyan
Write-Host 'Backend 4.8.2, SPA em /, banco, .env e fontes oficiais permanecem fora da atualização.' -ForegroundColor Yellow
Write-Host "Snapshot: $backupRoot" -ForegroundColor Yellow

try {
    foreach ($relative in $manifest) {
        $source = Get-CheckedTarget $PackageRoot $relative
        $destination = Get-CheckedTarget $ProjectRoot $relative
        if ((Get-Item -LiteralPath $source).PSIsContainer) {
            if (!(Test-Path -LiteralPath $destination -PathType Container)) { New-Item -ItemType Directory -Path $destination -Force | Out-Null }
            Get-ChildItem -LiteralPath $source -Force | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination $destination -Recurse -Force
            }
        } else {
            New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
            Copy-Item -LiteralPath $source -Destination $destination -Force
        }
    }

    Push-Location $frontendRoot
    $locationPushed = $true
    if (!(Test-Path -LiteralPath (Join-Path $frontendRoot 'node_modules\vite\package.json'))) {
        Write-Host 'Instalando dependências pelo lockfile...' -ForegroundColor Cyan
        & npm ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw "npm ci falhou (código $LASTEXITCODE)." }
    }

    Write-Host 'Validando TypeScript...' -ForegroundColor Cyan
    & npm run typecheck
    if ($LASTEXITCODE -ne 0) { throw "TypeScript falhou (código $LASTEXITCODE)." }

    Write-Host 'Executando testes React...' -ForegroundColor Cyan
    & npm test -- --run
    if ($LASTEXITCODE -ne 0) { throw "Testes React falharam (código $LASTEXITCODE)." }

    Write-Host 'Gerando bundle de produção...' -ForegroundColor Cyan
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "Build Vite falhou (código $LASTEXITCODE)." }
    Pop-Location
    $locationPushed = $false

    $indexPath = Get-CheckedTarget $ProjectRoot 'app\static\react-comparativo\index.html'
    if (!(Test-Path -LiteralPath $indexPath -PathType Leaf)) { throw 'Build finalizou sem index.html na rota React.' }
    $html = Get-Content -LiteralPath $indexPath -Raw -Encoding UTF8
    $assets = [regex]::Matches($html, '(?:src|href)="(?<url>/react-assets/assets/[^"]+)"')
    $jsAssets = @($assets | ForEach-Object { $_.Groups['url'].Value } | Where-Object { $_ -match '\.js($|\?)' })
    $cssAssets = @($assets | ForEach-Object { $_.Groups['url'].Value } | Where-Object { $_ -match '\.css($|\?)' })
    if ($jsAssets.Count -lt 1 -or $cssAssets.Count -lt 1) { throw 'Bundle final não referencia JavaScript e CSS na rota /react-assets/.' }
    foreach ($assetUrl in @($jsAssets + $cssAssets)) {
        $fileName = Split-Path (($assetUrl -split '\?')[0]) -Leaf
        $assetPath = Get-CheckedTarget $ProjectRoot ("app\static\react-comparativo\assets\$fileName")
        if (!(Test-Path -LiteralPath $assetPath -PathType Leaf)) { throw "Asset referenciado ausente: $assetPath" }
    }

    Write-Host ''
    Write-Host 'React Experience 3.2.0 compilada e validada.' -ForegroundColor Green
    Write-Host 'Abra http://127.0.0.1:8000/react. A entrada estável / não foi alterada.' -ForegroundColor Green
    Write-Host "Snapshot de rollback: $backupRoot" -ForegroundColor Gray
}
catch {
    if ($locationPushed) { Pop-Location; $locationPushed = $false }
    Write-Host ''
    Write-Host "Falha na atualização: $($_.Exception.Message)" -ForegroundColor Red
    if ($backupCreated) {
        foreach ($relative in $manifest) {
            $destination = Get-CheckedTarget $ProjectRoot $relative
            $backup = Join-Path $backupCode $relative
            if (Test-Path -LiteralPath $backup) {
                if ((Get-Item -LiteralPath $backup).PSIsContainer) {
                    if (Test-Path -LiteralPath $destination) {
                        $resolved = (Resolve-Path -LiteralPath $destination).Path
                        $allowed = Get-CheckedTarget $ProjectRoot 'frontend-react\src'
                        if (!$resolved.Equals($allowed, [System.StringComparison]::OrdinalIgnoreCase)) {
                            throw "Rollback recusou remover caminho fora do snapshot React: $resolved"
                        }
                        Remove-Item -LiteralPath $resolved -Recurse -Force
                    }
                    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
                    Copy-Item -LiteralPath $backup -Destination $destination -Recurse -Force
                } else {
                    New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
                    Copy-Item -LiteralPath $backup -Destination $destination -Force
                }
            } elseif (!$existed[$relative] -and (Test-Path -LiteralPath $destination)) {
                $resolved = (Resolve-Path -LiteralPath $destination).Path
                $checked = Get-CheckedTarget $ProjectRoot $relative
                if (!$resolved.Equals($checked, [System.StringComparison]::OrdinalIgnoreCase)) {
                    throw "Rollback recusou remover arquivo inesperado: $resolved"
                }
                if ((Get-Item -LiteralPath $resolved).PSIsContainer) {
                    Remove-Item -LiteralPath $resolved -Recurse -Force
                } else {
                    Remove-Item -LiteralPath $resolved -Force
                }
            }
        }
        if (Test-Path -LiteralPath $bundlePath) { Remove-Item -LiteralPath $bundlePath -Recurse -Force }
        if ($hadBundle -and (Test-Path -LiteralPath (Join-Path $backupRoot 'react-comparativo'))) {
            Copy-Item -LiteralPath (Join-Path $backupRoot 'react-comparativo') -Destination $bundlePath -Recurse -Force
        }
        Write-Host "Código e bundle anteriores restaurados. Snapshot preservado: $backupRoot" -ForegroundColor Yellow
    }
    throw
}
