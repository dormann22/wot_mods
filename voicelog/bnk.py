"""Minimal reader for the World of Tanks voiceover.bnk (read only)."""
import struct

SOUND, EVENT, CONTAINERS = 2, 4, (5, 6, 7, 9)


def fnv(name):
    h = 2166136261
    for b in name.lower().encode('utf-8'):
        h = ((h * 16777619) & 0xffffffff) ^ b
    return h


def parse(path):
    """-> {'wem': {id: bytes}, 'obj': {id: (type, data)}}"""
    with open(path, 'rb') as f:
        d = f.read()
    pos, sec = 0, {}
    while pos + 8 <= len(d):
        tag, n = d[pos:pos + 4], struct.unpack_from('<I', d, pos + 4)[0]
        sec[tag] = d[pos + 8:pos + 8 + n]
        pos += 8 + n
    wem, obj = {}, {}
    didx, data = sec.get(b'DIDX', b''), sec.get(b'DATA', b'')
    for i in range(0, len(didx), 12):
        wid, off, ln = struct.unpack_from('<III', didx, i)
        wem[wid] = data[off:off + ln]
    h = sec.get(b'HIRC', b'')
    p = 4
    for _ in range(struct.unpack_from('<I', h, 0)[0] if h else 0):
        t, n, oid = struct.unpack_from('<BII', h, p)
        obj[oid] = (t, h[p + 9:p + 5 + n])
        p += 5 + n
    return {'wem': wem, 'obj': obj}


def _children(obj, key):
    """Longest 'count + id list' of known sounds/containers in a container."""
    d, best = obj[key][1], []
    for i in range(len(d) - 7):
        n = struct.unpack_from('<I', d, i)[0]
        if 0 < n <= (len(d) - i - 4) // 4:
            c = struct.unpack_from('<%dI' % n, d, i + 4)
            if (len(set(c)) == n and n > len(best)
                    and all(x != key and x in obj and obj[x][0] in (SOUND,) + CONTAINERS for x in c)):
                best = list(c)
    return best


def event_sounds(bank):
    """-> {event_id: set of wem ids that the event can play}"""
    obj = bank['obj']
    kids = {k: _children(obj, k) for k, v in obj.items() if v[0] in CONTAINERS}

    def walk(i, seen):
        if i in seen or i not in obj:
            return set()
        seen.add(i)
        t, d = obj[i]
        if t == SOUND:
            wid = struct.unpack_from('<I', d, 5)[0]
            return {wid} if wid in bank['wem'] else set()
        out = set()
        for c in kids.get(i, []):
            out |= walk(c, seen)
        return out

    result = {}
    for k, (t, d) in obj.items():
        if t != EVENT:
            continue
        sounds = set()
        for j in range(d[0]):
            action = struct.unpack_from('<I', d, 1 + 4 * j)[0]
            if action in obj:
                sounds |= walk(struct.unpack_from('<I', obj[action][1], 2)[0], set())
        result[k] = sounds
    return result
