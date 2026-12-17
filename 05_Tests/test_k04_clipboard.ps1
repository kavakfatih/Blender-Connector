# Windows CI isolated synthetic clipboard only. No user secrets or tunnel.
param([Parameter(Mandatory=$true)][string]$Helper)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne [Threading.ApartmentState]::STA) { throw 'Expected STA' }
try {
    [System.Windows.Forms.Clipboard]::SetText('K04_SYNTHETIC_CLIPBOARD_TEST')
    if (-not [System.Windows.Forms.Clipboard]::ContainsText()) { throw 'Synthetic clipboard not initialized' }
    & $Helper
    $data = [System.Windows.Forms.Clipboard]::GetDataObject()
    if ($null -ne $data -and @($data.GetFormats($false)).Count -ne 0) { throw 'Clipboard still contains data' }
    & $Helper
    Write-Host 'K04_CLIPBOARD_SYNTHETIC_TEST_OK'
} finally {
    [System.Windows.Forms.Clipboard]::Clear()
}
