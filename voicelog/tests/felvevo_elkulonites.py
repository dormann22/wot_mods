# Manual check (plays two quiet tones): only the chosen process must be recorded.
import glob, os, subprocess, sys, tempfile, time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import elemzo, felvevo

PLAY = ('import sys,time,numpy as np,soundcard as sc\n'
        't=np.arange(48000*4)/48000\n'
        'time.sleep(1)\n'
        'sc.default_speaker().play(0.03*np.sin(2*np.pi*float(sys.argv[1])*t),samplerate=48000)\n')

target = subprocess.Popen([sys.executable, '-c', PLAY, '440'])
other = subprocess.Popen([sys.executable, '-c', PLAY, '1500'])
folder = tempfile.mkdtemp()
end = time.time() + 6
felvevo.record(target.pid, folder, lambda: time.time() < end)
target.wait()
other.wait()
data = elemzo.read_wav(glob.glob(os.path.join(folder, '*.wav'))[0])
spectrum = np.abs(np.fft.rfft(data))
hz = np.fft.rfftfreq(len(data), 1 / elemzo.RATE)
wanted = spectrum[(hz > 430) & (hz < 450)].max()
unwanted = spectrum[(hz > 1490) & (hz < 1510)].max()
print('hossz %.1f s, celhang %.1f, masik program %.3f' % (len(data) / elemzo.RATE, wanted, unwanted))
assert wanted > 50 and wanted > 100 * unwanted, 'elkulonites NEM jo'
print('OK')
