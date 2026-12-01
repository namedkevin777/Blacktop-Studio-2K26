"""Dados da aba "Criar roupa" do overlay: peças por parte do corpo, tênis e cores de tênis."""
import csv, functools, json, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = os.path.join(HERE, 'work', 'item_names.txt')
TENIS = os.path.join(HERE, 'TENIS.md')
MANIFEST = os.path.join(HERE, 'manifest_list.csv')
CORES = os.path.join(HERE, 'tenis_cores')
COLOR_CACHE = os.path.join(HERE, 'work', 'shoe_colorways.json')

SLOTS = [  # (chave no trajes.json, nome no menu)
    ('base', 'Começar de um traje pronto'),
    ('top', 'Parte de cima'),
    ('bottom', 'Parte de baixo'),
    ('under', 'Por baixo (camiseta / compressão)'),
    ('bag', 'Mochila'),
    ('acc', 'Acessórios (vários)'),
    ('tenis', 'Tênis'),
    ('tenis_cor', 'Cor do tênis'),
]

TOPS = ('hoodie', 'tshirt', 'jersey', 'jacket', 'sweatshirt', 'compressionshirt', 'bdshirt', 'tanktop',
        'polo', 'shirt', 'flannel', 'blazer', 'cardigan', 'sweater', 'vest', 'croptop', 'warmup', 'track',
        'robe', 'onesie', 'racesuit', 'leather', 'armor', 'cyborg', 'martialarts', 'referee')
BOTTOMS = ('basketball', 'jogger', 'jeans', 'business', 'sweats', 'cargo', 'shorts', 'overall', 'warmup',
           'track', 'onesie', 'racesuit', 'robe', 'boxerbrief', 'martialarts')
UNDERS = ('tshirt', 'compressionshirt', 'tanktop')
BAGS = ('backpack', 'bag')
ACCS = ('hat', 'headband', 'ring', 'necklace', 'watch', 'bracelet', 'sunglasses', 'glasses', 'goggles',
        'glove', 'mask', 'facemask', 'piercing', 'earring', 'belt', 'tie', 'bowtie', 'scarf', 'towel',
        'headphone', 'acc', 'shoes', 'cape', 'moto', 'foamfinger', 'chicken', 'bambam', 'floaties',
        'innertube', 'beachtowel', 'cup', 'cellphone', 'lanyard', 'whistle', 'nailpolish')
PREFIXES = {'top': TOPS, 'bottom': BOTTOMS, 'under': UNDERS, 'bag': BAGS, 'acc': ACCS}

_items = None


def _all_items():
    global _items
    if _items is None:
        out = []
        for line in open(ITEMS, encoding='utf-8', errors='replace'):
            n = line.strip()
            if not n or n.startswith('_') or '_female_' in n or '_debug' in n or n.startswith('female_'):
                continue
            out.append(n)
        _items = sorted(set(out))
    return _items


def items(slot):
    pre = PREFIXES.get(slot)
    if not pre:
        return []
    return [n for n in _all_items() if n.split('_', 1)[0] in pre]


def search(names, query, limit=600):
    """Busca pelo código ('tshirt_ss') ou pelo nome legível em pt/en ('camiseta branca', 'white tee')."""
    import item_names
    words = item_names.plain(query).split()
    out = []
    for n in names:
        if all(w in n for w in words) or all(w in item_names.search_text(n) for w in words):
            out.append(n)
            if len(out) >= limit:
                break
    return out


def partner(name):
    """ring_..._left -> ring_..._right (itens de esquerda/direita só aparecem em par)."""
    for a, b in (('_left', '_right'), ('_right', '_left')):
        if name.endswith(a):
            p = name[:-len(a)] + b
            return p if p in set(_all_items()) else None
    return None


@functools.lru_cache(None)
def shoes():
    """[(nome, nº de cores, id)] dos tênis com nome conhecido (TENIS.md)."""
    out = []
    try:
        named = False
        for line in open(TENIS, encoding='utf-8'):
            if line.startswith('## '):
                named = line.startswith('## Com nome')
            m = re.match(r'^\| (\d+) \| (.+?) \| (\d+) \|', line)
            if named and m:
                out.append((m.group(2), int(m.group(3)), int(m.group(1))))
    except OSError:
        pass
    return tuple(sorted(out, key=lambda x: x[0].lower()))


def shoe_name(sid):
    for name, _, i in shoes():
        if i == sid:
            return name
    return f'#{sid}'


def colorways(sid):
    """[(texto, hash)] das cores do tênis (com descrição de tenis_cores\\<id>\\cores.txt se existir)."""
    cache = {}
    try:
        cache = json.load(open(COLOR_CACHE, encoding='utf-8'))
    except (OSError, ValueError):
        pass
    if not cache:
        pat = re.compile(r'^shoe_(\d+)_([0-9a-f]+)_textures\.iff$')
        for r in csv.reader(open(MANIFEST, encoding='utf-8-sig')):
            m = r and pat.match(r[0])
            if m:
                cache.setdefault(m.group(1), []).append(m.group(2))
        try:
            json.dump(cache, open(COLOR_CACHE, 'w', encoding='utf-8'))
        except OSError:
            pass
    desc = {}
    try:
        for line in open(os.path.join(CORES, str(sid), 'cores.txt'), encoding='utf-8'):
            h, _, d = line.partition(':')
            desc[h.strip()] = d.strip()
    except OSError:
        pass
    return [(f'{h}   {desc.get(h, "")}'.rstrip(), h) for h in cache.get(str(sid), [])]


def strip_num(key):
    """'12 - Moletom preto' -> 'Moletom preto'."""
    return re.sub(r'^\d+ - ', '', key.strip())


def next_name(trajes, name):
    """Nome de um traje NOVO: 'NN - nome' com o próximo número (nunca grava por cima de outro)."""
    name = strip_num(name)
    nums = [int(m.group(1)) for k in trajes if (m := re.match(r'^(\d+) - ', k))]
    return f'{max(nums, default=0) + 1} - {name}'


def renamed(old, name):
    """Nome de um traje EDITADO: mantém o número do antigo, troca só o texto."""
    m = re.match(r'^(\d+) - ', old)
    name = strip_num(name)
    return f'{m.group(1)} - {name}' if m else name
