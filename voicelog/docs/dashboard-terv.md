# Dashboard – rövid terv (jóváhagyva: A mód)

## Cél
Látni, melyik saját hang hányszor szólt: összesítve, kategóriánként, meccsenként (tankkal), és meccsen belül kategóriánként.

## Döntések
- **Mód A:** saját ablak. `dashboard.py` helyi szervert indít (csak 127.0.0.1), az Edge `--app` módban rajzolja. Nincs letöltés.
  - Elvetett: B (statikus HTML, nincs frissítés/lejátszás), C (tkinter fül, nem modern).
- **Kategória = esemény** (a felhasználó választása). Magyar csoportnevek eseménynév-minta alapján (`adat.category`).
- **Meccs és tank:** a replay fájlok fejlécéből (kezdés, pálya, tank); vége = a replay fájl ideje.
  Tanknév a játék `*_vehicles.mo` fájljaiból, tankkép a `gui-part*.pkg`-ből. Csak olvasunk.
- Replay nélküli lejátszások: „Replay nélkül” csoport.
- Bizonytalan találat külön jelölve, nem számít a biztosak közé (saját döntés).
- Elemzés gyorsítótár: `adatok/elemzes_cache.json`; „nincs felvétel” eredményt nem tárol; bank változásakor törlődik (saját döntés).
- Az ablak bezárása után a szerver ~3 percen belül leáll (szívverés a lapról).

## Nézetek
- **Összesítő:** statisztika kártyák; csoportosítás kategória szerint vagy összes hang; „még nem szólt” szűrő; lejátszás gomb.
- **Meccsek:** kártyák (dátum, pálya, tank képpel, hangok száma), kereső; kinyitva időrend vagy kategória.
