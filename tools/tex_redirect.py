"""Test: point the texture names of some items to another existing texture,
inside clothing_itemtable (item_table.ConsolidatedClothingItems).

String refs are i64 relative pointers: target = field_offset + value - 1.

Usage: python -I tex_redirect.py <orig_itemtable.zip> <map.json> <out.iff> [--plain]
map.json: {"<texture string used now>": "<existing texture string to use>"}
"""
import io, json, os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blacktop_patch import vcz_pack

ITM = 'item_table.ConsolidatedClothingItems'


def find_str(b, s):
    i = b.find(b'\0' + s.encode() + b'\0')
    if i < 0:
        raise SystemExit(f'string not found: {s}')
    return i + 1


def main():
    src, mp, out = sys.argv[1:4]
    zin = zipfile.ZipFile(src)
    order = [i.filename for i in zin.infolist()]
    files = {n: zin.read(n) for n in order}
    b = bytearray(files[ITM])
    m = {k: v for k, v in json.load(open(mp, encoding='utf-8')).items() if not k.startswith('_')}
    targets = {find_str(b, k): (k, find_str(b, v)) for k, v in m.items()}
    count = {}
    for p in range(0, len(b) - 8, 4):
        v = struct.unpack_from('<q', b, p)[0]
        if v == 0:
            continue
        t = p + v - 1
        if t in targets:
            name, new = targets[t]
            struct.pack_into('<q', b, p, new - p + 1)
            count[name] = count.get(name, 0) + 1
    for k in m:
        print(f'{count.get(k, 0):3d} refs  {k} -> {m[k]}')
    files[ITM] = bytes(b)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as zo:
        for n in order:
            zo.writestr(zipfile.ZipInfo(n, (2014, 1, 1, 17, 0, 0)), files[n])
    data = buf.getvalue()
    if '--plain' not in sys.argv:
        data = vcz_pack(data)
    open(out, 'wb').write(data)
    print('wrote', out, len(data))


if __name__ == '__main__':
    main()
