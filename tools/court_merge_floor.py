"""Junta o piso (arena_blacktop_ext_floor.iff, ja com as texturas) dentro do
arquivo principal da quadra (arena_blacktop_ext.iff), como nas quadras de rua.
O Blacktop parece nao carregar o arquivo de piso separado.

Guarda o principal original como arena_blacktop_ext.iff.orig e tira o
arquivo de piso da pasta (fica como *_floor.iff.merged) para o overlay nao
instalar os dois.

uso: python -I court_merge_floor.py <pasta_da_quadra> [...]
"""
import io, os, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mem_clof import vcz_unpack  # noqa: E402
from blacktop_patch import vcz_pack  # noqa: E402

MAIN, FLOOR = 'arena_blacktop_ext.iff', 'arena_blacktop_ext_floor.iff'


def unpack(path):
    b = open(path, 'rb').read()
    return zipfile.ZipFile(io.BytesIO(vcz_unpack(b) if b[12:15] == b'VCZ' else b))


def merge(folder):
    main, floor = os.path.join(folder, MAIN), os.path.join(folder, FLOOR)
    if not os.path.exists(main + '.orig'):
        os.replace(main, main + '.orig')
    src_floor = floor if os.path.exists(floor) else floor + '.merged'
    zm, zf = unpack(main + '.orig'), unpack(src_floor)
    have = set(zm.namelist())
    out = io.BytesIO()
    zo = zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED)
    for i in zm.infolist():
        zo.writestr(i, zm.read(i))
    added = 0
    for i in zf.infolist():
        if i.filename not in have:
            zo.writestr(i, zf.read(i))
            added += 1
    zo.close()
    open(main, 'wb').write(vcz_pack(out.getvalue()))
    if os.path.exists(floor):
        os.replace(floor, floor + '.merged')
    return added


if __name__ == '__main__':
    for d in sys.argv[1:]:
        print(os.path.basename(d), '+', merge(d), 'arquivos do piso')
