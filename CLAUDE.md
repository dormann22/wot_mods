# wot_mods

Saját World of Tanks (EU) kliens modok egy baráti társaságnak.

## A lényeg
- Van egy saját **voice modunk**: a legénységi hangokat **magyar, ikonikus hangfelvételekre** cseréltük.
- Ebben a repóban a hozzá készülő **kiegészítők** vannak. Minden mod külön mappában, saját README-vel.
- **Hárman használjuk:** Attila, Peti és Ármin. Ezen a gépen Ármin dolgozik Claude-dal.
- Ami ide készül, annak mindhárom gépen működnie kell. Ne égess be egy gépre jellemző elérési utat.
  A játékmappa gépenként más lehet (Ármin: `C:\Games\World_of_Tanks_EU`, más gépen pl. Steam: `D:\SteamLibrary\steamapps\common\World of Tanks\eu`).

## Mappák
| Mappa | Mi |
|---|---|
| `special_voices_disabler/` | Kikapcsolja a speciális legénységi hangokat (Chuck Norris stb.), hogy a mi hangjaink szóljanak. |
| `voicelog/` | Naplózza, melyik saját hang szólt, hányszor. Felvevő, elemző, hangelnevező (WoT hangok) és dashboard. Csak Ármin gépén van beállítva. |

## A voice mod
- Egyetlen bankfájl: `res_mods\<játékverzió>\audioww\voiceover.bnk` (2.4.2.1-nél 320 hang, Wwise Vorbis).
- A hangok a játék **meglévő eseményei** (`vo_...`) alatt vannak, új esemény nincs. Egy eseményhez több hang tartozik, a játék véletlenül választ.
- A bank nincs ebben a repóban.

## Kommunikáció
- Magyarul írj, rövid mondatokkal, egyszerű szavakkal.
- Ha valami nem egyértelmű (verzió, elérési út, mod neve), kérdezz, mielőtt építesz.
- Mondd meg, mit kell a játékban kipróbálni, mert Claude a játékot nem tudja futtatni.

## Szabályok
- A játék saját fájljait **soha** ne módosítsd. Csak a `res_mods\<verzió>` és `mods\<verzió>` mappákba írunk.
- Változtatás előtt mentsd el az érintett mod mappát.
- A kliens **Python 2.7**-es bytecode-ot tölt be: a játékba kerülő kód Python 2.7-es legyen, 2.7-tel fordítva.
- A játék betölti: `res_mods\<verzió>\scripts\client\gui\mods\mod_*.pyc` és `mods\<verzió>\*.wotmod`.
- Függvénynevet ne feltételezz. Nézd meg a játék `res\packages\scripts.pkg` fájljában és a `python.log`/`game.log`-ban.
- A Fair Play szabály az előnyt adó modokat tiltja. Ami ide készül, csak hangot, kinézetet vagy statisztikát érintsen.
- Játékfrissítés után minden mod az új verzió mappájába kerül. A voice bankot is át kell tenni.

## Git
- Commit és push csak kérésre. Új munka új ágra.
- A commit és a PR csak a felhasználó nevén megy. **Soha** ne legyen benne `Co-Authored-By: Claude` sor, „Generated with Claude Code” vagy más Claude-hivatkozás.
- Nagy és generált fájl nem kerül gitbe (eszközök, modellek, felvételek, kibontott hangok). Lásd a modok `.gitignore` fájljait.
- A `voicelog/nevek.csv` (a hangok beírt szövege) a gitben van, hogy mindhárman lássátok. A `.bak` mentése nincs.
