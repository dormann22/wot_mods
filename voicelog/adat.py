"""Data for the dashboard: playbacks, matches from replays, tank names. Reads only."""
import csv, gettext, glob, json, os, re, struct, time, zipfile

import bnk
import elemzo

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Games\World_of_Tanks_EU'
REPLAYS = os.path.join(GAME, 'replays')
CACHE = os.path.join(HERE, 'adatok', 'elemzes_cache.json')
MARGIN = 10  # seconds around a replay that still count as that match

CATEGORY_RULES = [
    (r'^vo_start_battle', 'Meccskezdés'),
    (r'^vo_enemy_killed', 'Kilövés'),
    (r'^vo_enemy_fire_started', 'Ellenfél kigyulladt'),
    (r'^vo_enemy_hp_damaged', 'Találat, sebzés'),
    (r'^vo_(enemy_no_hp_damage|armor_not_pierced|armor_ricochet)', 'Nem sebzett'),
    (r'^vo_ally_killed', 'Csapattárs'),
    (r'^vo_(vehicle_destroyed|crew_deactivated)', 'Kilőttek'),
    (r'^vo_(commander|driver|gunner|loader|radioman)_killed', 'Legénység'),
    (r'^vo_fire_', 'Tűz'),
    (r'^vo_target_', 'Célpont'),
    (r'^vo_damage_by_near_explosion', 'Közeli robbanás'),
    (r'_functional', 'Modul megjavult'),
    (r'_(damaged|destroyed)$', 'Modul sérült'),
    (r'^vo_dp_', 'Szakasz'),
]
CATEGORY_ORDER = [c for _, c in CATEGORY_RULES] + ['Egyéb']


def category(event):
    for pattern, name in CATEGORY_RULES:
        if re.search(pattern, event):
            return name
    return 'Egyéb'


def read_replays(folder=REPLAYS, since=0.0):
    """-> matches sorted by start: {start, end, map, tag, file}. Broken files are skipped."""
    out = []
    for path in glob.glob(os.path.join(folder, '*.wotreplay')):
        end = os.path.getmtime(path)
        if end < since:
            continue
        try:
            with open(path, 'rb') as f:
                _, blocks, size = struct.unpack('<III', f.read(12))
                head = json.loads(f.read(size).decode('utf-8'))
            start = time.mktime(time.strptime(head['dateTime'], '%d.%m.%Y %H:%M:%S'))
        except (struct.error, ValueError, KeyError, UnicodeDecodeError):
            continue
        out.append({'start': start, 'end': end, 'map': head.get('mapDisplayName', '?'),
                    'tag': head.get('playerVehicle', ''), 'file': os.path.basename(path)})
    return sorted(out, key=lambda m: m['start'])


def assign(plays, matches):
    """Sets play['meccs'] to the index of the match it happened in, or None."""
    for p in plays:
        p['meccs'] = next((i for i, m in enumerate(matches)
                           if m['start'] - MARGIN <= p['t'] <= m['end'] + MARGIN), None)


_names = {}


def tank_name(tag):
    """'czech-Cz18_TNH_105_1000' -> 'TNH 105/1000' (game texts, else the tag)."""
    nation, _, short = tag.partition('-')
    if nation not in _names:
        path = os.path.join(GAME, 'res', 'text', 'lc_messages', '%s_vehicles.mo' % nation)
        try:
            with open(path, 'rb') as f:
                _names[nation] = gettext.GNUTranslations(f)._catalog
        except OSError:
            _names[nation] = {}
    return _names[nation].get(short) or short.replace('_', ' ') or '?'


_icons = None


def tank_icon(tag):
    """-> png bytes of the tank picture from the game packages, or None."""
    global _icons
    if _icons is None:
        _icons = {}
        for pkg in glob.glob(os.path.join(GAME, 'res', 'packages', 'gui-part*.pkg')):
            with zipfile.ZipFile(pkg) as z:
                for n in z.namelist():
                    if n.startswith('gui/maps/icons/vehicle/') and n.count('/') == 4 and n.endswith('.png'):
                        _icons[n[23:-4]] = pkg
    pkg = _icons.get(tag)
    if not pkg:
        return None
    with zipfile.ZipFile(pkg) as z:
        return z.read('gui/maps/icons/vehicle/%s.png' % tag)


