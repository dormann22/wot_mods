# -*- coding: utf-8 -*-
"""World of Tanks mod: logs sound events to mods/voicelog/events.csv.

Only observes. Every original call runs unchanged; logging errors are swallowed.
"""
import datetime
import functools
import os
import time

LOG_DIR = os.path.join('mods', 'voicelog')
LOG_FILE = os.path.join(LOG_DIR, 'events.csv')

_state = {'file': None, 'ready': False}


def _log(name, kind):
    try:
        f = _state['file']
        if f is None:
            return
        now = time.time()
        if isinstance(name, unicode):
            name = name.encode('utf-8')
        f.write('%.3f;%s;%s;%s\n' % (
            now, datetime.datetime.fromtimestamp(now).strftime('%Y-%m-%d %H:%M:%S'),
            str(name).replace(';', ',').replace('\n', ' '), kind))
        f.flush()
    except Exception:
        pass


def _wrap(owner, attr, argIndex):
    original = getattr(owner, attr, None) if owner is not None else None
    if original is None:
        _log(attr, 'hook_hiany')
        return

    @functools.wraps(original, assigned=())
    def hooked(*args, **kwargs):
        if len(args) > argIndex:
            _log(args[argIndex], attr)
        return original(*args, **kwargs)

    setattr(owner, attr, hooked)
    _log(attr, 'hook_ok')


def _hookNotifications():
    from gui import IngameSoundNotifications as module
    cls = module.IngameSoundNotifications
    original = cls.__init__

    def hookedInit(self, *args, **kwargs):
        original(self, *args, **kwargs)
        try:
            def onPlay(name):
                _log(name, 'vo_start')
                try:
                    info = self._IngameSoundNotifications__events.get(name) or {}
                    for key in ('event', 'infEvent'):
                        if info.get(key):
                            _log(info[key], 'vo_jelolt')
                except Exception:
                    pass

            self.onPlayEvent += onPlay
        except Exception:
            _log('onPlayEvent', 'hook_hiany')

    cls.__init__ = hookedInit
    _log('IngameSoundNotifications', 'hook_ok')


def init():
    if _state['ready']:
        return
    _state['ready'] = True
    try:
        if not os.path.isdir(LOG_DIR):
            os.makedirs(LOG_DIR)
        new = not os.path.isfile(LOG_FILE)
        _state['file'] = open(LOG_FILE, 'a')
        if new:
            _state['file'].write('unix_ido;ido;esemeny;hivas\n')
        print('[voicelog] log: %s' % os.path.abspath(LOG_FILE))
    except Exception as e:
        print('[voicelog] cannot open log: %r' % e)
        return
    try:
        import SoundGroups
        cls = SoundGroups.SoundGroups
    except Exception:
        cls = None
    # method name, index of the event name (0 is self)
    for attr, index in (('getSound2D', 1), ('getSound3D', 2), ('playSound2D', 1), ('playSoundPos', 1),
                        ('WWgetSound', 1), ('WWgetSoundPos', 1)):
        _wrap(cls, attr, index)
    try:
        import WWISE
    except Exception:
        WWISE = None
    for attr in ('WW_eventGlobal', 'WW_eventGlobalPos'):
        _wrap(WWISE, attr, 0)
    try:
        _hookNotifications()
    except Exception:
        _log('IngameSoundNotifications', 'hook_hiany')


def fini():
    f, _state['file'] = _state['file'], None
    if f is not None:
        f.close()
