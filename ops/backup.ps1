param(
    [string]$OutputDirectory = ".\backups"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$file = Join-Path $OutputDirectory "cliche-control-$stamp.dump"

# Captura o fluxo binário diretamente para evitar conversão de encoding no PowerShell 5.1.
$process = New-Object System.Diagnostics.Process
$process.StartInfo = New-Object System.Diagnostics.ProcessStartInfo
$process.StartInfo.FileName = (Get-Command docker -ErrorAction Stop).Source
$process.StartInfo.Arguments = 'compose exec -T db sh -c "pg_dump -Fc -U $POSTGRES_USER $POSTGRES_DB"'
$process.StartInfo.UseShellExecute = $false
$process.StartInfo.RedirectStandardOutput = $true
$process.StartInfo.RedirectStandardError = $false
if (-not $process.Start()) { throw "Não foi possível iniciar o Docker Compose." }
$fileStream = [System.IO.File]::Create($file)
try { $process.StandardOutput.BaseStream.CopyTo($fileStream) }
finally { $fileStream.Dispose() }
$process.WaitForExit()
if ($process.ExitCode -ne 0) {
    Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    throw "Backup PostgreSQL falhou (código $($process.ExitCode))."
}
Write-Host "Backup criado: $file" -ForegroundColor Green
