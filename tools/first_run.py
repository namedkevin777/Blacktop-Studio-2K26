"""Primeira vez num PC novo: tira dos arquivos do PRÓPRIO jogo o arquivo original de roupas
(clothing_localoutfits) que o mod usa como base. Nada do jogo vem junto no pacote do mod."""
import csv, io, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import GAME, HERE  # noqa: E402

OUT = os.path.join(HERE, 'work', 'outfits')
ZIP = os.path.join(OUT, 'clothing_localoutfits.zip')
BENCH = os.path.join(OUT, 'clothing_localoutfits', 'clothing_benchoutfits.CLOF')
MANIFEST = os.path.join(HERE, 'manifest_list.csv')


def ensure():
    if os.path.exists(ZIP) and os.path.exists(BENCH):
        return False
    from mem_clof import vcz_unpack
    row = None
    for r in csv.reader(open(MANIFEST, encoding='utf-8-sig')):
        if r and r[0] == 'clothing_localoutfits.iff':
            row = (r[1], int(r[2]), int(r[3]))
            break
    if not row:
        raise SystemExit('clothing_localoutfits.iff não está no manifest_list.csv')
    with open(os.path.join(GAME, row[0]), 'rb') as f:
        f.seek(row[1])
        data = vcz_unpack(f.read(row[2]))
    z = zipfile.ZipFile(io.BytesIO(data))
    os.makedirs(os.path.dirname(BENCH), exist_ok=True)
    z.extractall(os.path.join(OUT, 'clothing_localoutfits'))
    open(ZIP, 'wb').write(data)
    if not os.path.exists(BENCH):
        raise SystemExit('o arquivo do jogo não tem clothing_benchoutfits.CLOF (jogo atualizado?)')
    return True


if __name__ == '__main__':
    print('extraído do jogo' if ensure() else 'já estava pronto')
