"""Change Blacktop outfits in clothing_benchoutfits.CLOF and repack
clothing_localoutfits.iff.

Each team outfit has 6 (top / bottom) string pairs. New item names are
appended as UTF-16 strings at the end of the CLOF and the refs repointed.

Usage:
  python -I clof_patch.py <orig_localoutfits.zip> <outfits.json> <out.iff> [--plain]
outfits.json: {"_mem": {"top": "tshirt_ss_jordan_jumpman_red",
                        "bottom": "basketball_shorts_..."}}
  key = substring that identifies the outfit (e.g. "_008_mem"); top/bottom optional.
"""
import io, json, os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clof import outfits, rd, ustr, STR
from blacktop_patch import vcz_pack

BENCH = 'clothing_benchoutfits.CLOF'
PIECES = ('top', 'bottom', 'under', 'bag')  # ordem das pecas na lista do traje
EXTRAS = PIECES[2:]


def pieces_of(t):
    """Lista ordenada de pecas de um traje: top, bottom, under, bag e depois 'acc' (lista livre)."""
    out = [t[k] for k in PIECES if t.get(k)]
    acc = t.get('acc') or []
    return out + ([acc] if isinstance(acc, str) else list(acc))


def patch(b, spec):
    b = bytearray(b)
    added = {}

    def strpos(s):
        if s not in added:
            while len(b) % 8:
                b.append(0)
            added[s] = len(b)
            b.extend(s.encode('utf-16le') + b'\0\0')
        return added[s]

    for key, want in spec.items():
        if key.startswith('_info'):
            continue
        hits = [o for o in outfits(b) if key in ' '.join(str(x[4]) for x in o)]
        if len(hits) != 1:
            raise SystemExit(f'{key}: {len(hits)} outfits match (need 1)')
        for d, o, h, t, v in hits[0]:
            if t != STR:
                continue
            _, _, a, r, tgt = rd(b, o)
            for i, slot in enumerate(('top', 'bottom')[:a]):
                if slot in want:
                    p = tgt + 8 * i
                    new = strpos(want[slot])
                    struct.pack_into('<q', b, p, new - p + 1)
            acc = want.get('acc') or []
            extras = [want[k] for k in EXTRAS if want.get(k)] + ([acc] if isinstance(acc, str) else list(acc))
            if extras and a == 2:
                # pecas a mais (camiseta por baixo, mochila): lista nova de 2+N refs
                targets = [tgt + 8 * i + struct.unpack_from('<q', b, tgt + 8 * i)[0] - 1 for i in range(2)]
                targets += [strpos(x) for x in extras]
                while len(b) % 8:
                    b.append(0)
                arr = len(b)
                b.extend(b'\0' * (8 * len(targets)))
                for i, s in enumerate(targets):
                    p = arr + 8 * i
                    struct.pack_into('<q', b, p, s - p + 1)
                struct.pack_into('<Q', b, o + 8, len(targets))     # quantidade de pecas
                struct.pack_into('<q', b, o + 16, arr - (o + 16) + 1)  # aponta para a lista nova
        print('OK', key, want)
    return bytes(b)


def patch_core(b, spec):
    """clothing_coreoutfits.CLOF: outfits are found by node hash (no team name inside).
    spec: {hash: [top, bottom, extras...]}. Each string-list child of that outfit gets a new list.
    Used for the Era/All-Time Blacktop outfits (white and black)."""
    b = bytearray(b)
    added = {}

    def strpos(s):
        if s not in added:
            while len(b) % 8:
                b.append(0)
            added[s] = len(b)
            b.extend(s.encode('utf-16le') + b'\0\0')
        return added[s]

    n = struct.unpack_from('<Q', b, 0x10)[0]
    done = set()
    for i in range(n):
        o = 0x18 + 24 * i
        h, t, a, r, tgt = rd(b, o)
        if h not in spec or not spec[h]:
            continue
        for k in range(a):
            c = tgt + 24 * k
            ca = struct.unpack_from('<Q', b, c + 8)[0]
            if ca < 2:
                continue
            targets = [strpos(x) for x in spec[h]]
            while len(b) % 8:
                b.append(0)
            arr = len(b)
            b.extend(b'\0' * (8 * len(targets)))
            for j, s in enumerate(targets):
                p = arr + 8 * j
                struct.pack_into('<q', b, p, s - p + 1)
            struct.pack_into('<Q', b, c + 8, len(targets))
            struct.pack_into('<q', b, c + 16, arr - (c + 16) + 1)
        done.add(h)
    missing = [hex(h) for h in spec if spec[h] and h not in done]
    if missing:
        raise SystemExit(f'coreoutfits: trajes nao achados {missing}')
    return bytes(b)


def main():
    src, spec_path, out = sys.argv[1:4]
    spec = json.load(open(spec_path, encoding='utf-8'))
    zin = zipfile.ZipFile(src)
    order = [i.filename for i in zin.infolist()]
    files = {n: zin.read(n) for n in order}
    files[BENCH] = patch(files[BENCH], spec)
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
