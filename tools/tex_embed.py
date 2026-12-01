"""Build texture-override IFFs the way working 2K26 mods do it.

A working mod (Wilson ball) ships `<texname>.<hash>.dds` INSIDE the .iff,
with the same name+hash as the game's streamed `<texname>.<hash>.tld`.
The game then uses the embedded DDS instead of the streamed texture.

Usage:
  python -I tex_embed.py <orig_tex_zip_dir> <manifest.csv> <out_dir> [color_hex|file.dds]

For each original clothing_resource_*_tex.zip in <orig_tex_zip_dir>, writes
<out_dir>/<same name>.iff = original entries + <texname>.<hash>.dds.
Default image: solid magenta (FF00FF) 1024x1024 DXT1 with full mip chain.
"""
import os, re, struct, sys, zipfile


def dds_dxt1_solid(rgb_hex='FF00FF', size=1024):
    r, g, b = (int(rgb_hex[i:i + 2], 16) for i in (0, 2, 4))
    c565 = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
    block = struct.pack('<HHI', c565, c565, 0)
    mips, data, s = 0, bytearray(), size
    while True:
        bw = max(1, (s + 3) // 4)
        data += block * (bw * bw)
        mips += 1
        if s == 1:
            break
        s //= 2
    hdr = struct.pack('<4sIIIIIII', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000,
                      size, size, max(1, size // 4) ** 2 * 8, 0, mips)
    hdr += b'\0' * 44
    hdr += struct.pack('<II4sIIIII', 32, 0x4, b'DXT1', 0, 0, 0, 0, 0)
    hdr += struct.pack('<IIIII', 0x1000 | 0x8 | 0x400000, 0, 0, 0, 0)
    return hdr + bytes(data)


def main():
    src, manifest, out = sys.argv[1:4]
    img_arg = sys.argv[4] if len(sys.argv) > 4 else 'FF00FF'
    dds = open(img_arg, 'rb').read() if img_arg.lower().endswith('.dds') else dds_dxt1_solid(img_arg)
    tld = {}
    for line in open(manifest, encoding='latin1'):
        n = line.split(',', 1)[0]
        if n.endswith('.tld'):
            base, h, _ = n.rsplit('.', 2)
            tld[base] = h
    os.makedirs(out, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        if not (fn.startswith('clothing_resource_') and fn.endswith('_tex.zip')):
            continue
        zin = zipfile.ZipFile(os.path.join(src, fn))
        txtr = [n for n in zin.namelist() if n.endswith('.TXTR')]
        texname = os.path.basename(txtr[0])[:-5]
        if texname not in tld:
            print('SKIP (no tld hash)', fn)
            continue
        ddsname = f'{texname}.{tld[texname]}.dds'
        outp = os.path.join(out, fn[:-4] + '.iff')
        with zipfile.ZipFile(outp, 'w', zipfile.ZIP_STORED) as zo:
            for n in zin.namelist():
                zo.writestr(zipfile.ZipInfo(n, (2014, 1, 1, 17, 0, 0)), zin.read(n))
            zo.writestr(zipfile.ZipInfo(ddsname, (2014, 1, 1, 17, 0, 0)), dds)
        print('OK', os.path.basename(outp), '+', ddsname)


if __name__ == '__main__':
    main()
