"""Exploratory probe of NBA 2K26 clothing item tables (read-only)."""
import struct, sys, re

def load(p):
    with open(p, 'rb') as f:
        return f.read()

def cstr(b, o):
    e = b.index(b'\0', o)
    return b[o:e].decode('latin1')

def hexs(b, o, n):
    return ' '.join(f'{x:02X}' for x in b[o:o+n])

def probe_casuals(path, targets):
    b = load(path)
    cnt = struct.unpack_from('<I', b, 0x18)[0]
    print('Casuals records', cnt)
    found = {}
    for i in range(cnt):
        o = 0x40 + i * 24
        ptr = struct.unpack_from('<q', b, o + 16)[0]
        if not (0 < o + 15 + ptr < len(b)):
            continue
        s = cstr(b, o + 15 + ptr)
        if s in targets:
            found[s] = (i, o, hexs(b, o, 24))
    for k, v in found.items():
        print(k, v)

def probe_items(path, targets):
    b = load(path)
    print('size', hex(len(b)))
    for r in range(0, 0x80, 16):
        print(f'{r:08X}  {hexs(b, r, 16)}')
    for t in targets:
        i = b.find(t.encode() + b'\0')
        # make sure it's a full string (preceded by NUL)
        while i > 0 and b[i-1] != 0:
            i = b.find(t.encode() + b'\0', i + 1)
        print(t, 'string @', hex(i))
        # search 8-byte relative pointers to it from anywhere before the pool
        refs = []
        for o in range(0, min(i, len(b) - 8), 4):
            v = struct.unpack_from('<q', b, o)[0]
            for base in (o, o - 1, o + 8):
                if base + v == i:
                    refs.append((hex(o), base - o))
        print('  refs:', refs[:10])

if __name__ == '__main__':
    d = sys.argv[1]
    tg = sys.argv[2:]
    probe_casuals(d + r'\clothing_item_table.CasualsTable', set(tg))
    probe_items(d + r'\item_table.ConsolidatedClothingItems', tg)
