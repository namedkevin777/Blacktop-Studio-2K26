"""Troca a quadra do Blacktop copiando uma das pastas de F:\\...\\quadras para
NBA 2K26\\mods\\levels (arena_blacktop_ext.iff e, se houver, o piso).
'Original' apaga so esses dois arquivos de mods\\levels."""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUADRAS = os.path.join(HERE, 'quadras')
from paths import GAME
LEVELS = os.path.join(GAME, 'mods', 'levels')
STATE = os.path.join(HERE, 'work', 'quadra_atual.json')
FILES = ('arena_blacktop_ext.iff', 'arena_blacktop_ext_floor.iff')
ORIGINAL = 'Original do Blacktop'

NAMES = {
    'rua_streetball_principal': 'Rua - Streetball principal',
    'rua_streetball_b': 'Rua - Streetball B',
    'rua_2k15_old_town': 'Rua - Parque Old Town (2K15)',
    'rua_2k16_sunset': 'Rua - Parque Sunset Beach (2K16)',
    'rua_myteam_parque': 'Rua - Parque do MyTeam',
    'ginasio_la_fitness': 'Ginásio - LA Fitness (mod baixado)',
    'adidas_streetball': 'Rua - Adidas Streetball (mod baixado, testar)',
    'fog_forest': 'Arena - Fog Forest (mod baixado, testar)',
    'treino_2k':'Ginásio - Treino Gatorade 2K26 (quebra o menu do Blacktop)',
    'treino_2k25': 'Ginásio - Treino Gatorade 2K25 (chão preto)',
    '2k_court': 'Ginásio - 2K Court (chão preto)',
    'all_star': 'Ginásio - All-Star (chão preto)',
    'anos_80': 'Ginásio - Anos 80 (chão preto)',
    'anos_90': 'Ginásio - Anos 90 (chão preto)',
}


def courts():
    """[(label, folder or None)], original first."""
    out = [(ORIGINAL, None)]
    if os.path.isdir(QUADRAS):
        found = [d for d in os.listdir(QUADRAS)
                 if not d.startswith('_') and os.path.isfile(os.path.join(QUADRAS, d, FILES[0]))]
        order = list(NAMES)
        found.sort(key=lambda d: (order.index(d) if d in order else len(order), d))
        out += [(NAMES.get(d, d.replace('_', ' ').title()), d) for d in found]
    return out


def current():
    if not any(os.path.exists(os.path.join(LEVELS, f)) for f in FILES):
        return None
    try:
        return json.load(open(STATE, encoding='utf-8')).get('folder')
    except (OSError, ValueError):
        return '?'


def install(folder):
    """folder=None volta para a quadra original."""
    os.makedirs(LEVELS, exist_ok=True)
    for f in FILES:
        p = os.path.join(LEVELS, f)
        if os.path.exists(p):
            os.remove(p)
    if folder:
        src = os.path.join(QUADRAS, folder)
        for f in FILES:
            if os.path.isfile(os.path.join(src, f)):
                tmp = os.path.join(LEVELS, f + '.tmp')
                shutil.copyfile(os.path.join(src, f), tmp)
                os.replace(tmp, os.path.join(LEVELS, f))
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump({'folder': folder}, open(STATE, 'w', encoding='utf-8'))


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        install(None if sys.argv[1] == 'original' else sys.argv[1])
    print('atual:', current())
    for label, d in courts():
        print(' ', d, '|', label)