def analyze_cached(calls, events, sounds, recordings, cache, analyze=elemzo.analyze):
    """Analyses only calls not in the cache. 'nincs_felvetel' is not stored (may come later)."""
    key = lambda t, e: '%.3f|%s' % (t, e)
    todo = [c for c in calls if key(*c) not in cache]
    if todo:
        for h in analyze(todo, events, sounds, recordings):
            if h['allapot'] != 'nincs_felvetel':
                cache[key(h['unix'], h['esemeny'])] = {'id': h['id'], 'pont': h['pont'], 'allapot': h['allapot']}
    return [dict(cache.get(key(t, e), {'id': '', 'pont': 0.0, 'allapot': 'nincs_felvetel'}), t=t, esemeny=e)
            for t, e in calls]


def _read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def _load_cache(stamp):
    try:
        with open(CACHE, encoding='utf-8') as f:
            data = json.load(f)
        if data.get('bank') == stamp:
            return data['hits']
    except (OSError, ValueError, KeyError):
        pass
    return {}


def _save_cache(stamp, hits):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'bank': stamp, 'hits': hits}, f)
    os.replace(CACHE + '.tmp', CACHE)


def build(log=elemzo.LOG, recdir=os.path.join(HERE, 'felvetel'), replays=REPLAYS):
    """-> everything the page shows, as plain JSON-able data."""
    import extract
    bank = bnk.parse(extract.BANK)
    ids = bnk.event_sounds(bank)
    stamp = '%d-%d' % (os.path.getsize(extract.BANK), os.path.getmtime(extract.BANK))
    listed = _read_csv(os.path.join(HERE, 'lista.csv'))
    names = {int(r['id']): (r['nev'], r.get('forras') or 'kezi')
             for r in _read_csv(os.path.join(HERE, 'nevek.csv')) if r.get('nev')}

    rows = elemzo.read_log(log) if os.path.isfile(log) else []
    events = {}
    for _, name, _ in rows:
        if ids.get(bnk.fnv(name)):
            events[name.lower()] = ids[bnk.fnv(name)]
    calls = elemzo.group_calls(rows, events)
    sounds = {wid: elemzo.read_wav(os.path.join(HERE, 'wav', '%d.wav' % wid))
              for wid in set().union(*events.values())} if events else {}
    cache = _load_cache(stamp)
    hits = analyze_cached(calls, events, sounds, elemzo.load_recordings(recdir), cache)
    _save_cache(stamp, cache)

    hits = [h for h in hits if not h['esemeny'].startswith('id_')]
    plays = [{'t': h['t'], 'esemeny': h['esemeny'], 'kat': category(h['esemeny']), 'id': h['id'],
              'pont': h['pont'], 'allapot': h['allapot']} for h in hits]
    matches = read_replays(replays, since=(min(p['t'] for p in plays) - 3600) if plays else time.time())
    assign(plays, matches)
    used = sorted({p['meccs'] for p in plays if p['meccs'] is not None})
    renumber = {old: new for new, old in enumerate(used)}
    for p in plays:
        p['meccs'] = renumber.get(p['meccs'])
    match_list = [dict(matches[i], tank=tank_name(matches[i]['tag'])) for i in used]

    sound_list = []
    for r in listed:
        wid = int(r['id'])
        evs = [e for e in r['esemenyek'].split() if not e.startswith('id_')]  # unnamed: the game never calls them
        nev, forras = names.get(wid, ('', ''))
        sound_list.append({'id': wid, 'nev': nev, 'forras': forras, 'hossz': float(r['hossz_s']),
                           'esemenyek': evs, 'kat': sorted({category(e) for e in evs}, key=CATEGORY_ORDER.index)})
    return {'keszult': time.time(), 'kategoriak': CATEGORY_ORDER, 'hangok': sound_list,
            'lejatszasok': plays, 'meccsek': match_list, 'naplo_van': os.path.isfile(log)}
