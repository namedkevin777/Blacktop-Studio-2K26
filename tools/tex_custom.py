"""Custom texture for a clothing item: replaces ONE texture inside its
clothing_resource_*_tex.iff, in the text-TXTR + embedded DDS pattern
(same as tex_embed2 / the Shadow Mayan mod).

Usage:
  python -I tex_custom.py <your.dds> <out_dir>
  the DDS file name must be the texture name, e.g. 2kchampionship_eastern_01_c.dds
"""
import csv, io, os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import venuelab_tools
sys.path.insert(0, venuelab_tools() or '.')
import venue_viewer_core as vvc
from tex_embed2 import fmt, DATE
from mem_clof import vcz_unpack

from paths import GAME
MANIFEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'manifest_list.csv')
DXGI = {71: 'BC1_UNORM', 72: 'BC1_UNORM_SRGB', 74: 'BC2_UNORM', 77: 'BC3_UNORM',
        78: 'BC3_UNORM_SRGB', 80: 'BC4_UNORM', 83: 'BC5_UNORM', 98: 'BC7_UNORM',
        99: 'BC7_UNORM_SRGB', 28: 'R8G8B8A8_UNORM', 29: 'R8G8B8A8_UNORM_SRGB', 87: 'B8G8R8A8_UNORM'}
FOURCC = {b'DXT1': 'BC1_UNORM', b'DXT3': 'BC2_UNORM', b'DXT5': 'BC3_UNORM', b'ATI2': 'BC5_UNORM'}


def dds_info(d):
    if d[:4] != b'DDS ':
        raise SystemExit('nao e um arquivo DDS')
    h, w = struct.unpack_from('<II', d, 12)
    mips = max(1, struct.unpack_from('<I', d, 28)[0])
    four = d[84:88]
    f = DXGI.get(struct.unpack_from('<I', d, 128)[0]) if four == b'DX10' else FOURCC.get(four)
    return w, h, mips, f


def find_iff(texname):
    rows = list(csv.reader(open(MANIFEST, encoding='utf-8')))
    tld = [r for r in rows if r and r[0].startswith(texname + '.')]
    if not tld:
        raise SystemExit(f'textura {texname} nao encontrada no manifest')
    arch, off = tld[0][1], int(tld[0][2])
    # the owning *_tex.iff sits right before its .tld entries in the same archive
    cands = [r for r in rows if r and r[1] == arch and r[0].endswith('_tex.iff') and int(r[2]) <= off]
    r = max(cands, key=lambda r: int(r[2]))
    with open(os.path.join(GAME, arch), 'rb') as f:
        f.seek(int(r[2]))
        raw = f.read(int(r[3]))
    data = vcz_unpack(raw) if raw[:2] == b'\x1f\x8b' else raw
    return r[0], data


def main():
    *srcs, out = sys.argv[1:]
    imgs = {os.path.splitext(os.path.basename(s))[0]: open(s, 'rb').read() for s in srcs}
    iffs = {find_iff(t)[0] for t in imgs}
    if len(iffs) != 1:
        raise SystemExit(f'as texturas sao de pacotes diferentes: {iffs}')
    iffname, zdata = find_iff(next(iter(imgs)))
    zin = zipfile.ZipFile(io.BytesIO(zdata))
    os.makedirs(out, exist_ok=True)
    outp = os.path.join(out, iffname)
    done = set()
    with zipfile.ZipFile(outp, 'w', zipfile.ZIP_DEFLATED) as zo:
        for n in zin.namelist():
            data = zin.read(n)
            name = os.path.basename(n)[:-5] if n.endswith('.TXTR') else None
            if name not in imgs:
                zo.writestr(zipfile.ZipInfo(n, DATE), data, zipfile.ZIP_DEFLATED)
                continue
            texname, dds = name, imgs[name]
            w, h, mips, f = dds_info(dds)
            row = vvc.decode_modern_uniform_txtr_row(data)
            if not row.get('Binary'):
                raise SystemExit(f'nao consegui ler {n}')
            print('original:', {k: row.get(k) for k in ('Width', 'Height', 'Mips', 'Format')})
            row['Width'], row['Height'], row['Mips'] = w, h, mips
            if f:
                row['Format'] = f
            zo.writestr(zipfile.ZipInfo(n, DATE), (f'"{name}": ' + fmt(row, 0) + '\n').encode(),
                        zipfile.ZIP_DEFLATED)
            ddsname = row['Binary'][:-4] + '.dds'
            d = os.path.dirname(n)
            for p in {ddsname, f'{d}/{ddsname}' if d else ddsname}:
                zo.writestr(zipfile.ZipInfo(p, DATE), dds, zipfile.ZIP_DEFLATED)
            print('novo    :', w, h, mips, f, '->', ddsname)
            done.add(name)
    if done != set(imgs):
        raise SystemExit(f'{set(imgs) - done} nao esta em {iffname}: {zin.namelist()}')
    print('gravado', outp)


if __name__ == '__main__':
    main()
