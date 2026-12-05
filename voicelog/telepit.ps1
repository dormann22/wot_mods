# Backs up the mod folders, then copies the logger mod. Removal: .\telepit.ps1 -Eltavolit
param([switch]$Eltavolit, [string]$Verzio = '2.4.2.1', [string]$Jatek = 'C:\Games\World_of_Tanks_EU')
$ErrorActionPreference = 'Stop'
if (Get-Process WorldOfTanks -ErrorAction SilentlyContinue) { throw 'Elobb zard be a jatekot.' }
$target = Join-Path $Jatek "res_mods\$Verzio\scripts\client\gui\mods\mod_voicelog.pyc"
if ($Eltavolit) {
    if (Test-Path $target) { Remove-Item $target }
    "Eltavolitva. A naplo megmaradt: $Jatek\mods\voicelog"
    return
}
if (-not (Test-Path (Join-Path $Jatek "res_mods\$Verzio"))) { throw "Nincs ilyen verzio mappa: $Verzio" }
$backup = Join-Path $PSScriptRoot ('mentes\' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
foreach ($dir in "res_mods\$Verzio", "mods\$Verzio") {
    $source = Join-Path $Jatek $dir
    if (Test-Path $source) {
        $dest = Join-Path $backup $dir
        New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
        Copy-Item $source $dest -Recurse
    }
}
New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
Copy-Item (Join-Path $PSScriptRoot 'build\mod_voicelog.pyc') $target
"Mentes: $backup"
"Telepitve: $target"
