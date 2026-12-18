param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
$PackageRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if (!(Test-Path -LiteralPath $ProjectRoot -PathType Container)) {
    throw "Project root not found: $ProjectRoot"
}
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$PackageRoot = (Resolve-Path -LiteralPath $PackageRoot).Path

function Get-CheckedPath([string]$Root, [string]$RelativePath) {
    $target = [System.IO.Path]::GetFullPath((Join-Path $Root $RelativePath))
    $prefix = $Root.TrimEnd([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
    if (!$target.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Path outside approved root: $RelativePath"
    }
    return $target
}

$versionPath = Get-CheckedPath $ProjectRoot 'VERSION.txt'
if (!(Test-Path -LiteralPath $versionPath -PathType Leaf)) { throw 'VERSION.txt not found. Update cancelled.' }
$backendVersion = (Get-Content -LiteralPath $versionPath -Raw -Encoding UTF8).Trim()
if ($backendVersion -ne '4.8.2') {
    throw "Liquid Glass 3.3.0 requires backend 4.8.2. Found $backendVersion. No files changed."
}

$packageJsonPath = Get-CheckedPath $ProjectRoot 'frontend-react\package.json'
if (!(Test-Path -LiteralPath $packageJsonPath -PathType Leaf)) { throw 'frontend-react/package.json not found.' }
$currentReactVersion = (Get-Content -LiteralPath $packageJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json).version
if ($currentReactVersion -ne '2.1.0') {
    throw "Liquid Glass 3.3.0 expects React Experience 2.1.0. Found $currentReactVersion. No files changed."
}

$manifest = @(
    'frontend-react\src\app\App.tsx',
    'frontend-react\src\features\preferences\Appearance.tsx',
    'frontend-react\src\shared\themes.ts',
    'frontend-react\src\main.tsx',
    'frontend-react\src\components\layout\LiquidGlassOptics.tsx',
    'frontend-react\src\styles\liquid-glass-optics.css',
    'README.md',
    'CHANGELOG.md'
)

foreach ($relative in $manifest) {
    $source = Get-CheckedPath $PackageRoot $relative
    if (!(Test-Path -LiteralPath $source -PathType Leaf)) { throw "Liquid Glass package incomplete: $relative" }
    [void](Get-CheckedPath $ProjectRoot $relative)
}

$builder = Get-CheckedPath $ProjectRoot 'BUILD_REACT_COMPARATIVO.ps1'
if (!(Test-Path -LiteralPath $builder -PathType Leaf)) { throw 'BUILD_REACT_COMPARATIVO.ps1 not found.' }

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$backupRoot = Get-CheckedPath $ProjectRoot ("backups\pre-liquid-glass-3.3.0-$stamp")
if (Test-Path -LiteralPath $backupRoot) { throw "Snapshot already exists: $backupRoot" }
$backupCode = Join-Path $backupRoot 'code'
New-Item -ItemType Directory -Path $backupCode -Force | Out-Null
$existed = @{}

$bundlePath = Get-CheckedPath $ProjectRoot 'app\static\react-comparativo'
$hadBundle = Test-Path -LiteralPath $bundlePath -PathType Container
if ($hadBundle) {
    Copy-Item -LiteralPath $bundlePath -Destination (Join-Path $backupRoot 'react-comparativo') -Recurse -Force
}

foreach ($relative in $manifest) {
    $destination = Get-CheckedPath $ProjectRoot $relative
    $existed[$relative] = Test-Path -LiteralPath $destination -PathType Leaf
    if ($existed[$relative]) {
        $backup = Join-Path $backupCode $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $backup) -Force | Out-Null
        Copy-Item -LiteralPath $destination -Destination $backup -Force
    }
}

Write-Host 'Cliche Control: applying Liquid Glass 3.3.0 optical refraction.' -ForegroundColor Cyan
Write-Host 'Changes are limited to React UI/source styles and release notes. Backend, database, .env, uploads and original SPA are excluded.' -ForegroundColor Yellow
Write-Host "Rollback snapshot: $backupRoot" -ForegroundColor Yellow

try {
    foreach ($relative in $manifest) {
        $source = Get-CheckedPath $PackageRoot $relative
        $destination = Get-CheckedPath $ProjectRoot $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
        Copy-Item -LiteralPath $source -Destination $destination -Force
    }

    $frontendRoot = Get-CheckedPath $ProjectRoot 'frontend-react'
    Push-Location $frontendRoot
    try {
        Write-Host 'Running TypeScript check...' -ForegroundColor Cyan
        npm run typecheck
        if ($LASTEXITCODE -ne 0) { throw 'TypeScript check failed.' }

        Write-Host 'Running React tests...' -ForegroundColor Cyan
        npm test -- --run
        if ($LASTEXITCODE -ne 0) { throw 'React tests failed.' }
    } finally {
        Pop-Location
    }

    Write-Host 'Building React production assets...' -ForegroundColor Cyan
    & $builder -ProjectRoot $ProjectRoot
    if ($LASTEXITCODE -ne 0) { throw 'React production build failed.' }

    $outputIndex = Get-CheckedPath $ProjectRoot 'app\static\react-comparativo\index.html'
    if (!(Test-Path -LiteralPath $outputIndex -PathType Leaf)) { throw 'Build did not produce React index.html.' }
    $html = Get-Content -LiteralPath $outputIndex -Raw -Encoding UTF8
    if ($html -notmatch '/react-assets/assets/[^" ]+\.js' -or $html -notmatch '/react-assets/assets/[^" ]+\.css') {
        throw 'Compiled index is missing expected JavaScript/CSS assets.'
    }

    Write-Host ''
    Write-Host 'Liquid Glass 3.3.0 installed and validated.' -ForegroundColor Green
    Write-Host 'React remains at /react. Backend 4.8.2, database and original interface / remain unchanged.' -ForegroundColor Gray
    Write-Host "Rollback snapshot: $backupRoot" -ForegroundColor Gray
} catch {
    Write-Host 'Validation failed. Restoring React source and previous bundle.' -ForegroundColor Red
    foreach ($relative in $manifest) {
        $destination = Get-CheckedPath $ProjectRoot $relative
        $backup = Join-Path $backupCode $relative
        if (Test-Path -LiteralPath $backup -PathType Leaf) {
            New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
            Copy-Item -LiteralPath $backup -Destination $destination -Force
        } elseif (!$existed[$relative] -and (Test-Path -LiteralPath $destination -PathType Leaf)) {
            $resolved = (Resolve-Path -LiteralPath $destination).Path
            $expected = Get-CheckedPath $ProjectRoot $relative
            if (!$resolved.Equals($expected, [System.StringComparison]::OrdinalIgnoreCase)) { throw "Rollback refused unexpected file: $resolved" }
            Remove-Item -LiteralPath $resolved -Force
        }
    }

    if ($hadBundle) {
        $bundleBackup = Join-Path $backupRoot 'react-comparativo'
        if (Test-Path -LiteralPath $bundleBackup -PathType Container) {
            if (Test-Path -LiteralPath $bundlePath) {
                $resolvedBundle = (Resolve-Path -LiteralPath $bundlePath).Path
                $expectedBundle = Get-CheckedPath $ProjectRoot 'app\static\react-comparativo'
                if (!$resolvedBundle.Equals($expectedBundle, [System.StringComparison]::OrdinalIgnoreCase)) { throw "Rollback refused unexpected bundle path: $resolvedBundle" }
                Remove-Item -LiteralPath $resolvedBundle -Recurse -Force
            }
            Copy-Item -LiteralPath $bundleBackup -Destination $bundlePath -Recurse -Force
        }
    } elseif (Test-Path -LiteralPath $bundlePath) {
        $resolvedBundle = (Resolve-Path -LiteralPath $bundlePath).Path
        $expectedBundle = Get-CheckedPath $ProjectRoot 'app\static\react-comparativo'
        if ($resolvedBundle.Equals($expectedBundle, [System.StringComparison]::OrdinalIgnoreCase)) {
            Remove-Item -LiteralPath $resolvedBundle -Recurse -Force
        }
    }

    Write-Host "Previous source and bundle restored. Snapshot preserved at: $backupRoot" -ForegroundColor Yellow
    throw
}
