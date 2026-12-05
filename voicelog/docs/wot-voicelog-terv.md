# WoT voice line követés – terv

## Cél
Mind a 320 saját hangfájlról tudni: szólt-e már, és hányszor.

## Nem cél
- A játék fájljait és a hang modot nem módosítjuk.
- Nem kell élő kijelzés a játékban.

## Amit tudunk
- Játék: `C:\Games\World_of_Tanks_EU`, 2.4.2.1.
- Mod: `res_mods\2.4.2.1\audioww\voiceover.bnk`. 320 hang, Wwise Vorbis, a bankon belül.
- A hangok meglévő események alatt vannak. A napló egyedül nem mutatja a változatot.
- A legénység hangjai az `IngameSoundNotifications` modulon mennek át. A lejátszást valószínűleg egy visual script indítja. Ezért a `WW_eventGlobal` hook egyedül kevés lehet.

## Megoldási módok
| Mód | Előny | Hátrány |
|---|---|---|
| **A. Saját felvevő + napló (ezt javaslom)** | Egy óra, automatikus időegyeztetés | Python csomagok kellenek |
| B. OBS felvétel + napló | Ismert program | Kézi indítás, az időt egyeztetni kell |
| C. Csak felvétel, napló nélkül | Nincs játék mod | Mind a 320 között keres, sok a tévedés |

Nincs olyan mód, amely a játékból kiolvasná a kiválasztott változatot. Python oldalról ilyen hívást nem találtam.

## Részek
1. **Játék mod** `mod_voicelog.pyc`, helye: `res_mods\2.4.2.1\scripts\client\gui\mods\`.
   - Hook: `IngameSoundNotifications` (sorból indítás, `onNotificationBegins`), `SoundGroups.playSound2D`, `playSoundPos`, és a `WWISE.WW_eventGlobal`, `WW_eventGlobalPos`.
   - Minden hook védett. Hiba esetén a játék megy tovább.
   - Induláskor beírja, melyik hook sikerült.
   - Napló: `C:\Games\World_of_Tanks_EU\mods\voicelog\events.csv` (idő, esemény, hívás típusa).
2. **Lista**: a bankból készül (hang azonosító, mely események alatt van).
3. **Felvevő**: a rendszerhangot menti, időbélyeggel.
4. **Elemző**: a napló minden `vo_` eseménye után csak annak az eseménynek a hangjait keresi a felvételben. Kimenet: `jelentes.csv`
   - szólt-e, hányszor, még nem szólt,
   - a bizonytalan találatok külön, időponttal, hogy meghallgasd.

## Mi kell hozzá (csak az engedélyeddel töltöm le)
- Python 2.7 (python.org): a mod lefordításához.
- vgmstream (GitHub): a 320 hang WAV-ra bontásához.
- pip csomagok: `numpy`, `scipy`, `soundcard`.

## Biztonság
- Telepítés előtt mentés a `res_mods\2.4.2.1` és `mods\2.4.2.1` mappáról.
- Csak a mod mappákba írunk. Eltávolítás: a mod fájl és a `voicelog` mappa törlése.
- A scriptek helye: `Dokumentumok\wot-voicelog`.

## Tesztelés
1. Először **edzőszoba**: indul-e a mod, jön-e sor a naplóba.
2. Utána **replay**, 1× sebességgel. Ugyanazt újra lehet játszani.
3. Teszt alatt: a legénység hangja hangos, minden más hang és zene 0. Discord és böngésző csendben. Így pontosabb a találat.

## Amit neked kell ellenőrizni
- Betöltődik-e a mod (`game.log`, `voicelog` sor).
- Megjelennek-e a `vo_` események a naplóban.
- Néhány találatot füllel összevetni.

## Korlátok
- A találat nem lesz 100%. Nagyon rövid vagy egymáshoz hasonló hangoknál lehet hiba.
- 12 esemény neve még ismeretlen.
- Játékfrissítés után a modot át kell tenni az új verzió mappájába.
