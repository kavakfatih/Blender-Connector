# Verify all K04 candidate package files before execution. No external access.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$expected = @(
    'BlenderConnectorK04Candidate.exe',
    'Verify-K04Package.ps1',
    'Test-K04Package.ps1',
    'Start-K04GUI.ps1',
    'Start-K04Tunnel.ps1',
    'Clear-K04Clipboard.ps1',
    'K04_TUNNEL_TEST.md',
    '04_Blender_Addon/blender_connector/__init__.py',
    '04_Blender_Addon/blender_connector/bridge.py',
    '04_Blender_Addon/blender_connector/snapshot.py',
    '04_Blender_Addon/blender_connector/pilot_host.py',
    '04_Blender_Addon/blender_connector/pilot_ui.py',
    '04_Blender_Addon/blender_connector/write_gate.py',
    '04_Blender_Addon/blender_connector/write_http.py',
    '04_Blender_Addon/blender_connector/write_transport.py',
    '04_Blender_Addon/blender_connector/k02_host.py',
    '04_Blender_Addon/blender_connector/k04_host.py',
    '04_Blender_Addon/blender_connector/k04_transport.py',
    '04_Blender_Addon/blender_connector/k04_ui.py',
    '03_MCP_Server/write_client.py',
    '05_Tests/k04_lifecycle_smoke.py',
    '05_Tests/k04_stdio_smoke.py',
    '05_Tests/k04_gui_preview.py',
    '05_Tests/k04_tunnel_gui.py')
$rootItem = Get-Item -LiteralPath $root -Force
if ($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point refused.' }
$manifestFile = Get-Item -LiteralPath (Join-Path $root 'manifest.json') -Force
if ($manifestFile.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point refused.' }
$manifest = Get-Content -LiteralPath $manifestFile.FullName -Raw | ConvertFrom-Json
if ($manifest.version -cne '0.0.14-k04-candidate-r2' -or $manifest.mode -cne 'synthetic-live-acceptance-candidate' -or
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
Write-Host "K04_PACKAGE_FILES_OK $($manifest.source_commit)"
