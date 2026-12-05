"""Records only the game's audio to felvetel/<unix start>.wav, whenever the game runs.

Discord and other programs are not recorded.
"""
import array, ctypes, os, sys, time, traceback, wave

import procloop

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_EXE = 'WorldOfTanks.exe'
RATE = procloop.RATE
MAX_GAP = 0.4  # seconds without data that get filled with silence


def record(pid, folder, running):
    """Records process `pid` while running() is true. -> loudest sample 0..1"""
    capture = procloop.ProcessCapture(pid)
    out, start, frames, peak = None, 0.0, 0, 0
    try:
        while running():
            data = capture.read()
            now = time.time()
            n = len(data) // 4
            if out is None:
                if not n:
                    continue
                start = now - n / RATE
                out = wave.open(os.path.join(folder, '%.3f.wav' % start), 'wb')
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(RATE)
            # keep file position equal to wall clock time
            gap = int((now - start) * RATE) - frames - n
            if gap > MAX_GAP * RATE:
                out.writeframes(bytes(gap * 2))
                frames += gap
            if n:
                stereo = array.array('h', data)
                mono = array.array('h', ((a + b) // 2 for a, b in zip(stereo[::2], stereo[1::2])))
                peak = max(peak, max(mono), -min(mono))
                out.writeframes(mono.tobytes())
                frames += n
    finally:
        if out:
            out.close()
        capture.close()
    return peak / 32768


def say(text):
    """Console and felvevo.log (in the background there is no console)."""
    line = '%s %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), text)
    print(line)
    with open(os.path.join(HERE, 'felvevo.log'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def already_running():
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.CreateMutexW(None, False, 'wot-voicelog-felvevo')
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def main():
    if already_running():
        print('A felvevo mar fut a hatterben.')
        return
    folder = os.path.join(HERE, 'felvetel')
    os.makedirs(folder, exist_ok=True)
    say('Varok a jatekra. Csak a jatek hangja kerul felvetelre.')
    try:
        while True:
            pid = procloop.find_process(GAME_EXE)
            if pid is None:
                time.sleep(2)
                continue
            say('Jatek megtalalva, felvetel indul.')
            checked = [time.time(), True]

            def running():
                if time.time() - checked[0] > 2:
                    checked[:] = time.time(), procloop.find_process(GAME_EXE) == pid
                return checked[1]

            try:
                peak = record(pid, folder, running)
                say('Felvetel vege. Legnagyobb jelszint: %.3f %s'
                    % (peak, '(CSEND volt!)' if peak < 0.001 else ''))
            except Exception:
                say('Hiba a felvetelben:\n' + traceback.format_exc())
                time.sleep(10)
    except KeyboardInterrupt:
        say('Leallitva.')


if __name__ == '__main__':
    sys.exit(main())
