"""Unpacks the mod bank: wav/<id>.wav, lista.csv, hallgato.html."""
import csv, glob, io, json, os, re, subprocess, sys, wave, zipfile

import bnk

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Games\World_of_Tanks_EU'
VERSION = '2.4.2.1'
BANK = os.path.join(GAME, 'res_mods', VERSION, 'audioww', 'voiceover.bnk')
VGM = os.path.join(HERE, 'tools', 'vgmstream', 'vgmstream-cli.exe')


def event_names(wanted):
    """Finds event names by hashing every identifier in the game's data."""
    names = {}
    for pkg in glob.glob(os.path.join(GAME, 'res', 'packages', '*.pkg')):
        if re.search('vehicles|_hd|shared|particles|gui-|audioww', os.path.basename(pkg)):
            continue
        with zipfile.ZipFile(pkg) as z:
            for entry in z.namelist():
                if not entry.endswith(('.xml', '.pyc', '.def', '.json')):
                    continue
                for m in re.findall(rb'[A-Za-z][A-Za-z0-9_]{3,90}', z.read(entry)):
                    s = m.decode().lower()
                    for c in (s, 'vo_' + s):
                        h = bnk.fnv(c)
                        if h in wanted:
                            names.setdefault(h, c)
    # the notification configs (also in the gui packages) hold the real names;
    # in the packed XML a type byte can stick to the front of a value
    for pkg in glob.glob(os.path.join(GAME, 'res', 'packages', '*.pkg')):
        if re.search('vehicles|_hd|shared|particles|audioww', os.path.basename(pkg)):
            continue
        with zipfile.ZipFile(pkg) as z:
            for entry in z.namelist():
                if entry.endswith('sound_notifications.xml'):
                    for m in re.findall(rb'vo_[A-Za-z0-9_]{3,90}', z.read(entry)):
                        s = m.decode().lower()
                        # the next field's type byte may stick to the end too
                        for c in (s, s[:-1]):
                            if bnk.fnv(c) in wanted:
                                names.setdefault(bnk.fnv(c), c)
    return names


PAGE = """<!doctype html><meta charset="utf-8"><title>Voice line hallgató</title>
<style>body{font:14px sans-serif;margin:20px}td,th{border-bottom:1px solid #ccc;padding:4px;vertical-align:top}
input{width:20em}small{color:#555}</style>
<h1>Voice line hallgató</h1>
<p>Írd be a neveket. A böngésző megjegyzi. A végén: <button id="save">nevek.csv mentése</button>
A letöltött fájlt tedd a wot-voicelog mappába.</p>
<table id="t"><tr><th>#</th><th>azonosító</th><th>hang</th><th>név / szöveg</th><th>események</th></tr></table>
<script>
const rows = __ROWS__, t = document.getElementById('t');
rows.forEach((r, i) => {
  const tr = t.insertRow();
  tr.insertCell().textContent = i + 1;
  tr.insertCell().textContent = r.id;
  const a = document.createElement('audio'); a.controls = true; a.preload = 'none'; a.src = 'wav/' + r.id + '.wav';
  tr.insertCell().append(a);
  const inp = document.createElement('input'); inp.value = localStorage['wot_' + r.id] || ''; r.input = inp;
  inp.oninput = () => localStorage['wot_' + r.id] = inp.value;
  tr.insertCell().append(inp);
  const s = document.createElement('small'); s.textContent = r.ev; tr.insertCell().append(s);
});
document.getElementById('save').onclick = () => {
  const csv = 'id;nev\\n' + rows.map(r => r.id + ';' + r.input.value.replace(/[;\\n]/g, ' ')).join('\\n');
  const l = document.createElement('a');
  l.href = URL.createObjectURL(new Blob(['\\ufeff' + csv], {type: 'text/csv'}));
  l.download = 'nevek.csv'; l.click();
};
</script>"""


def main():
    bank = bnk.parse(BANK)
    events = bnk.event_sounds(bank)
    names = event_names(set(events))
    wavdir = os.path.join(HERE, 'wav')
    os.makedirs(wavdir, exist_ok=True)
    rows = []
    for wid, data in sorted(bank['wem'].items()):
        wem = os.path.join(wavdir, '%d.wem' % wid)
        wav = os.path.join(wavdir, '%d.wav' % wid)
        with open(wem, 'wb') as f:
            f.write(data)
        subprocess.run([VGM, '-i', '-o', wav, wem], check=True, stdout=subprocess.DEVNULL)
        os.remove(wem)
        with wave.open(wav) as w:
            length = w.getnframes() / w.getframerate()
        ev = sorted(names.get(e, 'id_%d' % e) for e, s in events.items() if wid in s)
        rows.append({'id': wid, 'len': round(length, 2), 'ev': ' '.join(ev)})
    rows.sort(key=lambda r: (r['ev'], r['id']))
    with open(os.path.join(HERE, 'lista.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['id', 'hossz_s', 'esemenyek'])
        w.writerows([r['id'], r['len'], r['ev']] for r in rows)
    with open(os.path.join(HERE, 'hallgato.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE.replace('__ROWS__', json.dumps(rows)))
    lengths = [r['len'] for r in rows]
    print('hang: %d, legrovidebb %.2f s, leghosszabb %.2f s, ismeretlen nevu esemeny: %d'
          % (len(rows), min(lengths), max(lengths), len(set(events) - set(names))))


if __name__ == '__main__':
    main()
