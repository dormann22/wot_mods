# Voice line követés – megvalósítási terv

Spec: `docs/wot-voicelog-terv.md`

## Fájlok
- `tools/` – letöltött eszközök (Python 2.7 kibontva, vgmstream, venv).
- `bnk.py` – bank olvasó: `parse(path)`, `event_sounds(bank) -> {event_id: set(wem_id)}`, `fnv(name)`.
- `extract.py` – `wav/<id>.wav`, `lista.csv` (id, hossz_s, esemenyek), `hallgato.html`.
- `mod/mod_voicelog.py` – játék mod (Python 2.7). Napló: `mods/voicelog/events.csv`, oszlopok: `unix_ido,ido,esemeny,hivas`.
- `felvevo.py` – `felvetel/<unix_start>.wav` darabok.
- `elemzo.py` – `match(rec, rate, template) -> (poz, pontszam)`; kimenet `jelentes.csv`.
- `telepit.ps1` – mentés, majd a `.pyc` másolása.
- `tests/` – unittest.

## Feladatok
1. Eszközök letöltése.
2. `bnk.py` + teszt (320 hang, 43 hangos esemény) → `extract.py`.
3. Hook pontok ellenőrzése a játék `.pyc` fájljaiban.
4. Mod + teszt Python 2.7 alatt, ál-játékmodulokkal → fordítás.
5. Elemző: előbb teszt (ismert hang zajban megtalálva; csend → nincs találat), aztán kód. Felvevő: rövid próbafelvétel.
6. Mentés, telepítés, `README.md`.

## Szabályok
- A játékban csak `res_mods\2.4.2.1` és `mods` alá írunk.
- A mod hibája soha nem jut el a játékig.
- A napló hívásai: `vo_start` (értesítés), `playSound2D`, `playSoundPos`, `WW_eventGlobal`, `WW_eventGlobalPos`.
