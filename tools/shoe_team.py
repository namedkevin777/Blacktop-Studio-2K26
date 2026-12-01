r"""Apply an outfit's sneaker ("tenis" / "tenis_cor" in trajes.json) to every player of a team,
live in the running game (Steam no-EAC mode only).

How it works (see mem_shoes.py for the player-record shoe fields):
- Player table: contiguous 0x498-byte records; +0x60 points to the player's current team record,
  whose text holds "logo_nba_<team>" -> team code (008_mem ...).
- Every player has several copies in memory; all copies with the same first+last name get the shoe.
- Brand lock: players with a shoe deal fall back to their own shoe when the new shoe's brand differs.
  The shoe table (0x80-byte records: +0 id u16 x2, +0x10 UTF-16 name, +0x70 brand hash) is edited so
  the shoe carries the brand of the team's first listed player (its star).
- Originals are kept in work\shoe_team_backup.json (per game session); choosing an outfit without
  "tenis" puts the team's original shoes back.

Usage (CLI): python -I shoe_team.py 008_mem 5004 a5155f76   |   python -I shoe_team.py 008_mem   (read-only)
"""
import json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memscan import find_pid, open_proc, read, scan, k32, PROCESS_QUERY_INFORMATION, PROCESS_VM_READ
from mem_shoes import STRIDE, plausible, decode, find_players, ustr

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(HERE, 'work', 'shoe_team_cache.json')
BACKUP = os.path.join(HERE, 'work', 'shoe_team_backup.json')
SREC = 0x80
BRANDS = {0x066a8838: 'Nike', 0x3d7eda62: 'Jordan', 0xa2c20dc4: 'adidas'}

LOGO = {'phi': 'philadelphia', 'mil': 'milwaukee', 'was': 'washington', 'chi': 'chicago', 'cle': 'cleveland',
        'bos': 'boston', 'lac': 'clippers', 'mem': 'memphis', 'atl': 'atlanta', 'mia': 'miami',
        'nop': 'new_orleans', 'uta': 'utah', 'sac': 'sacramento', 'nyk': 'new_york', 'lal': 'lakers',
        'orl': 'orlando', 'dal': 'dallas', 'bkn': 'brooklyn', 'den': 'denver', 'ind': 'indiana',
        'det': 'detroit', 'tor': 'toronto', 'hou': 'houston', 'okc': 'oklahoma', 'sas': 'san_antonio',
        'pho': 'phoenix', 'min': 'minnesota', 'por': 'portland', 'gsw': 'golden_state', 'cha': 'charlotte'}


