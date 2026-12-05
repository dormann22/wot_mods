# WoT voice line követés

Naplózza, melyik saját (modolt) legénységi hang szólt a játékban, és hányszor.
Részek: naplózó mod, csak-játékhang felvevő, elemző, a hangok elnevezése (WoT hangok) és a dashboard.

## Első beállítás új gépen
A `tools\` mappa nincs a gitben (nagy). Így készül el újra, a `voicelog` mappában:

```powershell
py -3.12 -m venv tools\venv
tools\venv\Scripts\python.exe -m pip install numpy scipy soundcard faster-whisper nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
tools\venv\Scripts\python.exe -c "from faster_whisper import download_model; download_model('large-v3', output_dir='tools/models/large-v3')"
```

- Python 2.7.18 (python.org, msi) kibontva ide: `tools\py27` (`msiexec /a <msi> /qn TARGETDIR=...`).
- vgmstream Windows zip kibontva ide: `tools\vgmstream`.
- Utána: `tools\venv\Scripts\python.exe extract.py`, majd a mod fordítása (`mod\mod_voicelog.py` → `build\mod_voicelog.pyc`) és `telepit.ps1`.

## Telepítés (egyszer, bezárt játéknál)
```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\Progik\wot_mods\voicelog\telepit.ps1"
```

## Első próba: edzőszoba
1. Hangbeállítás a játékban: legénység hangja hangos. Zene, effektek, motor, környezet: lehetőleg 0.
   Minél több a többi játékhang, annál több a `talan` és a kimaradt találat.
2. Discord mehet közben: a felvevő **csak a játék hangját** veszi fel.
   A játék beépített hangcsevegése viszont a felvételbe kerül, azt kapcsold ki.
3. A felvevő magától fut a háttérben (lásd lent). Nem kell indítani.
4. Indítsd a játékot. Menj edzőszobába, lőj, sérülj.
5. Zárd be a játékot. A felvétel ekkor lezárul.
6. Elemzés:

```powershell
& "$HOME\Progik\wot_mods\voicelog\tools\venv\Scripts\python.exe" "$HOME\Progik\wot_mods\voicelog\elemzo.py"
```

## Automatikus felvétel
A felvevő a Windows-bejelentkezéskor rejtve elindul. Amíg fut a WoT, felvesz.
Hogy mit csinált, azt a `felvevo.log` mutatja.
Egy óra játék kb. 115 MB a `felvetel\` mappában. Magától semmi nem törlődik.

Kikapcsolás (a `-Ki` nélkül visszakapcsolás):

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\Progik\wot_mods\voicelog\autostart.ps1" -Ki
```

## Amit ellenőrizz
- Van-e `C:\Games\World_of_Tanks_EU\mods\voicelog\events.csv`.
- A fájl elején `hook_ok` sorok vannak-e. A `hook_hiany` sort küldd el nekem.
- Csata után vannak-e `vo_start`, `getSound2D` és `vo_` sorok.
- A `talalatok.csv` pár sorát hallgasd vissza. Egyezik-e a `wav\<id>.wav` hanggal.

Ha valami nem jó, küldd el az `events.csv` fájlt és a `game.log` `voicelog` sorát.

## Később: replay
Ugyanígy, 1× sebességgel. A felvevő a lejátszás közben fusson.
A replayt ne pörgesd és ne állítsd meg: az elemző a valós időt nézi.

## WoT hangok program
Az asztalon a **WoT hangok** parancsikon indítja.
- Dupla kattintás vagy szóköz: lejátszás. Ha a hangnak nincs neve, a gép felismeri és beírja.
- A mezőben átírhatod. Enter: mentés és következő.
- Amit beírtál, azt a gép nem írja felül. Az `Újra felismer` gomb viszont lecseréli.
- `honnan`: `gép` = még nem javítottad, `kézi` = te írtad.
- Minden azonnal a `nevek.csv` fájlba kerül. Az előző állapot: `nevek.csv.bak`.
- A felismerés a gépeden fut. A videókártyát használja, ezért játék közben inkább ne futtasd.

## WoT dashboard
Az asztalon a **WoT dashboard** parancsikon nyitja meg, saját ablakban.
- **Összesítő:** melyik hang hányszor szólt. Kategória (esemény) szerint vagy az összes hang egyben. Szűrők: szólt, még nem szólt, bizonytalan.
- **Meccsek:** minden meccs a tankkal, a pályával és az idővel. Kinyitva kategóriánként vagy időrendben.
- Megnyitáskor feldolgozza az új meccseket. Nyitott ablaknál a `Frissítés` gomb.
- A meccs és a tank a replayből jön: a replay mentés maradjon bekapcsolva, a replayeket ne töröld.
- Az ablak bezárása után a háttérprogram pár percen belül magától leáll.
- Hiba esetén: `dashboard.log`.

## Fájlok
| Fájl | Mi |
|---|---|
| `app.py` | a WoT hangok program |
| `nevek.csv` | a hangok nevei |
| `hallgato.html` | régi, böngészős hallgató. Helyette a programot használd |
| `lista.csv` | hang azonosító, hossz, események |
| `jelentes.csv` | hangonként: `szolt`, `talan`, `meg_nem` |
| `talalatok.csv` | minden lejátszás időponttal és pontszámmal |
| `mentes\` | a mod mappák mentése telepítés előtt |

A jelentés minden eddigi felvételt és naplót együtt számol. Ne töröld a `felvetel\` mappát, amíg gyűjtesz.

## Eltávolítás
```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\Progik\wot_mods\voicelog\telepit.ps1" -Eltavolit
```

## Játékfrissítés után
Új verzió mappa lesz. A hang modot és a naplózót is át kell tenni:
`telepit.ps1 -Verzio <új verzió>`.
