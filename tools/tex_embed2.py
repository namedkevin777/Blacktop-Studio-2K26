"""Texture override IFFs in the pattern of a working 2K26 clothing mod
(Shadow Mayan 76ers uniform):
  - the .TXTR is rewritten as TEXT (JSON-like), original metadata kept,
    Width/Height/Mips/Format changed to match the embedded DDS
  - <texname>.<hash>.dds (same name+hash as the streamed .tld) is embedded
  - entries are deflate-compressed

Usage:
  python -I tex_embed2.py <orig_tex_zip_dir> <out_dir> [color_hex|file.dds]
"""
import os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import venuelab_tools
sys.path.insert(0, venuelab_tools() or '.')
from tex_embed import dds_dxt1_solid
import venue_viewer_core as vvc

DATE = (2014, 1, 1, 17, 0, 0)


def fmt(v, ind):
    t = '\t' * ind
    if isinstance(v, dict):
        inner = ',\n'.join(f'{t}\t"{k}": {fmt(x, ind + 1)}' for k, x in v.items())
        return '{\n' + inner + '\n' + t + '}'
    if isinstance(v, list):
        if all(not isinstance(x, (dict, list)) for x in v):
            return '[ ' + ', '.join(fmt(x, ind) for x in v) + ' ]'
        inner = ',\n'.join(f'{t}\t{fmt(x, ind + 1)}' for x in v)
        return '[\n' + inner + '\n' + t + ']'
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, float):
        return repr(v)
    return str(v)


def dds_info(dds):
    h, w, mips = struct.unpack_from('<III', dds, 12)[0], struct.unpack_from('<I', dds, 16)[0], struct.unpack_from('<I', dds, 28)[0]
    four = dds[84:88]
    return w, h, max(1, mips), {b'DXT1': 'BC1_UNORM', b'DXT5': 'BC3_UNORM'}.get(four, None)


def main():
    src, out = sys.argv[1:3]
    img = sys.argv[3] if len(sys.argv) > 3 else 'FF00FF'
    dds = open(img, 'rb').read() if img.lower().endswith('.dds') else dds_dxt1_solid(img)
    w, h, mips, f = dds_info(dds)
    os.makedirs(out, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        if not (fn.startswith('clothing_resource_') and fn.endswith('_tex.zip')):
            continue
        zin = zipfile.ZipFile(os.path.join(src, fn))
        outp = os.path.join(out, fn[:-4] + '.iff')
        with zipfile.ZipFile(outp, 'w', zipfile.ZIP_DEFLATED) as zo:
            for n in zin.namelist():
                data = zin.read(n)
                if not n.endswith('.TXTR'):
                    zo.writestr(zipfile.ZipInfo(n, DATE), data, zipfile.ZIP_DEFLATED)
                    continue
                name = os.path.basename(n)[:-5]
                row = vvc.decode_modern_uniform_txtr_row(data)
                if not row.get('Binary'):
                    raise SystemExit(f'cannot decode {n} in {fn}')
                row['Width'], row['Height'], row['Mips'] = w, h, mips
                if f:
                    row['Format'] = f
                text = f'"{name}": ' + fmt(row, 0) + '\n'
                zo.writestr(zipfile.ZipInfo(n, DATE), text.encode(), zipfile.ZIP_DEFLATED)
                ddsname = row['Binary'][:-4] + '.dds'
                d = os.path.dirname(n)
                for p in {ddsname, f'{d}/{ddsname}' if d else ddsname}:
                    zo.writestr(zipfile.ZipInfo(p, DATE), dds, zipfile.ZIP_DEFLATED)
                print('OK', os.path.basename(outp), '+', ddsname)


if __name__ == '__main__':
    main()
