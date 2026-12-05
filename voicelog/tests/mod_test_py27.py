# Run with tools\py27\python.exe. Fake game modules stand in for the real ones.
import io, os, shutil, sys, tempfile, types, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'mod'))
sys.dont_write_bytecode = True


def module(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


class FakeSoundGroups(object):
    def getSound2D(self, event):
        return 'sound:' + event

    def playSound2D(self, event, checkSoundBankName=None):
        return 7


class Event(list):
    def __iadd__(self, f):
        self.append(f)
        return self


class FakeNotifications(object):
    def __init__(self, arenaType):
        self.onPlayEvent = Event()
        self._IngameSoundNotifications__events = {'gun_damaged': {'infEvent': 'vo_gun_damaged'}}


def boom(*a):
    raise ValueError('game error')


wwise = module('WWISE', WW_eventGlobal=lambda name: 5, WW_eventGlobalPos=boom)
groups = module('SoundGroups', SoundGroups=FakeSoundGroups)
gui = module('gui')
notif = module('gui.IngameSoundNotifications', IngameSoundNotifications=FakeNotifications)
gui.IngameSoundNotifications = notif


class ModTest(unittest.TestCase):
    def test_hooks_log_and_pass_through(self):
        tmp = tempfile.mkdtemp()
        old = os.getcwd()
        os.chdir(tmp)
        try:
            import mod_voicelog
            mod_voicelog.init()
            mod_voicelog.init()  # second call must not double-hook
            sg = groups.SoundGroups()
            self.assertEqual(sg.getSound2D('vo_gun_damaged'), 'sound:vo_gun_damaged')
            self.assertEqual(sg.playSound2D('ui_click'), 7)
            self.assertEqual(wwise.WW_eventGlobal('vo_start_battle'), 5)
            self.assertRaises(ValueError, wwise.WW_eventGlobalPos, 'vo_x', None)
            n = notif.IngameSoundNotifications(None)
            for f in n.onPlayEvent:
                f('gun_damaged')
                f('not_in_config')
            mod_voicelog.fini()
            with io.open(os.path.join('mods', 'voicelog', 'events.csv'), encoding='utf-8') as f:
                rows = [l.strip().split(';')[2:] for l in f][1:]
            hooks = [r for r in rows if r[1] == 'hook_ok']
            self.assertEqual(len(hooks), 5)  # getSound2D, playSound2D, 2x WWISE, notifications
            self.assertEqual(sum(1 for r in rows if r[1] == 'hook_hiany'), 4)
            self.assertEqual([r for r in rows if not r[1].startswith('hook')], [
                ['vo_gun_damaged', 'getSound2D'],
                ['ui_click', 'playSound2D'],
                ['vo_start_battle', 'WW_eventGlobal'],
                ['vo_x', 'WW_eventGlobalPos'],
                ['gun_damaged', 'vo_start'],
                ['vo_gun_damaged', 'vo_jelolt'],
                ['not_in_config', 'vo_start']])
        finally:
            os.chdir(old)
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
