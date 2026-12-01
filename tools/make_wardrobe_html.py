"""Gera ROUPAS_TODAS.html: todas as peças da tabela de itens do jogo (work\\item_names.txt),
com busca, filtro por tipo e por marca. Clicar num nome copia (para usar no trajes.json)."""
import collections, json, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'work', 'item_names.txt')
OUT = os.path.join(HERE, 'ROUPAS_TODAS.html')

TYPES = {  # prefixo -> (grupo, nome)
    'hoodie': ('Cima', 'Moletom'), 'tshirt': ('Cima', 'Camiseta'), 'jersey': ('Cima', 'Regata / camisa de time'),
    'jacket': ('Cima', 'Jaqueta'), 'sweatshirt': ('Cima', 'Blusão'), 'compressionshirt': ('Cima', 'Compressão'),
    'bdshirt': ('Cima', 'Camisa de botão'), 'tanktop': ('Cima', 'Regata lisa'), 'polo': ('Cima', 'Polo'),
    'shirt': ('Cima', 'Camisa (outras)'), 'flannel': ('Cima', 'Flanela'), 'blazer': ('Cima', 'Paletó'),
    'cardigan': ('Cima', 'Cardigã'), 'sweater': ('Cima', 'Suéter'), 'vest': ('Cima', 'Colete'),
    'croptop': ('Cima', 'Cropped'), 'warmup': ('Cima', 'Aquecimento'), 'track': ('Cima', 'Agasalho (track)'),
    'basketball': ('Baixo', 'Short de basquete'), 'jogger': ('Baixo', 'Jogger'), 'jeans': ('Baixo', 'Jeans'),
    'business': ('Baixo', 'Calça social'), 'sweats': ('Baixo', 'Calça moletom'), 'cargo': ('Baixo', 'Cargo'),
    'shorts': ('Baixo', 'Shorts'), 'overall': ('Baixo', 'Macacão jardineira'),
    'robe': ('Corpo inteiro', 'Roupão'), 'onesie': ('Corpo inteiro', 'Macacão'), 'racesuit': ('Corpo inteiro', 'Macacão de corrida'),
    'hat': ('Acessório', 'Boné / chapéu / gorro'), 'headband': ('Acessório', 'Faixa de cabeça'), 'ring': ('Acessório', 'Anel'),
    'necklace': ('Acessório', 'Cordão'), 'watch': ('Acessório', 'Relógio'), 'bracelet': ('Acessório', 'Pulseira'),
    'sunglasses': ('Acessório', 'Óculos de sol'), 'glasses': ('Acessório', 'Óculos'), 'goggles': ('Acessório', 'Óculos esportivo'),
    'glove': ('Acessório', 'Luva'), 'backpack': ('Acessório', 'Mochila'), 'mask': ('Acessório', 'Máscara'),
    'facemask': ('Acessório', 'Máscara de rosto'), 'piercing': ('Acessório', 'Piercing'), 'earring': ('Acessório', 'Brinco'),
    'chain': ('Acessório', 'Corrente'), 'belt': ('Acessório', 'Cinto'), 'tie': ('Acessório', 'Gravata'),
    'bowtie': ('Acessório', 'Gravata borboleta'), 'scarf': ('Acessório', 'Cachecol'), 'towel': ('Acessório', 'Toalha'),
    'headphone': ('Acessório', 'Fone'), 'acc': ('Acessório', 'Acessório esportivo (acc_)'),
    'shoes': ('Acessório', 'Calçado genérico'),
}
BRANDS = ['nike', 'jordan', 'adidas', 'puma', 'newbalance', 'converse', 'reebok', 'ua', 'underarmour', 'anta',
          'champion', 'truereligion', 'lafrance', 'denimtears', 'sp5der', 'balenciaga', 'palmangels', 'prostandard',
          'culturekings', 'lostshdws', 'coach', 'hmdd', 'washeddads', 'paperplanes', 'couldabeenrecords',
          'antisocialclub', 'kidsuper', 'ovo', 'hellstar', 'wildcollective', 'malbon', 'kidsofimmigrants',
          'trapstar', 'rivington', 'hiddenny', 'counterpoint', 'gatorade', 'statefarm', 'mitchellness', 'newera',
          'starter', 'fisll', 'wntd', 'outsourced', 'essentials', 'fearofgod', 'offwhite', 'bape', 'kith']
BRAND_NAMES = {'newbalance': 'New Balance', 'truereligion': 'True Religion', 'lafrance': 'La France',
               'denimtears': 'Denim Tears', 'palmangels': 'Palm Angels', 'prostandard': 'Pro Standard',
               'culturekings': 'Culture Kings', 'lostshdws': 'Lost Shdws', 'washeddads': 'Washed Dads',
               'paperplanes': 'Paper Planes', 'couldabeenrecords': 'Coulda Been Records',
               'antisocialclub': 'Anti Social Club', 'kidsuper': 'KidSuper', 'ovo': 'OVO',
               'wildcollective': 'Wild Collective', 'kidsofimmigrants': 'Kids of Immigrants',
               'hiddenny': 'Hidden NY', 'statefarm': 'State Farm', 'mitchellness': 'Mitchell & Ness',
               'newera': 'New Era', 'ua': 'Under Armour', 'underarmour': 'Under Armour', 'hmdd': 'HMDD',
               'fisll': 'FISLL', 'wntd': 'WNTD', 'sp5der': 'Sp5der', 'fearofgod': 'Fear of God',
               'offwhite': 'Off-White', 'bape': 'BAPE'}


