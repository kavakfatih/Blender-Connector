# Headless validation only; no tunnel, installation, GUI or user file.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$BlenderExe)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'Verify-K04Package.ps1')
foreach ($key in @('CONTROL_PLANE_API_KEY','OPENAI_API_KEY','BLENDER_CONNECTOR_PAIRING','BLENDER_CONNECTOR_K00_WRITE','BLENDER_CONNECTOR_K01_PLAN','BLENDER_CONNECTOR_K01_PAIRING','BC_K03_TEST_PAIRING','BLENDER_CONNECTOR_K04_PAIRING','BLENDER_CONNECTOR_K04_APPLY','BLENDER_CONNECTOR_TUNNEL_REINIT','BC_TEST_K04_EXE')) {
    if (Test-Path "Env:$key") { throw 'Use a fresh PowerShell session without connector or runtime credentials.' }
}
$blender = (Get-Command $BlenderExe -CommandType Application -ErrorAction Stop).Source
$version = & $blender --version
if ($LASTEXITCODE -ne 0 -or $version[0] -notmatch '^Blender (4\.5\.0|5\.3\.1)(\s|$)') { throw 'Unsupported candidate version.' }
$env:BC_TEST_K04_EXE = Join-Path $PSScriptRoot 'BlenderConnectorK04Candidate.exe'
try {
    foreach ($script in @('k04_lifecycle_smoke.py','k04_stdio_smoke.py')) {
        & $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot "05_Tests/$script")
        if ($LASTEXITCODE -ne 0) { throw "Headless candidate validation failed (exit $LASTEXITCODE)." }
    }
    Write-Host 'K04_EXTRACTED_PACKAGE_OK'
} finally {
    Remove-Item Env:BC_TEST_K04_EXE -ErrorAction SilentlyContinue
}
