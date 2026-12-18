# Clear current Windows clipboard without passing empty text to Set-Clipboard.
# No clipboard contents are emitted. History and sync must be disabled locally.
$ErrorActionPreference = 'Stop'
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne [Threading.ApartmentState]::STA) {
    throw 'Clipboard clearance requires Windows PowerShell -STA.'
}
Add-Type -AssemblyName System.Windows.Forms
for ($attempt = 1; $attempt -le 3; $attempt++) {
    try {
        [System.Windows.Forms.Clipboard]::Clear()
        $data = [System.Windows.Forms.Clipboard]::GetDataObject()
        if ($null -eq $data -or @($data.GetFormats($false)).Count -eq 0) {
            Write-Host 'K04_CLIPBOARD_CLEARED'
            return
        }
    } catch {
        # Clipboard access can be transiently locked. Never print its contents.
    }
    if ($attempt -lt 3) { Start-Sleep -Milliseconds 100 }
}
throw 'Clipboard clearance or empty-state verification failed. Revoke pilot and clear clipboard/history locally.'
