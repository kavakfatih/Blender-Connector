# K03 Windows PowerShell 5.1+ headless validation only. No install or tunnel.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$BlenderExe)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$blender = (Get-Command $BlenderExe -CommandType Application -ErrorAction Stop).Source
$manifest = Get-Content -LiteralPath (Join-Path $root 'manifest.json') -Raw | ConvertFrom-Json
$expected = @('BlenderConnectorK03Test.exe','Test-K03Package.ps1','K03_PACKAGE.md',
    '04_Blender_Addon/blender_connector/__init__.py','04_Blender_Addon/blender_connector/bridge.py',
    '04_Blender_Addon/blender_connector/snapshot.py','04_Blender_Addon/blender_connector/pilot_host.py',
    '04_Blender_Addon/blender_connector/write_gate.py','04_Blender_Addon/blender_connector/write_http.py',
    '04_Blender_Addon/blender_connector/write_transport.py','04_Blender_Addon/blender_connector/k02_host.py',
    '05_Tests/k02_blender_smoke.py','05_Tests/k03_blender_stdio_smoke.py')
$rootItem = Get-Item -LiteralPath $root -Force
if ($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point refused.' }
$manifestFile = Get-Item -LiteralPath (Join-Path $root 'manifest.json') -Force
if ($manifestFile.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point refused.' }
if ($manifest.version -cne '0.0.13-k03-test' -or $manifest.mode -cne 'headless-test-only' -or
    $manifest.source_commit -cnotmatch '^[0-9a-f]{40}$' -or
    @($manifest.files.PSObject.Properties.Name).Count -ne $expected.Count) { throw 'Invalid manifest.' }
$items = @(Get-ChildItem -LiteralPath $root -Recurse -Force)
foreach ($item in $items) {
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point refused.' }
    $rel = $item.FullName.Substring($root.Length+1).Replace('\','/')
    if (-not $item.PSIsContainer -and $rel -cne 'manifest.json' -and $expected -cnotcontains $rel) {
        throw 'Unexpected package file.'
    }
}
foreach ($rel in $expected) {
    $entry = $manifest.files.PSObject.Properties[$rel]
    $path = Join-Path $root $rel
    if ($null -eq $entry -or $entry.Name -cne $rel -or $entry.Value -cnotmatch '^[0-9a-f]{64}$' -or
        -not (Test-Path -LiteralPath $path -PathType Leaf) -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -cne $entry.Value) {
        throw 'Package hash mismatch.'
    }
}
$keys = @('CONTROL_PLANE_API_KEY','OPENAI_API_KEY','BLENDER_CONNECTOR_PAIRING',
    'BLENDER_CONNECTOR_K00_WRITE','BLENDER_CONNECTOR_K01_PLAN','BLENDER_CONNECTOR_K01_PAIRING',
    'BLENDER_CONNECTOR_TUNNEL_REINIT','BC_K03_TEST_PAIRING','BC_TEST_K03_EXE')
foreach ($key in $keys) {
    if (Test-Path "Env:$key") { throw 'Use a fresh PowerShell session without connector or runtime credentials.' }
}
$version = & $blender --version
if ($LASTEXITCODE -ne 0 -or $version[0] -notmatch '^Blender (4\.5\.0|5\.3\.1)(\s|$)') { throw 'Unsupported test version.' }
$env:BC_TEST_K03_EXE = Join-Path $root 'BlenderConnectorK03Test.exe'
try {
    foreach ($script in @('k02_blender_smoke.py','k03_blender_stdio_smoke.py')) {
        & $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $root "05_Tests/$script")
        if ($LASTEXITCODE -ne 0) { throw "Headless validation failed (exit $LASTEXITCODE)." }
    }
    Write-Host "K03_EXTRACTED_PACKAGE_OK $($manifest.source_commit)"
} finally {
    Remove-Item Env:BC_TEST_K03_EXE -ErrorAction SilentlyContinue
}
