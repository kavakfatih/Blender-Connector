# K01 source-only verification. Does not install, open a user .blend, or start a tunnel.
[CmdletBinding()]
param(
    [string]$PythonExe = 'python.exe',
    [string]$BlenderExe = 'blender.exe'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = (Get-Command $PythonExe -CommandType Application -ErrorAction Stop).Source
$blender = (Get-Command $BlenderExe -CommandType Application -ErrorAction Stop).Source

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Verification command failed (exit $LASTEXITCODE)."
    }
}
$keys = @('CONTROL_PLANE_API_KEY','OPENAI_API_KEY','BLENDER_CONNECTOR_PAIRING',
    'BLENDER_CONNECTOR_TUNNEL_REINIT','BLENDER_CONNECTOR_K00_WRITE',
    'BLENDER_CONNECTOR_K01_PLAN','BLENDER_CONNECTOR_K01_PAIRING','BC_TEST_ADAPTER_EXE',
    'BC_TEST_PYTHON','PYTHONDONTWRITEBYTECODE')
$saved = @{}
Push-Location $root
try {
    $sha = & git rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Cannot identify Git commit.' }
    $dirty = & git status --porcelain --untracked-files=all
    if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Use a clean dedicated test checkout.' }
    foreach ($key in $keys) {
        $saved[$key] = [Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$null,'Process')
    }
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $env:BC_TEST_PYTHON = $python
    Write-Host "K01_VERIFY_COMMIT $sha"
    Invoke-Checked -Exe $python -Arguments @('--version')
    Invoke-Checked -Exe $blender -Arguments @('--version')
    Invoke-Checked -Exe $python -Arguments @('-m','unittest','discover','-s','05_Tests','-v')
    foreach ($smoke in @('k01_blender_smoke.py','k01_lifecycle_smoke.py','k01_mcp_smoke.py','k01_event_smoke.py')) {
        Invoke-Checked -Exe $blender -Arguments @('--background','--factory-startup',
            '--disable-autoexec','--python-exit-code','1','--python',"05_Tests/$smoke")
    }
    Write-Host "K01_LOCAL_SOURCE_AND_HEADLESS_OK $sha"
}
finally {
    foreach ($key in $saved.Keys) {
        [Environment]::SetEnvironmentVariable($key,$saved[$key],'Process')
    }
    Pop-Location
}
