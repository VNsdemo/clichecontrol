param(
    [Parameter(Mandatory = $true)]
    [string]$DestinationPath,
    [ValidateSet("daily", "weekly", "pre-migration")]
    [string]$BackupType = "daily"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw "Ambiente local não encontrado. Execute .\INSTALAR_LOCAL.ps1 primeiro." }
if ([string]::IsNullOrWhiteSpace($DestinationPath)) { throw "Informe uma pasta de backup externo, por exemplo E:\Backups\ClicheControl." }
New-Item -ItemType Directory -Force -Path $DestinationPath | Out-Null
& $python .\ops\backup_external.py --destination $DestinationPath --type $BackupType
if ($LASTEXITCODE -ne 0) { throw "Backup externo não foi concluído com sucesso." }
Write-Host "Backup externo validado. Confira o arquivo e o manifesto no destino." -ForegroundColor Green
