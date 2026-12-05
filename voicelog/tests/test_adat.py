import json, os, struct, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import adat


def replay(folder, name, start, end, tank='czech-Cz18_TNH_105_1000', mapname='Oyster Bay'):
    head = json.dumps({'dateTime': start, 'playerVehicle': tank, 'mapDisplayName': mapname}).encode()
    path = os.path.join(folder, name)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x11343212, 1, len(head)) + head)
    os.utime(path, (end, end))
    return path


class CategoryTest(unittest.TestCase):
    def test_known_events(self):
        cases = {'vo_start_battle': 'Meccskezdés', 'vo_enemy_killed_by_player': 'Kilövés',
                 'vo_enemy_hp_damaged_by_projectile_and_gun_damaged_by_player': 'Találat, sebzés',
                 'vo_armor_not_pierced_by_player': 'Nem sebzett',
                 'vo_enemy_no_hp_damage_at_attempt_by_player': 'Nem sebzett',
                 'vo_driver_killed': 'Legénység', 'vo_vehicle_destroyed': 'Kilőttek',
                 'vo_fire_started': 'Tűz', 'vo_gun_damaged': 'Modul sérült',
                 'vo_track_functional_can_move': 'Modul megjavult', 'vo_target_lost': 'Célpont',
                 'vo_armor_ricochet_by_player': 'Nem sebzett',
                 'vo_valami_uj': 'Egyéb'}
        for event, cat in cases.items():
            self.assertEqual(adat.category(event), cat, event)
        self.assertEqual(set(cases.values()) - set(adat.CATEGORY_ORDER), set())


class ReplayTest(unittest.TestCase):
    def test_reads_header_and_assigns_plays(self):
        d = tempfile.mkdtemp()
        import time
        start = time.mktime((2026, 12, 5, 10, 58, 32, 0, 0, -1))
        replay(d, 'a.wotreplay', '05.12.2026 10:58:32', start + 240)
        replay(d, 'old.wotreplay', '01.01.2020 10:00:00', 1577872800)
        with open(os.path.join(d, 'broken.wotreplay'), 'wb') as f:
            f.write(b'xx')
        os.utime(os.path.join(d, 'broken.wotreplay'), (start + 300, start + 300))
        matches = adat.read_replays(d, since=start - 3600)
        self.assertEqual(len(matches), 1)
        m = matches[0]
        self.assertEqual((m['start'], m['end'], m['map'], m['tag']),
                         (start, start + 240, 'Oyster Bay', 'czech-Cz18_TNH_105_1000'))
        plays = [{'t': start + 30}, {'t': start - 600}, {'t': start + 245}]
        adat.assign(plays, matches)
        self.assertEqual([p['meccs'] for p in plays], [0, None, 0])


class CacheTest(unittest.TestCase):
    def test_only_new_calls_are_analyzed_and_missing_recording_is_retried(self):
        seen = []

        def fake(calls, events, sounds, recordings):
            seen.extend(calls)
            return [{'unix': t, 'esemeny': e, 'id': 7 if t < 100 else '', 'pont': 0.5,
                     'allapot': 'biztos' if t < 100 else 'nincs_felvetel'} for t, e in calls]

        cache = {}
        calls = [(10.0, 'vo_a'), (200.0, 'vo_a')]
        adat.analyze_cached(calls, {}, {}, [], cache, fake)
        adat.analyze_cached(calls, {}, {}, [], cache, fake)
        self.assertEqual(seen, [(10.0, 'vo_a'), (200.0, 'vo_a'), (200.0, 'vo_a')])


if __name__ == '__main__':
    unittest.main()
