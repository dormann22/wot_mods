import csv, os, sys, tempfile, unittest, wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import elemzo

R = elemzo.RATE


def noise(seconds, seed, amp=0.3):
    return np.random.default_rng(seed).normal(0, amp, int(seconds * R)).astype(np.float32)


def save(path, data):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((np.clip(data, -1, 1) * 32767).astype('<i2').tobytes())


class MatchTest(unittest.TestCase):
    def test_finds_known_sound_in_noise(self):
        t = noise(1, 1)
        rec = noise(5, 2, 0.1)
        rec[2 * R:3 * R] += 0.5 * t
        pos, score = elemzo.match(rec, t)
        self.assertAlmostEqual(pos / R, 2.0, places=2)
        self.assertGreater(score, 0.6)

    def test_absent_sound_scores_low(self):
        self.assertLess(elemzo.match(noise(5, 3), noise(1, 4))[1], elemzo.MIN_SCORE)

    def test_silence_and_too_short_recording_do_not_crash(self):
        self.assertEqual(elemzo.match(np.zeros(5 * R, np.float32), noise(1, 1))[1], 0.0)
        self.assertEqual(elemzo.match(noise(0.5, 1), noise(1, 1))[1], 0.0)


class AnalyzeTest(unittest.TestCase):
    def test_event_grouping_and_statuses(self):
        d = tempfile.mkdtemp()
        sounds = {1: noise(1, 11), 2: noise(1, 12), 3: noise(1, 13)}
        rec = np.zeros(30 * R, np.float32)
        rec[5 * R:6 * R] = sounds[2] * 0.8
        save(os.path.join(d, '1000.000.wav'), rec)
        log = [(1004.9, 'vo_a', 'vo_jelolt'), (1004.95, 'vo_a', 'getSound2D'),
               (1020.0, 'vo_a', 'getSound2D'), (2000.0, 'vo_a', 'getSound2D'), (1001.0, 'ui_click', 'playSound2D')]
        calls = elemzo.group_calls(log, {'vo_a': {1, 2}})
        self.assertEqual([c[0] for c in calls], [1004.9, 1020.0, 2000.0])
        hits = elemzo.analyze(calls, {'vo_a': {1, 2}}, sounds, elemzo.load_recordings(d))
        self.assertEqual([(h['id'], h['allapot']) for h in hits],
                         [(2, 'biztos'), (hits[1]['id'], 'nincs_talalat'), ('', 'nincs_felvetel')])


if __name__ == '__main__':
    unittest.main()
