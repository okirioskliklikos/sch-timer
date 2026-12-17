# Build a standalone School Timer installer.
# powershell -ExecutionPolicy Bypass -File tools\build_release.ps1 [-Version 0.1.0] [-Iscc C:\path\ISCC.exe]
param(
    [string]$Version = '',
    [string]$Iscc = ''
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
    $python = Join-Path $root '.venv\Scripts\python.exe'
    if (-not (Test-Path $python)) { $python = 'python' }
    $arguments = @('tools\build_release.py')
    if ($Version) { $arguments += @('--version', $Version) }
    if ($Iscc) { $arguments += @('--iscc', $Iscc) }
    & $python @arguments
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
