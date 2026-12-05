# -*- coding: utf-8 -*-
"""Special Voices Disabler for World of Tanks (client 2.4.2.x).

Speciális legénységi tagok (Chuck Norris, Arnold, Milla Jovovich, bloggerek,
Girls und Panzer stb.) egyedi hangját kapcsolja ki: helyettük a
Beállítások -> Hang menüben választott normál hang szól.

Hogyan működik:
  A kliens gui/game_control/special_sound_ctrl.py moduljában a SpecialSoundCtrl
  osztály dönti el csata elején, melyik hangcsomag szóljon. Sorrendben:
    1. a jármű saját speciális hangja (pl. Valkyria tankok)   -> kikapcsoljuk
    2. a legénység (parancsnok) speciális hangja              -> kikapcsoljuk
    3. a parancsnok 3D-s kinézetéhez (crew skin) tartozó hang -> kikapcsoljuk
    4. normál nemzeti / standard hang
  Ha az 1-3. lépés "nem talált semmit" eredményt ad, a kód magától
  továbbmegy a 4. lépésre, vagyis az eredeti logika marad, csak három ág kiesik.

  A két metódus privát (dupla aláhúzásos) név, ezért Python name mangling
  miatt az osztályon _SpecialSoundCtrl__<név> néven érhetők el.
"""
import logging

_MOD_ID = 'SpecialVoicesDisabler'
_logger = logging.getLogger(_MOD_ID)


def _log(msg):
    # print a python.log-ba ír, így patch után könnyű ellenőrizni, betöltött-e
    print '[%s] %s' % (_MOD_ID, msg)


def _noSpecialVoiceByVehicle(self, vehicleName, isPlayerVehicle):
    return False


def _noSpecialVoiceByTankmen(self, vehicleType, crewGroups):
    return False


def _noSpecialVoiceByCommanderSkinID(self, isFemale, commanderSkinID):
    return False


_PATCHES = (
    ('_SpecialSoundCtrl__setSpecialVoiceByVehicle', _noSpecialVoiceByVehicle),
    ('_SpecialSoundCtrl__setSpecialVoiceByTankmen', _noSpecialVoiceByTankmen),
    ('_SpecialSoundCtrl__setSpecialVoiceByCommanderSkinID', _noSpecialVoiceByCommanderSkinID),
)


def _apply():
    try:
        from gui.game_control.special_sound_ctrl import SpecialSoundCtrl
    except Exception:
        _logger.exception('special_sound_ctrl not found, mod inactive')
        _log('ERROR: special_sound_ctrl not found, mod inactive')
        return

    applied = 0
    for name, func in _PATCHES:
        # Ha egy WoT frissítés átnevezi a metódust, ne törjünk el csendben:
        # írjuk ki a logba, hogy mit nem találtunk.
        if not hasattr(SpecialSoundCtrl, name):
            _log('WARNING: %s not found (game update?), skipped' % name)
            continue
        setattr(SpecialSoundCtrl, name, func)
        applied += 1

    _log('loaded, %d/%d patches applied' % (applied, len(_PATCHES)))


_apply()
