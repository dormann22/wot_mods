# Starts the recorder hidden at every Windows logon. Turn off: .\autostart.ps1 -Ki
param([switch]$Ki)
$ErrorActionPreference = 'Stop'
$link = Join-Path ([Environment]::GetFolderPath('Startup')) 'wot-voicelog-felvevo.lnk'
$python = Join-Path $PSScriptRoot 'tools\venv\Scripts\pythonw.exe'
$script = Join-Path $PSScriptRoot 'felvevo.py'
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like "*$script*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
if ($Ki) {
    if (Test-Path $link) { Remove-Item $link }
    'Automatikus inditas kikapcsolva, a felvevo leallitva.'
    return
}
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$shortcut.TargetPath = $python
$shortcut.Arguments = "`"$script`""
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Save()
Start-Process $link
"Bekapcsolva: $link"
