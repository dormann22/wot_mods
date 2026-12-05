# -*- coding: utf-8 -*-
"""Füstteszt a játék nélkül: python2.7 tests/test_patch.py

Egy kamu gui.game_control.special_sound_ctrl modult épít ugyanazokkal a
privát metódusnevekkel, mint a valódi kliens (2.4.2.1), betölti a modot,
és ellenőrzi, hogy mindhárom "speciális hang" lépés False-t ad.

Ez nem a valódi WoT kódot teszteli, csak azt, hogy a name mangling-es
felülírás működik. Hogy a nevek a játékban is stimmelnek-e, azt a
python.log "3/3 patches applied" sora mutatja meg.
"""
from __future__ import print_function

import imp
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'mod_special_voices_disabler.py')

FAKE_CTRL = '''
class SpecialSoundCtrl(object):
    def __setSpecialVoiceByVehicle(self, vehicleName, isPlayerVehicle):
        return True
    def __setSpecialVoiceByTankmen(self, vehicleType, crewGroups):
        return True
    def __setSpecialVoiceByCommanderSkinID(self, isFemale, commanderSkinID):
        return True
    def results(self):
        return (self.__setSpecialVoiceByVehicle('x', True),
                self.__setSpecialVoiceByTankmen(None, []),
                self.__setSpecialVoiceByCommanderSkinID(False, 1))
'''


def main():
    tmp = tempfile.mkdtemp()
    try:
        pkg = os.path.join(tmp, 'gui', 'game_control')
        os.makedirs(pkg)
        open(os.path.join(tmp, 'gui', '__init__.py'), 'w').close()
        open(os.path.join(pkg, '__init__.py'), 'w').close()
        with open(os.path.join(pkg, 'special_sound_ctrl.py'), 'w') as f:
            f.write(FAKE_CTRL)
        sys.path.insert(0, tmp)

        from gui.game_control.special_sound_ctrl import SpecialSoundCtrl
        assert SpecialSoundCtrl().results() == (True, True, True)

        imp.load_source('mod_special_voices_disabler', SRC)

        got = SpecialSoundCtrl().results()
        assert got == (False, False, False), got
        print('OK: all special voice steps disabled')
    finally:
        shutil.rmtree(tmp)


if __name__ == '__main__':
    main()