def main():
    names = sorted({l.strip() for l in open(SRC, encoding='utf-8', errors='replace')
                    if l.strip() and not l.startswith('_')})
    rows, types, brands = [], collections.Counter(), collections.Counter()
    for n in names:
        tk = n.split('_')
        grp, tname = TYPES.get(tk[0], ('Outros', 'Outros'))
        b = next((w for w in tk[1:] if w in BRANDS), '')
        bn = BRAND_NAMES.get(b, b.title()) if b else ''
        rows.append([n, f'{grp} · {tname}', bn])
        types[f'{grp} · {tname}'] += 1
        if bn:
            brands[bn] += 1
    order = ['Cima', 'Baixo', 'Corpo inteiro', 'Acessório', 'Outros']
    tlist = sorted(types, key=lambda t: (order.index(t.split(' · ')[0]), -types[t]))
    html = TEMPLATE.replace('/*DATA*/', json.dumps(rows, ensure_ascii=False, separators=(',', ':'))) \
        .replace('/*TYPES*/', json.dumps([[t, types[t]] for t in tlist], ensure_ascii=False)) \
        .replace('/*BRANDS*/', json.dumps(sorted(brands.items(), key=lambda x: -x[1]), ensure_ascii=False)) \
        .replace('{TOTAL}', f'{len(rows):,}'.replace(',', '.'))
    open(OUT, 'w', encoding='utf-8').write(html)
    print(len(rows), 'peças ->', OUT)


TEMPLATE = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Roupas do NBA 2K26</title>
<style>
:root{--bg:#111;--panel:#1b1b1b;--fg:#eee;--dim:#999;--acc:#ff5a1f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.4 Segoe UI,system-ui,sans-serif}
header{position:sticky;top:0;background:var(--bg);padding:16px 24px 10px;border-bottom:1px solid #2a2a2a;z-index:2}
h1{margin:0 0 4px;font-size:22px;color:var(--acc)}p{margin:0 0 10px;color:var(--dim);font-size:13px}
.bar{display:flex;gap:10px;flex-wrap:wrap}input,select{background:var(--panel);color:var(--fg);border:1px solid #333;border-radius:6px;padding:8px 10px;font:inherit}
input{flex:1;min-width:260px}#count{color:var(--dim);font-size:13px;margin-top:8px}
main{padding:8px 24px 40px}.row{display:grid;grid-template-columns:minmax(0,1fr) 230px 150px;gap:12px;padding:5px 8px;border-radius:4px;cursor:pointer}
.row:nth-child(odd){background:#161616}.row:hover{background:#2a1a12}.n{font-family:Consolas,monospace;font-size:13px;overflow-wrap:anywhere}
.t,.b{color:var(--dim);font-size:13px}#more{margin:14px 0;background:var(--acc);color:#000;border:0;border-radius:6px;padding:8px 16px;font-weight:600;cursor:pointer}
#toast{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:var(--acc);color:#000;padding:8px 14px;border-radius:6px;opacity:0;transition:opacity .2s}
</style></head><body>
<header><h1>Roupas do NBA 2K26</h1>
<p>{TOTAL} peças da tabela de itens do jogo. Clique num nome para copiar (é o nome que vai no trajes.json).</p>
<div class="bar"><input id="q" placeholder="Buscar (ex.: jordan blk, hoodie sp5der, jeans truereligion)" autofocus>
<select id="ty"><option value="">Todos os tipos</option></select><select id="br"><option value="">Todas as marcas</option></select></div>
<div id="count"></div></header>
<main><div id="list"></div><button id="more">Mostrar mais</button></main><div id="toast">Copiado</div>
<script>
const D=/*DATA*/,T=/*TYPES*/,B=/*BRANDS*/;
const q=document.getElementById('q'),ty=document.getElementById('ty'),br=document.getElementById('br'),list=document.getElementById('list'),more=document.getElementById('more'),cnt=document.getElementById('count');
T.forEach(([t,n])=>ty.add(new Option(`${t} (${n})`,t)));B.forEach(([b,n])=>br.add(new Option(`${b} (${n})`,b)));
let res=[],shown=0;const STEP=400;
function esc(s){return s.replace(/[&<]/g,c=>c=='&'?'&amp;':'&lt;')}
function run(){const w=q.value.toLowerCase().split(/\s+/).filter(Boolean),t=ty.value,b=br.value;
res=D.filter(r=>(!t||r[1]==t)&&(!b||r[2]==b)&&w.every(x=>r[0].includes(x)));shown=0;list.innerHTML='';add();}
function add(){const part=res.slice(shown,shown+STEP);shown+=part.length;
list.insertAdjacentHTML('beforeend',part.map(r=>`<div class="row" data-n="${r[0]}"><span class="n">${esc(r[0])}</span><span class="t">${esc(r[1])}</span><span class="b">${esc(r[2])}</span></div>`).join(''));
cnt.textContent=`${res.length.toLocaleString('pt-BR')} peças${res.length>shown?` (mostrando ${shown.toLocaleString('pt-BR')})`:''}`;more.style.display=res.length>shown?'':'none';}
let tm;q.addEventListener('input',()=>{clearTimeout(tm);tm=setTimeout(run,150)});ty.onchange=run;br.onchange=run;more.onclick=add;
list.onclick=e=>{const r=e.target.closest('.row');if(!r)return;navigator.clipboard.writeText(r.dataset.n);const s=document.getElementById('toast');s.style.opacity=1;setTimeout(()=>s.style.opacity=0,900)};
run();
</script></body></html>'''

if __name__ == '__main__':
    main()
