# Explicit fresh GUI, no auto-start/approval or installation.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$BlenderExe, [switch]$LocalPreview)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'Verify-K04Package.ps1')
foreach ($key in @('CONTROL_PLANE_API_KEY','OPENAI_API_KEY','BLENDER_CONNECTOR_PAIRING','BLENDER_CONNECTOR_K00_WRITE','BLENDER_CONNECTOR_K01_PLAN','BLENDER_CONNECTOR_K01_PAIRING','BC_K03_TEST_PAIRING','BLENDER_CONNECTOR_K04_PAIRING','BLENDER_CONNECTOR_K04_APPLY','BLENDER_CONNECTOR_TUNNEL_REINIT','BC_TEST_K04_EXE')) {
    if (Test-Path "Env:$key") { throw 'Use a fresh PowerShell session without connector or runtime credentials.' }
}
$blender = (Get-Command $BlenderExe -CommandType Application -ErrorAction Stop).Source
$version = & $blender --version
if ($LASTEXITCODE -ne 0 -or $version[0] -notmatch '^Blender (4\.5\.0|5\.3\.1)(\s|$)') { throw 'Unsupported candidate version.' }
$script = if ($LocalPreview) { 'k04_gui_preview.py' } else { 'k04_tunnel_gui.py' }
Write-Host 'Dedicated factory Blender only. No user file will be opened. Start pilot and approve only locally.'
& $blender --factory-startup --gpu-backend opengl --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot "05_Tests/$script")
if ($LASTEXITCODE -ne 0) { throw 'Dedicated Blender GUI exited with an error.' }
