"""Reader for 2K26 .CLOF outfit files (clothing_localoutfits.iff).

Node = 24 bytes: u32 name_hash, u32 type, u64 a, i64 rel
  target of rel = (offset of rel field) + rel - 1
  type 0x63180d1d: container, a = child count, rel -> children (24 bytes each)
  type 0x0000000a: string, rel -> UTF-16LE NUL-terminated
Top: 16 zero bytes, u64 count, then `count` nodes at 0x18.

Usage: python -I clof.py <file.CLOF> [filter]
"""
import struct, sys

CONT, STR = 0x63180D1D, 0x0A


def rd(b, o):
    h, t, a, r = struct.unpack_from('<IIQq', b, o)
    return h, t, a, r, o + 16 + r - 1


def ustr(b, o):
    e = o
    while b[e:e + 2] != b'\0\0':
        e += 2
    return b[o:e].decode('utf-16le')


def walk(b, o, depth=0, out=None):
    h, t, a, r, tgt = rd(b, o)
    if t == STR and r:
        # a = number of string refs; each is an i64 rel at tgt + 8*i
        vals = []
        for i in range(a):
            p = tgt + 8 * i
            q = struct.unpack_from('<q', b, p)[0]
            vals.append(ustr(b, p + q - 1) if q else '')
        out.append((depth, o, h, t, ' / '.join(vals)))
    elif t == CONT and r:
        out.append((depth, o, h, t, f'[{a}]'))
        for i in range(a):
            walk(b, tgt + i * 24, depth + 1, out)
    else:
        out.append((depth, o, h, t, f'a={a} rel={r}'))
    return out


def outfits(b):
    n = struct.unpack_from('<Q', b, 0x10)[0]
    res = []
    for i in range(n):
        res.append(walk(b, 0x18 + i * 24, 0, []))
    return res


if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read()
    flt = sys.argv[2] if len(sys.argv) > 2 else ''
    for i, nodes in enumerate(outfits(b)):
        txt = ' '.join(str(x[4]) for x in nodes)
        if flt and flt not in txt:
            continue
        print(f'--- outfit {i}')
        for d, o, h, t, v in nodes:
            print(f'{"  " * d}0x{o:x} h={h:08x} t={t:08x} {v}')
