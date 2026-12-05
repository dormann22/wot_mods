# Special Voices Disabler

Kikapcsolja a speciális legénységi tagok (Chuck Norris, Arnold Schwarzenegger,
Milla Jovovich, bloggerek, Girls und Panzer, Valkyria stb.) egyedi hangját.
Helyettük a **Beállítások → Hang → Voice messages in battle** pontban
választott normál hang szól (Standard vagy Commander).

Tesztelve: WoT EU kliens **2.4.2.1**.

## Telepítés

Másold a `specialVoicesDisabler_<verzió>.wotmod` fájlt a
`<WoT mappa>\mods\<játékverzió>\` mappába, pl.:

```
D:\SteamLibrary\steamapps\common\World of Tanks\eu\mods\2.4.2.1\
```

Vagy a build szkripttel (lásd lent) egy lépésben.

Ellenőrzés: egy csata után a `<WoT mappa>\python.log`-ban ennek a sornak
kell lennie:

```
[SpecialVoicesDisabler] loaded, 3/3 patches applied
```

## Build

Python **2.7** kell, mert a kliens 2.7-es bytecode-ot tölt be
(Windowsra: python.org, 2.7.18 installer).

```
python2.7 build.py                    # -> dist\specialVoicesDisabler_<verzió>.wotmod
python2.7 build.py --install "D:\SteamLibrary\steamapps\common\World of Tanks\eu"
python2.7 tests\test_patch.py         # füstteszt a játék nélkül
```

A `--install` a `version.xml`-ből olvassa ki a játékverziót, és a mod régi
verzióit törli a célmappából (két azonos id-jű mod ütközne).

## Hogyan működik

A hangválasztás a kliens `gui/game_control/special_sound_ctrl.py`
moduljában van (a `res/packages/scripts.pkg`-ben). Csata elején a
`SpecialSoundCtrl.__setVoiceoverByVehicleOrTankman` ebben a sorrendben
próbálkozik:

| # | Metódus | Mit néz | A mod |
|---|---------|---------|-------|
| 1 | `__setSpecialVoiceByVehicle` | a jármű saját hangja (pl. Valkyria tankok) | kikapcsolja |
| 2 | `__setSpecialVoiceByTankmen` | a parancsnok speciális hangja (címke a `special_voices.xml`-ben, pl. Chuck = `celebrity21SpecialVoice`) | kikapcsolja |
| 3 | `__setSpecialVoiceByCommanderSkinID` | a parancsnok 3D-s kinézetéhez (crew skin) tartozó hang | kikapcsolja |
| 4 | `soundModes.setCurrentNation(...)` | normál nemzeti / standard hang | marad |

Mindhárom metódus `True`-t ad, ha beállított egy speciális hangot, és
`False`-t, ha nem. A hívó kód `False` esetén továbblép a következő
lépésre. A mod ezért egyszerűen olyan függvényekre cseréli őket, amelyek
mindig `False`-t adnak, és az eredeti vezérlés a 4. lépésre jut.

A metódusok privátak (`__név`), ezért a Python name mangling miatt az
osztályon `_SpecialSoundCtrl__név` néven vannak, és ezen a néven kell
felülírni őket. A felülírás az osztályon történik, így a már létező
példányra is hat.

## WoT frissítés után

1. Másold (vagy `--install`-lal tedd) a modot az új `mods\<verzió>\` mappába.
2. Nézd meg a `python.log`-ot. Ha `3/3` helyett kevesebb vagy
   `WARNING ... not found` szerepel, a Wargaming átnevezett valamit.
3. Ilyenkor nézd meg újra a modult:
   ```
   unzip -o "<WoT>\res\packages\scripts.pkg" scripts/client/gui/game_control/special_sound_ctrl.pyc
   pip install uncompyle6
   uncompyle6 scripts/client/gui/game_control/special_sound_ctrl.pyc
   ```
   és igazítsd a neveket a `src/mod_special_voices_disabler.py`
   `_PATCHES` listájában.

## Fájlok

```
special_voices_disabler/
├── meta.xml                          # mod id, verzió (ebből lesz a fájlnév)
├── build.py                          # .pyc fordítás + .wotmod csomagolás + telepítés
├── src/mod_special_voices_disabler.py
└── tests/test_patch.py               # füstteszt kamu SpecialSoundCtrl-lel
```