def _load(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def _session(path, pid):
    d = _load(path)
    return d if d.get('pid') == pid else {'pid': pid}


def _rec_ok(h, a):
    r = read(h, a, STRIDE)
    return r if r and len(r) == STRIDE and plausible(r) else None


STARS = ('Morant', 'Curry', 'Doncic', 'Tatum')
SHOE_NEEDLE = 'Air Jordan XI'.encode('utf-16le') + b'\0\0'


def _needle(last):
    return last.encode('utf-16le') + b'\0\0'


def player_table(h, c, hits=None):
    if 'ptab' in c and _rec_ok(h, c['ptab'][0]):
        return c['ptab']
    for last in STARS:
        cand = [a for a, _ in hits.get(_needle(last), [])] if hits else [a for a, _ in find_players(h, last)]
        for a in cand:
            if all(_rec_ok(h, a + k * STRIDE) for k in (-3, -2, -1, 1, 2, 3)):
                while _rec_ok(h, a - STRIDE):
                    a -= STRIDE
                n = 0
                while _rec_ok(h, a + n * STRIDE):
                    n += 1
                c['ptab'] = [a, n]
                return c['ptab']
    raise SystemExit('tabela de jogadores nao encontrada')


def _srec_ok(b, o=0):
    i1, i2, z = struct.unpack_from('<HHI', b, o)  # i2 = base model id (differs for variants/PEs)
    return 0 < i1 < 10000 and 0 < i2 < 10000 and z == 0 and struct.unpack_from('<I', b, o + 0x70)[0] != 0


def shoe_table(h, c, hits=None):
    if 'stab' in c:
        b = read(h, c['stab'][0], SREC)
        if b and _srec_ok(b) and c['stab'][1] > 300:
            return c['stab']
    found = hits[SHOE_NEEDLE] if hits and SHOE_NEEDLE in hits else \
        scan(h, [SHOE_NEEDLE], private_only=True)[SHOE_NEEDLE]
    for a, _ in found:
        a -= 0x10
        b = read(h, a, SREC)
        if not (b and _srec_ok(b) and struct.unpack_from('<H', b)[0] == 5010):
            continue
        while (b := read(h, a - SREC, SREC)) and _srec_ok(b):
            a -= SREC
        n = 0
        while (b := read(h, a + n * SREC, SREC)) and _srec_ok(b):
            n += 1
        c['stab'] = [a, n]
        return c['stab']
    raise SystemExit('tabela de tenis nao encontrada')


def shoes(h, c):
    """id -> (record address, brand hash)."""
    a, n = shoe_table(h, c)
    b = read(h, a, n * SREC)
    out = {}
    for i in range(n):
        sid = struct.unpack_from('<H', b, i * SREC)[0]
        out.setdefault(sid, (a + i * SREC, struct.unpack_from('<I', b, i * SREC + 0x70)[0]))
    return out


def teams(h, c):
    """team code suffix (mem, mia...) -> list of (first, last) in table order."""
    a, n = player_table(h, c)
    b = read(h, a, n * STRIDE)
    by_ptr = {}
    tab = c.setdefault('tabaddr', {})
    for i in range(n):
        r = b[i * STRIDE:(i + 1) * STRIDE]
        tp = struct.unpack_from('<Q', r, 0x60)[0]
        if tp:
            p = (ustr(r, 0x28), ustr(r, 0))
            by_ptr.setdefault(tp, []).append(p)
            tab.setdefault(f'{p[0]}|{p[1]}', a + i * STRIDE)
    out = {}
    for tp, plist in by_ptr.items():
        t = read(h, tp, 0x400) or b''
        m = re.search(rb'l\0o\0g\0o\0_\0n\0b\0a\0_\0((?:[a-z0-9_]\0)+)', t)
        if not m:
            continue  # all-time / classic teams have no logo string
        logo = m.group(1).decode('utf-16le')
        for code, key in LOGO.items():
            if key in logo and code not in out:
                out[code] = plist
    return out


SETTINGS = os.path.join(HERE, 'work', 'shoe_settings.json')


def all_copies():
    """False = write only each player's record in the main player table (instant, no scan).
    True = also every other copy in memory (needs a memory scan per team, first time)."""
    return bool(_load(SETTINGS).get('todas_copias', False))


def copies(h, c, plist):
    """In-memory records to write for these players."""
    if not all_copies():
        tab = c.get('tabaddr', {})
        return {p: [tab[f'{p[0]}|{p[1]}']] if f'{p[0]}|{p[1]}' in tab else [] for p in plist}
    cp = c.setdefault('copies', {})
    todo = [p for p in plist if f'{p[0]}|{p[1]}' not in cp]
    if todo:
        needles = {last.encode('utf-16le') + b'\0\0' for _, last in todo}
        hits = scan(h, list(needles), private_only=True)
        for first, last in todo:
            lst = []
            for a, _ in hits[last.encode('utf-16le') + b'\0\0']:
                r = _rec_ok(h, a)
                if r and ustr(r, 0x28) == first:
                    lst.append(a)
            cp[f'{first}|{last}'] = lst
    return {p: cp[f'{p[0]}|{p[1]}'] for p in plist}


def _write(h, addr, data):
    from mem_set import write
    write(h, addr, data)


def _set(h, addr, shoe, color):
    r = read(h, addr, STRIDE)
    hw = (struct.unpack_from('<H', r, 0x178)[0] & ~0x1FFF) | shoe
    _write(h, addr + 0x178, struct.pack('<H', hw))
    aw = struct.unpack_from('<I', read(h, addr, STRIDE), 0x179)[0]
    _write(h, addr + 0x179, struct.pack('<I', (aw & ~(0x1FFF << 5)) | (shoe << 5)))
    _write(h, addr + 0x17C, struct.pack('<II', color, color))


def apply(wanted, log=print):
    """wanted: {team_code: (shoe_id, colorway_int) or None}. None restores the team's originals."""
    from mem_set import PROCESS_VM_WRITE, PROCESS_VM_OPERATION
    pid = find_pid()
    h = open_proc(pid, PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION)
    c, bk = _session(CACHE, pid), _session(BACKUP, pid)
    bk.setdefault('players', {})
    bk.setdefault('brands', {})
    # originals saved earlier by mem_shoes.py in this same game session win
    for k, v in _load(os.path.join(HERE, 'work', 'shoes_backup.json')).items():
        p, _, a = k.partition(':')
        if p == str(pid):
            bk['players'].setdefault(a, v['raw'])
    try:
        need = {k: v for k, v in wanted.items() if v or any(t == k for t in bk.get('teams', {}))}
        if not need:
            return []
        tm = teams(h, c)
        sh = shoes(h, c) if any(need.values()) else {}
        report = []
        for code, val in need.items():
            plist = tm.get(code.split('_')[-1])
            if not plist:
                report.append(f'{code}: time nao encontrado')
                continue
            cps = copies(h, c, plist)
            if val is None:  # restore
                for addrs in cps.values():
                    for a in addrs:
                        raw = bk['players'].get(f'{a:x}')
                        if raw:
                            _write(h, a + 0x178, bytes.fromhex(raw))
                bk.setdefault('teams', {}).pop(code, None)
                report.append(f'{code}: tenis originais')
                continue
            shoe, color = val
            if shoe not in sh:
                report.append(f'{code}: tenis {shoe} nao existe na tabela')
                continue
            srec, sbrand = sh[shoe]
            # brand of the team's star (first listed player): his current home shoe's brand
            star = next((a for a in cps[plist[0]]), None)
            star_brand = None
            if star:
                orig = bk['players'].get(f'{star:x}')
                cur = struct.unpack_from('<H', bytes.fromhex(orig), 0)[0] & 0x1FFF if orig else \
                    decode(read(h, star, STRIDE))['home']
                star_brand = sh.get(cur, (0, None))[1]
            # backup everything before writing
            for addrs in cps.values():
                for a in addrs:
                    bk['players'].setdefault(f'{a:x}', read(h, a + 0x178, 0x10).hex())
            bk['brands'].setdefault(f'{srec:x}', sbrand)
            bk.setdefault('teams', {})[code] = [shoe, color]
            json.dump(bk, open(BACKUP, 'w'), indent=1)
            if star_brand and star_brand != sbrand:
                _write(h, srec + 0x70, struct.pack('<I', star_brand))
            n = 0
            for addrs in cps.values():
                for a in addrs:
                    _set(h, a, shoe, color)
                    n += 1
            report.append(f'{code}: tenis {shoe} em {len(cps)} jogadores ({n} copias), marca '
                          f'{BRANDS.get(star_brand or sbrand, hex(star_brand or sbrand))}')
        json.dump(bk, open(BACKUP, 'w'), indent=1)
        return report
    finally:
        json.dump(c, open(CACHE, 'w'))
        k32.CloseHandle(h)


def warm_all(wanted=None):
    """ONE read-only memory pass that finds everything: the bench outfits (for mem_set), the player
    table and the shoe table. Before, each was a separate full pass (~1-2 min each)."""
    import mem_set
    pid = find_pid()
    h = open_proc(pid)
    c = _session(CACHE, pid)
    try:
        sg = mem_set.sigs()  # roupas dos times (base) + clássicos/All-Time (core)
        ok = mem_set.cached_ok(h, pid, _load(mem_set.CACHE), sg)
        clof_need = [k for k in sg if k not in ok]
        ptab_ok = 'ptab' in c and _rec_ok(h, c['ptab'][0])
        sb = read(h, c['stab'][0], SREC) if 'stab' in c else None
        stab_ok = bool(sb and _srec_ok(sb) and c['stab'][1] > 300)
        needles = [sg[k] for k in clof_need] + ([] if ptab_ok else [_needle(s) for s in STARS]) + \
                  ([] if stab_ok else [SHOE_NEEDLE])
        hits = scan(h, needles, private_only=True) if needles else {}
        if clof_need:
            for k in clof_need:
                bases = [a - 0x18 for a, _ in hits[sg[k]]]
                if len(bases) == 1:
                    ok[k] = bases[0]
            json.dump({'pid': pid, **ok}, open(mem_set.CACHE, 'w'))
        player_table(h, c, hits)
        shoe_table(h, c, hits)
        codes = [k for k, v in (wanted or {}).items() if v]
        if codes and all_copies():
            tm = teams(h, c)
            copies(h, c, [p for k in codes for p in tm.get(k.split('_')[-1], [])])
    finally:
        json.dump(c, open(CACHE, 'w'))
        k32.CloseHandle(h)


def warm(wanted=None):
    """Find the tables (and the players of teams that already have a shoe chosen) early, read-only,
    so applying is fast later."""
    pid = find_pid()
    h = open_proc(pid)
    c = _session(CACHE, pid)
    try:
        player_table(h, c)
        shoe_table(h, c)
        codes = [k for k, v in (wanted or {}).items() if v]
        if codes:
            tm = teams(h, c)
            plist = [p for k in codes for p in tm.get(k.split('_')[-1], [])]
            copies(h, c, plist)
    finally:
        json.dump(c, open(CACHE, 'w'))
        k32.CloseHandle(h)


def from_trajes(choice, trajes):
    """{team_code: (shoe, color) or None} from the overlay's choices."""
    out = {}
    for code, name in choice.items():
        if code.startswith('era_'):  # clássicos/All-Time não têm time na tabela; tênis só pelo traje
            continue
        t = trajes.get(name) or {}
        out[code] = (int(t['tenis']), int(str(t.get('tenis_cor') or '0'), 16)) if t.get('tenis') else None
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    code = sys.argv[1]
    if len(sys.argv) >= 3:
        color = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0
        print('\n'.join(apply({code: (int(sys.argv[2]), color)})))
    else:
        pid = find_pid()
        h = open_proc(pid)
        c = _session(CACHE, pid)
        plist = teams(h, c).get(code.split('_')[-1], [])
        sh = shoes(h, c)
        for p, addrs in copies(h, c, plist).items():
            d = decode(read(h, addrs[0], STRIDE)) if addrs else {}
            b = sh.get(d.get('home'), (0, 0))[1]
            print(f"{p[0]} {p[1]}: {len(addrs)} copias, tenis {d.get('home')} marca {BRANDS.get(b, hex(b))}")
        json.dump(c, open(CACHE, 'w'))
