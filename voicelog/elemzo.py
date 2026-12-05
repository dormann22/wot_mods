"""Matches the game log with the recording. Output: jelentes.csv, talalatok.csv."""
import collections, csv, glob, os, sys, wave
from math import gcd

import numpy as np
from scipy.signal import fftconvolve, resample_poly

import bnk

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = r'C:\Games\World_of_Tanks_EU\mods\voicelog\events.csv'
RATE = 16000
MIN_SCORE = 0.30      # below this: not found
MIN_MARGIN = 1.2      # best / second best, below this: uncertain
BEFORE, AFTER = 1.5, 4.0  # search window around the log time (seconds)
SAME_CALL = 1.5       # rows of one event closer than this are one playback
MAX_TEMPLATE = 6      # seconds of each sound used for matching


def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        ch, rate = w.getnchannels(), w.getframerate()
    if ch > 1:
        data = data[:len(data) // ch * ch].reshape(-1, ch).mean(axis=1)
    if rate != RATE:
        g = gcd(rate, RATE)
        data = resample_poly(data, RATE // g, rate // g).astype(np.float32)
    return data


def match(rec, template):
    """-> (start sample in rec, normalised correlation 0..1)"""
    # first difference flattens the spectrum, so low engine rumble matters less
    r = np.diff(rec.astype(np.float64))
    t = np.diff(template[:MAX_TEMPLATE * RATE].astype(np.float64))
    n = len(t)
    if n == 0 or len(r) < n or not np.any(t):
        return 0, 0.0
    corr = fftconvolve(r, t[::-1], mode='valid')
    energy = np.cumsum(np.concatenate(([0.0], r * r)))
    local = energy[n:] - energy[:-n]
    floor = max(local.max() * 1e-4, 1e-9)
    score = np.abs(corr) / np.sqrt(np.maximum(local, floor) * np.dot(t, t))
    best = int(np.argmax(score))
    return best, float(min(score[best], 1.0))


class Recording:
    """16 kHz mono wav read slice by slice."""

    def __init__(self, path):
        with wave.open(path) as w:
            self.simple = w.getframerate() == RATE and w.getnchannels() == 1
        self.data = (np.memmap(path, '<i2', 'r', offset=44, shape=((os.path.getsize(path) - 44) // 2,))
                     if self.simple and os.path.getsize(path) > 45 else read_wav(path))

    def __len__(self):
        return len(self.data)

    def __getitem__(self, part):
        piece = self.data[part]
        return piece.astype(np.float32) / 32768 if piece.dtype.kind == 'i' else piece


def load_recordings(folder):
    """-> [(unix start, samples)]; the file name is the start time."""
    out = []
    for path in glob.glob(os.path.join(folder, '*.wav')):
        out.append((float(os.path.basename(path)[:-4]), Recording(path)))
    return sorted(out, key=lambda x: x[0])


def read_log(path):
    rows = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            p = line.rstrip('\n').split(';')
            try:
                rows.append((float(p[0]), p[2], p[3]))
            except (ValueError, IndexError):
                continue  # header or half-written line
    return rows


def group_calls(rows, events):
    """Keeps rows of bank events and merges the several hooks of one playback."""
    last, calls = {}, []
    for t, name, kind in sorted(rows):
        key = name.lower()
        if key not in events or kind.startswith('hook'):
            continue
        if key not in last or t - last[key] > SAME_CALL:
            calls.append((t, key))
        last[key] = t
    return calls


def analyze(calls, events, sounds, recordings):
    hits = []
    for t, name in calls:
        hit = {'unix': t, 'esemeny': name, 'id': '', 'pont': 0.0, 'allapot': 'nincs_felvetel'}
        hits.append(hit)
        for start, data in recordings:
            if not start <= t <= start + len(data) / RATE:
                continue
            first = max(0, int((t - BEFORE - start) * RATE))
            scores = []
            for wid in events[name]:
                # the window must hold the whole template, starting up to AFTER later
                n = min(len(sounds[wid]), MAX_TEMPLATE * RATE)
                window = data[first:int((t + AFTER - start) * RATE) + n]
                scores.append((match(window, sounds[wid])[1], wid))
            scores.sort(reverse=True)
            if not scores:
                break
            best, wid = scores[0]
            second = scores[1][0] if len(scores) > 1 else 0.0
            state = ('nincs_talalat' if best < MIN_SCORE else
                     'bizonytalan' if second and best / second < MIN_MARGIN else 'biztos')
            hit.update(id=wid, pont=round(best, 3), allapot=state)
            break
    return hits


def read_names():
    path = os.path.join(HERE, 'nevek.csv')
    if not os.path.isfile(path):
        return {}
    with open(path, encoding='utf-8-sig') as f:
        return {int(r['id']): r['nev'] for r in csv.DictReader(f, delimiter=';')}


def write_csv(name, header, rows):
    with open(os.path.join(HERE, name), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(header)
        w.writerows(rows)


def main(log=LOG, recdir=os.path.join(HERE, 'felvetel')):
    import extract
    if not os.path.isfile(log):
        sys.exit('Nincs naplo: %s (betoltodott a mod?)' % log)
    bank = bnk.parse(extract.BANK)
    ids = bnk.event_sounds(bank)
    with open(os.path.join(HERE, 'lista.csv'), encoding='utf-8-sig') as f:
        listed = list(csv.DictReader(f, delimiter=';'))
    names = {bnk.fnv(e): e for r in listed for e in r['esemenyek'].split() if not e.startswith('id_')}
    rows = read_log(log)
    # resolve every logged name by hash, so events without a known name work too
    events = {}
    for _, name, _ in rows:
        h = bnk.fnv(name)
        if ids.get(h):
            events[name.lower()] = ids[h]
    calls = group_calls(rows, events)
    sounds = {wid: read_wav(os.path.join(HERE, 'wav', '%d.wav' % wid)) for wid in bank['wem']}
    hits = analyze(calls, events, sounds, load_recordings(recdir))

    own = read_names()
    sure = collections.Counter(h['id'] for h in hits if h['allapot'] == 'biztos')
    unsure = collections.Counter(h['id'] for h in hits if h['allapot'] == 'bizonytalan')
    report = []
    for r in listed:
        wid = int(r['id'])
        state = 'szolt' if sure[wid] else 'talan' if unsure[wid] else 'meg_nem'
        report.append([wid, own.get(wid, ''), state, sure[wid], unsure[wid], r['esemenyek']])
    write_csv('jelentes.csv', ['id', 'nev', 'allapot', 'biztos_db', 'bizonytalan_db', 'esemenyek'], report)
    write_csv('talalatok.csv', ['unix_ido', 'esemeny', 'id', 'nev', 'pont', 'allapot'],
              [[h['unix'], h['esemeny'], h['id'], own.get(h['id'], ''), h['pont'], h['allapot']] for h in hits])

    print('Esemenyek a naploban (esemeny: hanyszor):')
    for name, n in collections.Counter(c[1] for c in calls).most_common():
        print('  %s: %d' % (name, n))
    states = collections.Counter(r[2] for r in report)
    print('Hangok: szolt %d, talan %d, meg nem %d (osszesen %d)'
          % (states['szolt'], states['talan'], states['meg_nem'], len(report)))
    print('Lejatszasok:', dict(collections.Counter(h['allapot'] for h in hits)))
    silent = sorted(names[h] for h in names if not ids.get(h))
    if silent:
        print('Esemenyek hang nelkul a modban:', ', '.join(silent))


if __name__ == '__main__':
    main(*sys.argv[1:3])
