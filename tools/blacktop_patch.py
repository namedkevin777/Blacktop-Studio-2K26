"""Blacktop clothing patcher for NBA 2K26 (file-based, game closed).

Makes a clothing item (e.g. the 2K League team tee the game puts on Ballerz)
render as another item from the game's own catalog, by copying the target
item's definition + texture binding into the source item's slot inside
clothing_itemtable.iff.

Usage:
  python -I blacktop_patch.py <unpacked_zip> <swaps.json> <out.iff>

swaps.json: {"<item the game uses>": "<item you want to see>", ...}
"""
import json, os, struct, sys, zipfile, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CAS = 'clothing_item_table.CasualsTable'
ITM = 'item_table.ConsolidatedClothingItems'
BINDS = ['binding_table_jerseys.ConsolidatedClothingBinding',
         'binding_table_global.ConsolidatedClothingBinding']
ITM_HDR, ITM_REC, ITM_MAGIC = 0x28, 40, 0xBA9BBAFD
BND_HDR, BND_REC = 0x40, 12


def cstr(b, o):
    return b[o:b.index(b'\0', o)].decode('latin1')


def casual_keys(b):
    out = {}
    n = struct.unpack_from('<I', b, 0x18)[0]
    for i in range(n):
        o = 0x40 + i * 24
        key, _, _, _, ptr = struct.unpack_from('<IIIIq', b, o)
        t = o + 15 + ptr
        if 0 < t < len(b):
            out[cstr(b, t)] = key
    return out


def item_index(b):
    out = {}
    n = struct.unpack_from('<I', b, 0x1C)[0]
    for i in range(n):
        o = ITM_HDR + i * ITM_REC
        magic, key = struct.unpack_from('<II', b, o)
        if magic != ITM_MAGIC:
            break
        out[key] = o
    return out


def bind_index(b):
    out = {}
    n = struct.unpack_from('<I', b, 0x1C)[0]
    for i in range(n):
        o = BND_HDR + i * BND_REC
        out[struct.unpack_from('<I', b, o)[0]] = o
    return out


def patch(files, swaps, log=print):
    names = casual_keys(files[CAS])
    itm = bytearray(files[ITM])
    iidx = item_index(itm)
    binds = {n: bytearray(files[n]) for n in BINDS}
    bidx = {n: bind_index(binds[n]) for n in BINDS}

    for src, dst in swaps.items():
        if src not in names or dst not in names:
            log(f'SKIP {src} -> {dst}: name not found')
            continue
        ks, kd = names[src], names[dst]
        if ks not in iidx or kd not in iidx:
            log(f'SKIP {src} -> {dst}: no item definition')
            continue
        os_, od = iidx[ks], iidx[kd]
        # keep magic, key and b (item's own hash); copy c,e,f,0,n_parts and
        # rebase relptr so it points at the target's parts list
        itm[os_ + 12:os_ + 32] = itm[od + 12:od + 32]
        rel = struct.unpack_from('<q', itm, od + 32)[0]
        struct.pack_into('<q', itm, os_ + 32, rel + (od - os_))

        ok = False
        for n in BINDS:
            if ks in bidx[n] and kd in bidx[n]:
                bs, bd = bidx[n][ks], bidx[n][kd]
                binds[n][bs + 4:bs + 12] = binds[n][bd + 4:bd + 12]
                ok = True
                log(f'OK   {src} -> {dst}  (binding: {n.split(".")[0]})')
                break
        if not ok:
            where_s = [n for n in BINDS if ks in bidx[n]]
            where_d = [n for n in BINDS if kd in bidx[n]]
            log(f'WARN {src} -> {dst}: definition swapped, binding not '
                f'(src in {where_s}, dst in {where_d})')

    files = dict(files)
    files[ITM] = bytes(itm)
    for n in BINDS:
        files[n] = bytes(binds[n])
    return files


def main():
    src_zip, swaps_json, out_iff = sys.argv[1:4]
    zin = zipfile.ZipFile(src_zip)
    order = [i.filename for i in zin.infolist()]
    files = {n: zin.read(n) for n in order}
    swaps = json.load(open(swaps_json, encoding='utf-8'))
    swaps = {k: v for k, v in swaps.items() if not k.startswith('_')}
    files = patch(files, swaps)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as zout:
        for n in order:
            zi = zipfile.ZipInfo(n, date_time=(2014, 1, 1, 17, 0, 0))
            zi.compress_type = zipfile.ZIP_STORED
            zout.writestr(zi, files[n])
    data = buf.getvalue()
    if '--plain' not in sys.argv:
        data = vcz_pack(data)
    with open(out_iff, 'wb') as f:
        f.write(data)
    print('wrote', out_iff, len(data), 'bytes')


from paths import GAME as _GAME
OODLE = os.path.join(_GAME, 'data', 'oodle', 'oo2core_9_win64.dll')
VCZ_HDR = bytes.fromhex('1f 8b 21 04 00 00 00 00 00 ff 04 00 56 43 5a 00')


def vcz_pack(raw):
    """Wrap a ZIP the way the game ships IFFs: VCZ gzip-like header,
    Oodle Leviathan stream, CRC32 + ISIZE trailer."""
    import ctypes, zlib
    dll = ctypes.WinDLL(OODLE)
    f = dll.OodleLZ_Compress
    f.restype = ctypes.c_int64
    f.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int64,
                  ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
                  ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                  ctypes.c_int64]
    out = ctypes.create_string_buffer(len(raw) + len(raw) // 8 + 65536)
    n = f(13, raw, len(raw), out, 4, None, None, None, None, 0)
    if n <= 0:
        raise RuntimeError('OodleLZ_Compress failed')
    comp = out.raw[:n]
    # round-trip check
    d = dll.OodleLZ_Decompress
    d.restype = ctypes.c_int64
    d.argtypes = [ctypes.c_char_p, ctypes.c_int64, ctypes.c_void_p,
                  ctypes.c_int64] + [ctypes.c_int] * 3 + \
                 [ctypes.c_void_p, ctypes.c_int64, ctypes.c_void_p,
                  ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64,
                  ctypes.c_int]
    chk = ctypes.create_string_buffer(len(raw))
    m = d(comp, n, chk, len(raw), 1, 0, 0, None, 0, None, None, None, 0, 3)
    if m != len(raw) or chk.raw != raw:
        raise RuntimeError('Oodle round-trip mismatch')
    return VCZ_HDR + comp + struct.pack('<II', zlib.crc32(raw), len(raw))


if __name__ == '__main__':
    main()
