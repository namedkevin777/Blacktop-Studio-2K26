"""Read (and later change) each player's shoe in the running game (no-EAC mode only).

Player records (VenueLab research, NBA 2K26): stride 0x498,
  +0x00 last name UTF-16, +0x28 first name UTF-16, +0x100 weight float,
  +0x178 shoe home id (13 bits), +0x179 shoe away id (bits 5..17 of a u32),
  +0x17C shoe home colorway u32, +0x180 shoe away colorway u32.

Usage: python -I mem_shoes.py Morant      (read-only: lists matching players and their shoes)
"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memscan import find_pid, open_proc, read, scan

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(HERE, '2K VenueLab 2.15', 'app', 'data', 'roster_profiles', 'nba2k26_shoe_catalog.json')
STRIDE = 0x498


def shoe_names():
    return {s['id']: s['name'] for s in json.load(open(CAT, encoding='utf-8'))['shoes']}


def ustr(b, o, n=20):
    s = b[o:o + 2 * n].decode('utf-16le', 'replace')
    return s.split('\0')[0]


def decode(rec):
    home = struct.unpack_from('<H', rec, 0x178)[0] & 0x1FFF
    away = (struct.unpack_from('<I', rec, 0x179)[0] >> 5) & 0x1FFF
    hc, ac = struct.unpack_from('<II', rec, 0x17C)
    return {'first': ustr(rec, 0x28), 'last': ustr(rec, 0), 'weight': struct.unpack_from('<f', rec, 0x100)[0],
            'home': home, 'home_color': hc, 'away': away, 'away_color': ac}


def plausible(rec):
    w = struct.unpack_from('<f', rec, 0x100)[0]
    return 120 <= w <= 400 and ustr(rec, 0)[:1].isalpha()


ADDRS = os.path.join(HERE, 'work', 'shoes_addr.json')


def find_players(h, last):
    """Records whose last name is `last`. Addresses cached per game session (pid)."""
    needle = last.encode('utf-16le') + b'\0\0'
    pid = find_pid()
    try:
        c = json.load(open(ADDRS))
    except (OSError, ValueError):
        c = {}
    cached = c.get(f'{pid}:{last}')
    if cached:
        out = []
        for addr in cached:
            rec = read(h, addr, STRIDE)
            if rec and len(rec) == STRIDE and rec.startswith(needle) and plausible(rec):
                out.append((addr, decode(rec)))
        if len(out) == len(cached):
            return out
    out = []
    for addr, typ in scan(h, [needle], private_only=True)[needle]:
        rec = read(h, addr, STRIDE)
        if rec and len(rec) == STRIDE and plausible(rec):
            out.append((addr, decode(rec)))
    c = {k: v for k, v in c.items() if k.startswith(f'{pid}:')}
    c[f'{pid}:{last}'] = [a for a, _ in out]
    json.dump(c, open(ADDRS, 'w'))
    return out


BACKUP = os.path.join(HERE, 'work', 'shoes_backup.json')


def set_shoe(h, addr, shoe, color):
    """Write shoe id (home + away) and colorway into one player record."""
    from mem_set import write
    rec = read(h, addr, STRIDE)
    hw = (struct.unpack_from('<H', rec, 0x178)[0] & ~0x1FFF) | shoe
    write(h, addr + 0x178, struct.pack('<H', hw))
    aw = struct.unpack_from('<I', read(h, addr, STRIDE), 0x179)[0]
    aw = (aw & ~(0x1FFF << 5)) | (shoe << 5)
    write(h, addr + 0x179, struct.pack('<I', aw))
    write(h, addr + 0x17C, struct.pack('<II', color, color))


def apply(last, shoe, color):
    from memscan import PROCESS_QUERY_INFORMATION, PROCESS_VM_READ
    from mem_set import PROCESS_VM_WRITE, PROCESS_VM_OPERATION
    pid = find_pid()
    h = open_proc(pid, PROCESS_QUERY_INFORMATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION)
    try:
        bk = {}
        try:
            bk = json.load(open(BACKUP))
        except (OSError, ValueError):
            pass
        found = find_players(h, last)
        for addr, p in found:
            key = f'{pid}:{addr:x}'
            if key not in bk:  # keep the very first original
                bk[key] = {'name': f"{p['first']} {p['last']}", 'raw': read(h, addr + 0x178, 0x10).hex()}
        json.dump(bk, open(BACKUP, 'w'), indent=1)  # backup before writing anything
        for addr, p in found:
            set_shoe(h, addr, shoe, color)
        return found
    finally:
        from memscan import k32
        k32.CloseHandle(h)


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    names = shoe_names()
    if len(sys.argv) >= 4 and sys.argv[1] == '--set':  # --set <last> <shoe_id> [colorway_hex]
        last, shoe = sys.argv[2], int(sys.argv[3])
        color = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0
        found = apply(last, shoe, color)
        print(f'gravado {shoe} {names.get(shoe, "?")} cor 0x{color:x} em {len(found)} copias de {last}')
        sys.argv[1:] = [last]
    h = open_proc(find_pid())
    for addr, p in find_players(h, sys.argv[1]):
        print(f"0x{addr:x}  {p['first']} {p['last']} ({p['weight']:.0f} lb)  "
              f"casa: {p['home']} {names.get(p['home'], '?')} cor 0x{p['home_color']:x}  |  "
              f"fora: {p['away']} {names.get(p['away'], '?')} cor 0x{p['away_color']:x}")
