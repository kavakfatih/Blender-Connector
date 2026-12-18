# BC-TEST-014 candidate. Explicit local opt-in only. No install/autostart.
$ErrorActionPreference = 'Stop'
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne [Threading.ApartmentState]::STA) { throw 'Use Windows PowerShell -STA.' }
& (Join-Path $PSScriptRoot 'Verify-K04Package.ps1')
$client = 'C:\BlenderConnector\TunnelClient\tunnel-client.exe'
$adapter = Join-Path $PSScriptRoot 'BlenderConnectorK04Candidate.exe'
if (-not (Test-Path -LiteralPath $client -PathType Leaf) -or -not (Test-Path -LiteralPath $adapter -PathType Leaf)) {
    throw 'Tunnel Client or adapter is missing.'
}
# Restrict the pilot path to a simple command token (no shell quoting).
$command = $adapter.Replace('\','/')
if ($command -cnotmatch '^[A-Za-z]:/[A-Za-z0-9_./-]+\.exe$') {
    throw 'Extract the pilot to C:\BlenderConnector\K04CandidateR2 (no spaces).'
}
if (Test-Path Env:CONTROL_PLANE_API_KEY) { throw 'Use a fresh PowerShell session.' }
foreach ($name in @('CONTROL_PLANE_API_KEY','OPENAI_API_KEY','BLENDER_CONNECTOR_PAIRING','BLENDER_CONNECTOR_K00_WRITE','BLENDER_CONNECTOR_K01_PLAN','BLENDER_CONNECTOR_K01_PAIRING','BC_K03_TEST_PAIRING','BLENDER_CONNECTOR_K04_PAIRING','BLENDER_CONNECTOR_K04_APPLY','BLENDER_CONNECTOR_TUNNEL_REINIT','BC_TEST_K04_EXE')) {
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
Write-Host 'K04 permits one locally approved synthetic cylinder. Plan name, dimensions, opaque IDs and measured result go to ChatGPT. No production file or general execution.'
if ((Read-Host 'Confirm by typing K04-SYNTHETIC') -cne 'K04-SYNTHETIC') {
    Write-Host 'Cancelled. No tunnel started.'
    return
}
try {
    $env:CONTROL_PLANE_API_KEY = Read-LocalSecret 'Restricted Runtime API Key'
    if ([string]::IsNullOrWhiteSpace($env:CONTROL_PLANE_API_KEY)) { throw 'Missing runtime key.' }
    Write-Host 'In dedicated factory Blender: start empty K04 pilot, then Copy temporary local pairing. Paste promptly.'
    $env:BLENDER_CONNECTOR_K04_PAIRING = Read-LocalSecret 'Paste local pairing JSON (hidden)'
    # Check the exact pairing format before contacting the control plane.
    try {
        $p = $env:BLENDER_CONNECTOR_K04_PAIRING | ConvertFrom-Json -ErrorAction Stop
        $names = @($p.PSObject.Properties.Name)
        if ($names.Count -ne 3 -or $names -cnotcontains 'protocol' -or $p.protocol -cne 'bc-write-v4' -or $names -cnotcontains 'endpoint' -or $names -cnotcontains 'token' -or
            $p.endpoint -isnot [string] -or $p.token -isnot [string] -or
            $p.endpoint -cnotmatch '^127\.0\.0\.1:([1-9][0-9]{0,4})$' -or
            [int]($p.endpoint.Split(':')[-1]) -gt 65535 -or
            $p.token -cnotmatch '^[A-Za-z0-9_-]{43}$') { throw 'Invalid pairing.' }
    } catch { throw 'Invalid local pairing. Copy it again in Blender; do not share it in chat.' }
    finally { Remove-Variable p,names -ErrorAction SilentlyContinue }
    & (Join-Path $PSScriptRoot 'Clear-K04Clipboard.ps1')
    Write-Host 'Starting foreground tunnel. Ctrl+C stops the test. Stop and revoke K04 in Blender before stopping the tunnel. Clear clipboard history.'
    $env:BLENDER_CONNECTOR_K04_APPLY = '1'
    $env:BLENDER_CONNECTOR_TUNNEL_REINIT = '1'
    & $client run --control-plane.tunnel-id $tunnelId --mcp.command $command --mcp.stdio-failure-policy=exit --health.listen-addr 127.0.0.1:8080
    if ($LASTEXITCODE -ne 0) { throw 'Tunnel Client exited with an error.' }
} finally {
    Remove-Item Env:BLENDER_CONNECTOR_TUNNEL_REINIT -ErrorAction SilentlyContinue
    Remove-Item Env:BLENDER_CONNECTOR_K04_APPLY -ErrorAction SilentlyContinue
    Remove-Item Env:BLENDER_CONNECTOR_K04_PAIRING -ErrorAction SilentlyContinue
    Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
}
