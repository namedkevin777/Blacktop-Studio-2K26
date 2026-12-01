"""Troca a bola do jogo (inclusive Blacktop): copia o arquivo de qualquer bola do jogo
(ball_gameplay_official_*.iff, lido direto dos arquivos do jogo pelo manifest) ou de um mod
em F:\\...\\bolas\\<pasta>\\*.iff para NBA 2K26\\mods\\balls com o nome da bola oficial NBA.
'Original' apaga esse arquivo de mods\\balls."""
import csv, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from paths import GAME
MANIFEST = os.path.join(HERE, 'manifest_list.csv')
BOLAS = os.path.join(HERE, 'bolas')  # mods baixados: bolas\<pasta>\<qualquer>.iff
BALLS = os.path.join(GAME, 'mods', 'balls')
TARGET = 'ball_gameplay_official_nba_nba_official.iff'
STATE = os.path.join(HERE, 'work', 'bola_atual.json')
PREFIX = 'ball_gameplay_official_'
ORIGINAL = 'Original (bola oficial NBA)'

CAT = {'nba': 'NBA', 'wnba': 'WNBA', 'myteam': 'MyTEAM', 'ornament': 'Enfeite', 'holiday': 'Feriado',
       'solid': 'Lisa', 'teamlogo': 'Logo de time', 'event': 'Evento', 'misc': 'Outras',
       'country': 'País', 'player': 'Jogador', 'seasonal': 'Temporada', 'animal': 'Bicho',
       'gem': 'Pedra', 'camo': 'Camuflada', 'nature': 'Natureza', 'allstar': 'All-Star',
       'wilson': 'Wilson', 'sponsor': 'Patrocínio', 'spalding': 'Spalding', 'face': 'Rosto',
       'lightning': 'Raio', 'marble': 'Mármore', 'sports': 'Esportes', 'cloth': 'Tecido',
       'food': 'Comida', 'ink': 'Tinta', 'moon': 'Lua', 'emoji': 'Emoji', 'eye': 'Olho'}


_MAN = {}


def _manifest():
    """Bolas do jogo no manifest (~590 mil linhas): lido uma vez e guardado (refaz se o arquivo mudar)."""
    mt = os.path.getmtime(MANIFEST)
    if _MAN.get('mt') != mt:
        out = {}
        with open(MANIFEST, encoding='utf-8-sig') as f:
            for line in f:
                if line.startswith(PREFIX):
                    r = next(csv.reader([line]))
                    if r[0].endswith('.iff'):
                        out[r[0][:-4]] = (r[1], int(r[2]), int(r[3]))
        _MAN.update(mt=mt, data=out)
    return _MAN['data']


def _label(name):
    rest = name[len(PREFIX):]
    cat, _, tail = rest.partition('_')
    try:
        import lang
        en = lang.LANG == 'en'
    except ImportError:
        en = False
    c = (cat.upper() if cat in ('nba', 'wnba') else cat.title()) if en else CAT.get(cat, cat.title())
    return f'{c} - {tail.replace("_", " ") or cat}'


def _mod_file(folder):
    d = os.path.join(BOLAS, folder)
    for root, _, files in os.walk(d):
        for f in files:
            if f.lower().endswith('.iff'):
                return os.path.join(root, f)
    return None


def balls():
    """[(label, key or None)]: original, mods baixados ('mod:<pasta>'), depois as do jogo."""
    out = [(ORIGINAL, None)]
    if os.path.isdir(BOLAS):
        for d in sorted(os.listdir(BOLAS)):
            if not d.startswith('_') and _mod_file(d):
                out.append((f'Mod - {d.replace("_", " ")}', 'mod:' + d))
    game = [(_label(n), n) for n in _manifest() if n + '.iff' != TARGET]
    return out + sorted(game, key=lambda x: x[0].lower())


def current():
    if not os.path.exists(os.path.join(BALLS, TARGET)):
        return None
    try:
        return json.load(open(STATE, encoding='utf-8')).get('key')
    except (OSError, ValueError):
        return '?'


def install(key):
    """key=None volta para a bola original."""
    os.makedirs(BALLS, exist_ok=True)
    dst = os.path.join(BALLS, TARGET)
    tmp = dst + '.tmp'
    if key is None:
        if os.path.exists(dst):
            os.remove(dst)
    elif key.startswith('mod:'):
        src = _mod_file(key[4:])
        if not src:
            raise FileNotFoundError(key)
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)
    else:
        part, off, size = _manifest()[key]
        with open(os.path.join(GAME, part), 'rb') as f:
            f.seek(off)
            data = f.read(size)
        open(tmp, 'wb').write(data)
        os.replace(tmp, dst)
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump({'key': key}, open(STATE, 'w', encoding='utf-8'))


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(errors='replace')
    if len(sys.argv) > 1:
        install(None if sys.argv[1] == 'original' else sys.argv[1])
    print('atual:', current())
    lst = balls()
    print(len(lst), 'bolas')
    for label, k in lst[:15]:
        print(' ', k, '|', label)
