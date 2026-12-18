param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectRoot
)

$ErrorActionPreference = 'Stop'
$SourceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if (!(Test-Path -LiteralPath $ProjectRoot -PathType Container)) { throw "Raiz do projeto não encontrada: $ProjectRoot" }
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$SourceRoot = (Resolve-Path -LiteralPath $SourceRoot).Path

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
$currentVersion = (Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8).Trim()
if ($currentVersion -ne '4.8.2') { throw "A experiência React 2.0 exige a base 4.8.2. Versão identificada: $currentVersion. Nenhum arquivo foi alterado." }

$manifest = @(
    'frontend-react\src',
    'frontend-react\index.html',
    'frontend-react\package.json',
    'frontend-react\package-lock.json',
    'frontend-react\vite.config.js',
    'frontend-react\vitest.config.js',
    'frontend-react\tsconfig.json',
    'BUILD_REACT_COMPARATIVO.ps1',
    'UPGRADE_REACT_EXPERIENCE_2_0.ps1',
    'INSTRUCOES-REACT-COMPARATIVO.txt',
    'INSTRUCOES-ATUALIZACAO-4.8.2.txt',
    'README.md',
    'CHANGELOG.md',
    'PROGRESSO_AGENT.md',
    'docs\REACT_EXPERIENCE_2_0.md',
    'docs\AUDITORIA_TECNICA_REACT_2_0.md',
    'docs\REACT_COMPARATIVO.md'
)

foreach ($relative in $manifest) {
    $source = Get-CheckedTarget $SourceRoot $relative
    if (!(Test-Path -LiteralPath $source)) { throw "Pacote React 2.0 incompleto. Arquivo ausente: $relative" }
    [void](Get-CheckedTarget $ProjectRoot $relative)
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$backupRoot = Get-CheckedTarget $ProjectRoot ("backups\pre-react-experience-2.0-$stamp")
if (Test-Path -LiteralPath $backupRoot) { throw "Snapshot já existe: $backupRoot" }
$backupCode = Join-Path $backupRoot 'code'
New-Item -ItemType Directory -Path $backupCode -Force | Out-Null
$existed = @{}

$bundlePath = Get-CheckedTarget $ProjectRoot 'app\static\react-comparativo'
$hadBundle = Test-Path -LiteralPath $bundlePath -PathType Container
if ($hadBundle) { Copy-Item -LiteralPath $bundlePath -Destination (Join-Path $backupRoot 'react-comparativo') -Recurse -Force }

foreach ($relative in $manifest) {
    $destination = Get-CheckedTarget $ProjectRoot $relative
    $existed[$relative] = Test-Path -LiteralPath $destination
    if (Test-Path -LiteralPath $destination) {
        $backup = Join-Path $backupCode $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $backup) -Force | Out-Null
        Copy-Item -LiteralPath $destination -Destination $backup -Recurse -Force
    }
}

Write-Host 'Clichê Control: atualizando somente a interface paralela /react.' -ForegroundColor Cyan
Write-Host 'A SPA em /, FastAPI, banco, .env, fontes oficiais e demais assets não serão substituídos.' -ForegroundColor Yellow
Write-Host "Snapshot de código e bundle: $backupRoot" -ForegroundColor Yellow

try {
    foreach ($relative in $manifest) {
        $source = Get-CheckedTarget $SourceRoot $relative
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

    $builder = Get-CheckedTarget $ProjectRoot 'BUILD_REACT_COMPARATIVO.ps1'
    & $builder -ProjectRoot $ProjectRoot
    if ($LASTEXITCODE -ne 0) { throw 'O build React 2.0 retornou um código de erro.' }
    $index = Get-CheckedTarget $ProjectRoot 'app\static\react-comparativo\index.html'
    if (!(Test-Path -LiteralPath $index -PathType Leaf)) { throw 'Build concluído sem index.html na rota comparativa.' }
    $indexText = Get-Content -LiteralPath $index -Raw -Encoding UTF8
    if ($indexText -notmatch '/react-assets/assets/[^" ]+\.js' -or $indexText -notmatch '/react-assets/assets/[^" ]+\.css') {
        throw 'Build não referencia os bundles JavaScript e CSS esperados.'
    }

    Write-Host 'React Experience 2.0 instalada na rota /react e validada.' -ForegroundColor Green
    Write-Host 'A interface principal / permanece na SPA vanilla; nenhuma migração de banco foi executada.' -ForegroundColor Gray
    Write-Host "Rollback disponível em: $backupRoot" -ForegroundColor Gray
} catch {
    Write-Host 'A validação falhou. Restaurando os arquivos do pacote anterior.' -ForegroundColor Red
    foreach ($relative in $manifest) {
        $destination = Get-CheckedTarget $ProjectRoot $relative
        $backup = Join-Path $backupCode $relative
        if (Test-Path -LiteralPath $backup) {
            if ((Get-Item -LiteralPath $backup).PSIsContainer) {
                if (Test-Path -LiteralPath $destination) {
                    $resolvedDestination = (Resolve-Path -LiteralPath $destination).Path
                    $allowedSourceRoot = Get-CheckedTarget $ProjectRoot 'frontend-react\src'
                    $allowedPrefix = $allowedSourceRoot.TrimEnd('\') + '\'
                    if ($resolvedDestination.Equals($allowedSourceRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
                        Remove-Item -LiteralPath $resolvedDestination -Recurse -Force
                    } else {
                        throw "Rollback recusou remover caminho fora do snapshot React: $resolvedDestination"
                    }
                }
                New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
                Copy-Item -LiteralPath $backup -Destination $destination -Recurse -Force
            } else {
                New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force | Out-Null
                Copy-Item -LiteralPath $backup -Destination $destination -Force
            }
        } elseif (!$existed[$relative] -and (Test-Path -LiteralPath $destination)) {
            $resolvedNewPath = (Resolve-Path -LiteralPath $destination).Path
            $checkedNewPath = Get-CheckedTarget $ProjectRoot $relative
            if (!$resolvedNewPath.Equals($checkedNewPath, [System.StringComparison]::OrdinalIgnoreCase)) { throw "Rollback recusou remover arquivo inesperado: $resolvedNewPath" }
            if ((Get-Item -LiteralPath $resolvedNewPath).PSIsContainer) {
                Remove-Item -LiteralPath $resolvedNewPath -Recurse -Force
            } else {
                Remove-Item -LiteralPath $resolvedNewPath -Force
            }
        }
    }
    if ($hadBundle -and (Test-Path -LiteralPath (Join-Path $backupRoot 'react-comparativo'))) {
        if (Test-Path -LiteralPath $bundlePath) {
            $resolvedBundle = (Resolve-Path -LiteralPath $bundlePath).Path
            $allowedBundle = Get-CheckedTarget $ProjectRoot 'app\static\react-comparativo'
            if (!$resolvedBundle.Equals($allowedBundle, [System.StringComparison]::OrdinalIgnoreCase)) { throw "Rollback recusou restaurar bundle fora da rota React: $resolvedBundle" }
            Remove-Item -LiteralPath $resolvedBundle -Recurse -Force
        }
        Copy-Item -LiteralPath (Join-Path $backupRoot 'react-comparativo') -Destination $bundlePath -Recurse -Force
    }
    Write-Host "Código e bundle anteriores restaurados. Snapshot preservado: $backupRoot" -ForegroundColor Yellow
    throw
}
