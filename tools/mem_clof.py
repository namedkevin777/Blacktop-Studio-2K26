"""Locate the loaded clothing_benchoutfits.CLOF in the running game and
compare it with the installed file. Read-only unless --set is given.

Usage:
  python -I mem_clof.py                 # find + show Memphis/Miami/GSW
  python -I mem_clof.py --dump          # raw node fields of first outfits
"""
import ctypes, io, os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memscan import find_pid, open_proc, scan, read
from clof import outfits, STR
from blacktop_patch import OODLE

from paths import MODS as GAME_MODS
BENCH = 'clothing_benchoutfits.CLOF'


def vcz_unpack(raw):
    size = struct.unpack('<I', raw[-4:])[0]
    dll = ctypes.WinDLL(OODLE)
    d = dll.OodleLZ_Decompress
    d.restype = ctypes.c_int64
    d.argtypes = [ctypes.c_char_p, ctypes.c_int64, ctypes.c_void_p, ctypes.c_int64] + \
        [ctypes.c_int] * 3 + [ctypes.c_void_p, ctypes.c_int64, ctypes.c_void_p,
                              ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int]
    out = ctypes.create_string_buffer(size)
    comp = raw[16:-8]
    if d(comp, len(comp), out, size, 1, 0, 0, None, 0, None, None, None, 0, 3) != size:
        raise RuntimeError('oodle')
    return out.raw


def installed_clof():
    raw = open(os.path.join(GAME_MODS, 'clothing_localoutfits.iff'), 'rb').read()
    return zipfile.ZipFile(io.BytesIO(vcz_unpack(raw))).read(BENCH)


def ustr_mem(h, addr, maxlen=200):
    d = read(h, addr, maxlen) or b''
    e = 0
    while e + 1 < len(d) and d[e:e + 2] != b'\0\0':
        e += 2
    return d[:e].decode('utf-16le', 'replace')


def locate(h, clof):
    sig = clof[0x18:0x28]  # hash, type, count of outfit 0
    return [a - 0x18 for a, _ in scan(h, [sig], private_only=True)[sig]]


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    clof = installed_clof()
    h = open_proc(find_pid())
    bases = locate(h, clof)
    print('candidatos:', [hex(b) for b in bases])
    for base in bases:
        mem = read(h, base, len(clof))
        print(f'\n== 0x{base:x}  header file={clof[:0x18].hex()}  mem={mem[:0x18].hex()}')
        for i, o in enumerate(outfits(clof)):
            txt = ' '.join(str(x[4]) for x in o)
            if not any(k in txt for k in ('_008_mem', '_010_mia', '_029_gsw')) and '--dump' not in sys.argv:
                continue
            node = o[0][1]
            fh, ft, fa, fr = struct.unpack_from('<IIQq', clof, node)
            mh, mt, ma, mr = struct.unpack_from('<IIQq', mem, node)
            print(f'  outfit {i} node@0x{node:x} file rel={fr} mem rel=0x{mr & (2**64-1):x}')
            for d, off, hsh, t, v in o[1:]:
                if t != STR:
                    continue
                mh, mt, ma, mr = struct.unpack_from('<IIQQ', mem, off)
                ptrs = struct.unpack_from('<%dQ' % ma, read(h, mr, 8 * ma) or b'\0' * 8 * ma) if ma < 8 else ()
                vals = [ustr_mem(h, p) for p in ptrs]
                print(f'    0x{off:x} file: {v}\n           mem : {" / ".join(vals)}  (arr=0x{mr:x})')
            if '--dump' in sys.argv and i > 3:
                break
