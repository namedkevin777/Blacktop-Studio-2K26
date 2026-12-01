"""Find copies of clothing_benchoutfits.CLOF in the running game (read-only)
and show what the Memphis/Miami outfits point to.

Usage: python -I memfind_clof.py
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memscan import find_pid, open_proc, scan, read
from clof import outfits

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLOF = os.path.join(HERE, 'work', 'outfits', 'clothing_localoutfits', 'clothing_benchoutfits.CLOF')


def ustr_mem(h, addr, maxlen=200):
    d = read(h, addr, maxlen) or b''
    e = 0
    while e + 1 < len(d) and d[e:e + 2] != b'\0\0':
        e += 2
    return d[:e].decode('utf-16le', 'replace')


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    orig = open(CLOF, 'rb').read()
    sig = orig[0x10:0x48]          # count + first two outfit nodes
    h = open_proc(find_pid())
    hits = scan(h, [sig])[sig]
    print('copias do CLOF:', len(hits))
    for a, typ in hits:
        base = a - 0x10
        mem = read(h, base, len(orig) + 4096)
        print(f'\n== base 0x{base:x}  type=0x{typ:x}')
        for i, o in enumerate(outfits(orig)):
            txt = ' '.join(str(x[4]) for x in o)
            if '_008_mem' not in txt and '_010_mia' not in txt:
                continue
            # follow the first pair in memory
            d, off, hsh, t, v = o[1]
            hh, tt, aa, r = struct.unpack_from('<IIQq', mem, off)
            tgt = off + 16 + r - 1
            vals = []
            for k in range(aa):
                p = tgt + 8 * k
                q = struct.unpack_from('<q', mem, p)[0]
                vals.append(ustr_mem(h, base + p + q - 1))
            print(f'  outfit {i}: {" / ".join(vals)}   (orig: {v})')
