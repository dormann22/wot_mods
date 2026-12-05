import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bnk

BANK = r'C:\Games\World_of_Tanks_EU\res_mods\2.4.2.1\audioww\voiceover.bnk'


class BankTest(unittest.TestCase):
    def test_fnv_is_case_insensitive_wwise_hash(self):
        self.assertEqual(bnk.fnv(''), 2166136261)
        self.assertEqual(bnk.fnv('VO_Gun_Damaged'), bnk.fnv('vo_gun_damaged'))

    def test_installed_mod_bank(self):
        b = bnk.parse(BANK)
        ev = bnk.event_sounds(b)
        self.assertEqual(len(b['wem']), 320)
        self.assertEqual(len(ev), 57)
        self.assertEqual(len([e for e in ev.values() if e]), 43)
        self.assertEqual(len(ev[bnk.fnv('vo_start_battle')]), 61)
        self.assertEqual(len(ev[bnk.fnv('vo_gun_damaged')]), 16)
        self.assertEqual(set().union(*ev.values()), set(b['wem']))


if __name__ == '__main__':
    unittest.main()
