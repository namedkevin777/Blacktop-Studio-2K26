"""Extract a game texture to a .dds (top mip) so it can be edited.

Usage: python -I tex_extract.py <texture_name> <out_dir>
  e.g. jordan_palmtree_net_c
The .dds is saved as <texture_name>.dds, ready for tex_custom.py after editing.
"""
import csv, io, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import venuelab_tools
sys.path.insert(0, venuelab_tools() or '.')
import venue_viewer_core as vvc
from tex_custom import find_iff, MANIFEST, GAME

_rows = None


def read_payload(name):
    global _rows
    if _rows is None:
        _rows = {r[0]: r for r in csv.reader(open(MANIFEST, encoding='utf-8')) if r}
    r = _rows.get(os.path.basename(name))
    if not r:
        return None
    with open(os.path.join(GAME, r[1]), 'rb') as f:
        f.seek(int(r[2]))
        return f.read(int(r[3]))


def main():
    texname, out = sys.argv[1:3]
    iffname, zdata = find_iff(texname)
    z = zipfile.ZipFile(io.BytesIO(zdata))
    n = [x for x in z.namelist() if os.path.basename(x) == texname + '.TXTR'][0]
    row = vvc.decode_modern_uniform_txtr_row(z.read(n))
    w, h, fmt_name = int(row['Width']), int(row['Height']), row['Format']
    kind, dxgi, block = vvc.modern_texture_format_info(fmt_name)
    top_size = vvc.block_compressed_level_size(w, h, block)
    top = None
    # top mip = the segment with no MemoryOffset; it may live in a separate .mip0
    seg = next((s for s in row.get('Segments', []) if not s.get('MemoryOffset')), None)
    if seg:
        payload = read_payload(row['Binary'][:-4] + '.mip0')
        if not payload:
            tld = read_payload(row['Binary']) or b''
            payload = tld[int(seg['FileOffset']):int(seg['FileOffset']) + int(seg['FileSize'])]
        top = vvc.decode_modern_top_mip_segment_payload(
            payload, top_size, int(seg['MemorySize']), int(seg.get('InflatedSize') or 0), fmt_name)
    if top is None:
        top = vvc.decode_modern_texture_top_mip(row, row['Binary'], read_payload)
    if top is None:
        raise SystemExit('nao consegui decodificar a textura')
    dxgi = dxgi or {'DXT1': 71, 'DXT3': 74, 'DXT5': 77}[kind]
    hdr = vvc.make_dds_dx10_header(w, h, dxgi, 1, len(top))
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, texname + '.dds')
    open(p, 'wb').write(hdr + top)
    print(f'{p}  {w}x{h} {fmt_name}  (pacote: {iffname})')


if __name__ == '__main__':
    main()
