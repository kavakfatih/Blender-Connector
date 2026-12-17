# Windows PowerShell 5.1. Foreground synthetic probe; no Blender pairing or scene access.
$ErrorActionPreference = 'Stop'
$client = 'C:\BlenderConnector\TunnelClient\tunnel-client.exe'
$adapter = Join-Path $PSScriptRoot 'BlenderConnectorK00.exe'
if (-not (Test-Path -LiteralPath $client -PathType Leaf) -or -not (Test-Path -LiteralPath $adapter -PathType Leaf)) {
    throw 'Tunnel Client or K00 probe is missing.'
}
$command = $adapter.Replace('\','/')
if ($command -cnotmatch '^[A-Za-z]:/[A-Za-z0-9_./-]+\.exe$') {
    throw 'Extract K00 to C:\BlenderConnector\K00WriteProbe (no spaces).'
}
foreach ($name in @('CONTROL_PLANE_API_KEY','BLENDER_CONNECTOR_PAIRING','BLENDER_CONNECTOR_TUNNEL_REINIT','BLENDER_CONNECTOR_K00_WRITE')) {
    if (Test-Path "Env:$name") { throw 'Use a fresh PowerShell session without prior pilot variables.' }
}
$tunnelId = Read-Host 'Existing Tunnel ID'
if ($tunnelId -cnotmatch '^tunnel_(?:[a-z0-9]{4}_)?[a-z0-9]{32}$') { throw 'Invalid tunnel ID.' }
Write-Host 'K00 permits only a temporary process-memory counter increment. No Blender, pairing or project data.'
if ((Read-Host 'Type K00-WRITE to authorize this synthetic probe') -cne 'K00-WRITE') {
    Write-Host 'Cancelled. No tunnel started.'
    return
}
try {
    $secret = Read-Host 'Restricted Runtime API Key' -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try { $env:CONTROL_PLANE_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        $secret.Dispose()
    }
    if ([string]::IsNullOrWhiteSpace($env:CONTROL_PLANE_API_KEY)) { throw 'Missing runtime key.' }
    try { Set-Clipboard -Value '' -ErrorAction Stop } catch { Write-Warning 'Clear clipboard manually.' }
    $env:BLENDER_CONNECTOR_K00_WRITE = '1'
    $env:BLENDER_CONNECTOR_TUNNEL_REINIT = '1'
    Write-Host 'Starting K00 only. Ctrl+C stops the tunnel and discards counter state.'
    & $client run --control-plane.tunnel-id $tunnelId --mcp.command $command --mcp.stdio-failure-policy=exit --health.listen-addr 127.0.0.1:8080
    if ($LASTEXITCODE -ne 0) { throw 'Tunnel Client exited with an error.' }
} finally {
    Remove-Item Env:BLENDER_CONNECTOR_K00_WRITE -ErrorAction SilentlyContinue
    Remove-Item Env:BLENDER_CONNECTOR_TUNNEL_REINIT -ErrorAction SilentlyContinue
    Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
}
