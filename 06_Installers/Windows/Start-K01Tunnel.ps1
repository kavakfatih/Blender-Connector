# BC-TEST-013: Windows PowerShell 5.1; plan-only. No install/autostart.
$ErrorActionPreference = 'Stop'
$client = 'C:\BlenderConnector\TunnelClient\tunnel-client.exe'
$adapter = Join-Path $PSScriptRoot 'BlenderConnectorK01.exe'
if (-not (Test-Path -LiteralPath $client -PathType Leaf) -or -not (Test-Path -LiteralPath $adapter -PathType Leaf)) {
    throw 'Tunnel Client or adapter is missing.'
}
# Restrict the pilot path to a simple command token (no shell quoting).
$command = $adapter.Replace('\','/')
if ($command -cnotmatch '^[A-Za-z]:/[A-Za-z0-9_./-]+\.exe$') {
    throw 'Extract the pilot to C:\BlenderConnector\K01TunnelR2 (no spaces).'
}
if (Test-Path Env:CONTROL_PLANE_API_KEY) { throw 'Use a fresh PowerShell session.' }
foreach ($name in @('BLENDER_CONNECTOR_PAIRING','BLENDER_CONNECTOR_K00_WRITE','BLENDER_CONNECTOR_K01_PLAN','BLENDER_CONNECTOR_K01_PAIRING')) {
    if (Test-Path "Env:$name") { throw 'Use a fresh PowerShell session.' }
}
if (Test-Path Env:BLENDER_CONNECTOR_TUNNEL_REINIT) { throw 'Use a fresh PowerShell session.' }
$tunnelId = Read-Host 'Existing Tunnel ID'
if ($tunnelId -cnotmatch '^tunnel_(?:[a-z0-9]{4}_)?[a-z0-9]{32}$') {
    throw 'Invalid tunnel ID.'
}
function Read-LocalSecret([string]$Prompt) {
    $secret = Read-Host $Prompt -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        $secret.Dispose()
    }
}
Write-Host 'K01 permits synthetic cylinder plans only. Plan name, dimensions, and opaque session/scene IDs go to ChatGPT. No geometry.'
if ((Read-Host 'Confirm by typing K01-PLAN') -cne 'K01-PLAN') {
    Write-Host 'Cancelled. No tunnel started.'
    return
}
try {
    $env:CONTROL_PLANE_API_KEY = Read-LocalSecret 'Restricted Runtime API Key'
    if ([string]::IsNullOrWhiteSpace($env:CONTROL_PLANE_API_KEY)) { throw 'Missing runtime key.' }
    Write-Host 'In dedicated factory Blender: start empty K01 pilot, then Copy temporary local pairing. Paste promptly.'
    $env:BLENDER_CONNECTOR_K01_PAIRING = Read-LocalSecret 'Paste local pairing JSON (hidden)'
    # Check the exact pairing format before contacting the control plane.
    try {
        $p = $env:BLENDER_CONNECTOR_K01_PAIRING | ConvertFrom-Json -ErrorAction Stop
        $names = @($p.PSObject.Properties.Name)
        if ($names.Count -ne 3 -or $names -cnotcontains 'protocol' -or $p.protocol -cne 'bc-write-v2' -or $names -cnotcontains 'endpoint' -or $names -cnotcontains 'token' -or
            $p.endpoint -isnot [string] -or $p.token -isnot [string] -or
            $p.endpoint -cnotmatch '^127\.0\.0\.1:([1-9][0-9]{0,4})$' -or
            [int]($p.endpoint.Split(':')[-1]) -gt 65535 -or
            $p.token -cnotmatch '^[A-Za-z0-9_-]{43}$') { throw 'Invalid pairing.' }
    } catch { throw 'Invalid local pairing. Copy it again in Blender; do not share it in chat.' }
    finally { Remove-Variable p,names -ErrorAction SilentlyContinue }
    try { Set-Clipboard -Value '' -ErrorAction Stop } catch { Write-Warning 'Clipboard could not be cleared. Clear it manually; also clear Windows clipboard history.' }
    Write-Host 'Starting foreground tunnel. Ctrl+C stops the test. Stop and revoke K01 in Blender before stopping the tunnel. Clear clipboard history.'
    $env:BLENDER_CONNECTOR_K01_PLAN = '1'
    $env:BLENDER_CONNECTOR_TUNNEL_REINIT = '1'
    & $client run --control-plane.tunnel-id $tunnelId --mcp.command $command --mcp.stdio-failure-policy=exit --health.listen-addr 127.0.0.1:8080
    if ($LASTEXITCODE -ne 0) { throw 'Tunnel Client exited with an error.' }
} finally {
    Remove-Item Env:BLENDER_CONNECTOR_TUNNEL_REINIT -ErrorAction SilentlyContinue
    Remove-Item Env:BLENDER_CONNECTOR_K01_PLAN -ErrorAction SilentlyContinue
    Remove-Item Env:BLENDER_CONNECTOR_K01_PAIRING -ErrorAction SilentlyContinue
    Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
}
