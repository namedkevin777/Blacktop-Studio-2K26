"""Poe dentro do arquivo de piso (arena_blacktop_ext_floor.iff) as texturas
soltas que o piso usa (floor_XXX_court_*.tld, linhas...), para o Blacktop
nao mostrar o chao preto. Guarda o piso original como *_floor.iff.orig.

uso: python -I court_floor_fix.py <pasta_da_quadra> [...]
"""
import csv, io, os, re, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mem_clof import vcz_unpack  # noqa: E402
from blacktop_patch import vcz_pack  # noqa: E402

from paths import GAME
MANIFEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'manifest_list.csv')
FLOOR = 'arena_blacktop_ext_floor.iff'


def load_manifest():
    m = {}
    for r in csv.DictReader(open(MANIFEST, encoding='utf-8-sig')):
        m.setdefault(r['name'], (r['archive'], int(r['offset']), int(r['size'])))
    return m


def read_game(entry):
    arc, off, size = entry
    with open(os.path.join(GAME, arc), 'rb') as f:
        f.seek(off)
        return f.read(size)


def maybe_unpack(b):
    return vcz_unpack(b) if b[12:15] == b'VCZ' else b


def fix(folder, man):
    path = os.path.join(folder, FLOOR)
    orig = path + '.orig'
    if not os.path.exists(orig):
        os.replace(path, orig)
    zin = zipfile.ZipFile(io.BytesIO(vcz_unpack(open(orig, 'rb').read())))
    have = set(zin.namelist())
    text = b''.join(zin.read(n) for n in have if n.endswith('.SCNE'))
    refs = sorted(set(x.decode() for x in re.findall(rb'[a-z0-9_]+\.[0-9a-f]{16}\.tld', text)))
    out = io.BytesIO()
    zout = zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED)
    for info in zin.infolist():
        zout.writestr(info, zin.read(info))
    added, missing = [], []
    for ref in refs:
        if ref in have:
            continue
        if ref not in man:
            missing.append(ref)
            continue
        zout.writestr(ref, maybe_unpack(read_game(man[ref])))
        added.append(ref)  # .mip0 (maior resolucao) continua solto no jogo, como nas quadras
    zout.close()
    open(path, 'wb').write(vcz_pack(out.getvalue()))
    return added, missing


if __name__ == '__main__':
    man = load_manifest()
    for d in sys.argv[1:]:
        a, miss = fix(d, man)
        print(os.path.basename(d), '+', len(a), a, 'faltando:', miss)
