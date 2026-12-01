r"""Preview the colorways of a shoe: decodes each colorway's shoe_color texture (BC1)
into a small PNG and a color summary.

Usage: python -I shoe_colors.py <shoe_id> [<shoe_id> ...]
Output: tenis_cores\<id>\<colorhash>.png and tenis_cores\<id>\cores.txt
The colorhash is the value to put in a trajes.json "tenis_cor".
"""
import csv, io, os, re, struct, sys, zipfile, zlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import venuelab_tools
sys.path.insert(0, venuelab_tools() or '.')
import venue_viewer_core as vvc
from mem_clof import vcz_unpack

MANIFEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'manifest_list.csv')
from paths import GAME


def raw(row):
    """Bytes of a manifest entry (archive, offset, size)."""
    with open(os.path.join(GAME, row[0]), 'rb') as f:
        f.seek(row[1])
        return f.read(row[2])

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'tenis_cores')


def c565(v):
    return ((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31


def bc1_block_avg(data, w, h):
    """One averaged pixel per 4x4 block (fast preview)."""
    bw, bh = max(1, w // 4), max(1, h // 4)
    px = []
    for i in range(bw * bh):
        c0, c1 = struct.unpack_from('<HH', data, i * 8)
        a, b = c565(c0), c565(c1)
        bits = struct.unpack_from('<I', data, i * 8 + 4)[0]
        if c0 > c1:
            pal = [a, b, tuple((2 * x + y) // 3 for x, y in zip(a, b)), tuple((x + 2 * y) // 3 for x, y in zip(a, b))]
        else:
            pal = [a, b, tuple((x + y) // 2 for x, y in zip(a, b)), (0, 0, 0)]
        cnt = collections.Counter((bits >> (2 * k)) & 3 for k in range(16))
        px.append(tuple(sum(pal[k][j] * n for k, n in cnt.items()) // 16 for j in range(3)))
    return px, bw, bh


def png(path, px, w, h):
    rows = b''.join(b'\0' + bytes(c for p in px[y * w:(y + 1) * w] for c in p) for y in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def name_of(rgb):
    r, g, b = rgb
    mx, mn = max(rgb), min(rgb)
    if mx < 50:
        return 'preto'
    if mx - mn < 25:
        return 'branco' if mx > 190 else 'cinza'
    if r == mx and r > 1.5 * g and r > 1.5 * b:
        return 'vermelho' if g < 0.5 * r else 'laranja'
    if b == mx and b > 1.2 * r:
        return 'azul' if g < 0.8 * b else 'azul claro'
    if g == mx and g > 1.2 * r:
        return 'verde'
    if r > 150 and g > 130 and b < 0.7 * g:
        return 'amarelo/dourado'
    if r > b and g < r and b > g:
        return 'roxo/rosa'
    return 'marrom/bege' if r > b else 'outro'


def colorways(sid):
    pat = re.compile(rf'^shoe_{sid}_(.+)_textures\.iff$')
    out = []
    with open(MANIFEST, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            m = pat.match(r['name'])
            if m:
                out.append((m.group(1), (r['archive'], int(r['offset']), int(r['size']))))
    return out


def rows_for(names):
    names = set(names)
    out = {}
    with open(MANIFEST, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['name'] in names:
                out[r['name']] = (r['archive'], int(r['offset']), int(r['size']))
    return out


def main():
    for sid in sys.argv[1:]:
        d = os.path.join(OUT, sid)
        os.makedirs(d, exist_ok=True)
        cws = colorways(sid)
        txtrs = {}
        for h, row in cws:
            z = zipfile.ZipFile(io.BytesIO(vcz_unpack(raw(row))))
            n = next((e for e in z.namelist() if e.endswith('shoe_color.TXTR')), None)
            if n:
                txtrs[h] = vvc.decode_modern_uniform_txtr_row(z.read(n))
        want = []
        for t in txtrs.values():
            b = t.get('Binary') or ''
            want += [b, b[:-4] + '.mip0']
        found = rows_for(want)
        lines = []
        for h, t in txtrs.items():
            b = t['Binary']
            pay = {k: raw(v) for k, v in found.items() if k in (b, b[:-4] + '.mip0')}
            res = vvc.decode_modern_texture_highest_local_mip(t, b, lambda k: pay.get(k))
            if res is None:
                top = vvc.decode_modern_texture_top_mip(t, b, lambda k: pay.get(k))
                if top is None:
                    lines.append(f'{h}: nao consegui ler')
                    continue
                res = (top, int(t['Width']), int(t['Height']))
            data, w, hh = res
            px, bw, bh = bc1_block_avg(data, w, hh)
            png(os.path.join(d, f'{h}.png'), px, bw, bh)
            cnt = collections.Counter(name_of(p) for p in px)
            tot = sum(cnt.values())
            summary = ', '.join(f'{k} {100 * v // tot}%' for k, v in cnt.most_common(4) if 100 * v // tot >= 3)
            lines.append(f'{h}: {summary}')
        open(os.path.join(d, 'cores.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        print(f'### {sid} ({len(cws)} cores)')
        print('\n'.join(lines))


if __name__ == '__main__':
    main()
