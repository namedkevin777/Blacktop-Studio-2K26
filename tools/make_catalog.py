"""Builds pecas_catalogo.json: clothing item names grouped by category,
plus ready-made outfits (top + bottom) for the Blacktop menu.

Usage: python -I make_catalog.py <item_names.txt> <out.json>
"""
import json, re, sys

names = open(sys.argv[1]).read().split('\n')


def grab(pat, skip=r'_up_'):
    r = re.compile(pat)
    s = re.compile(skip) if skip else None
    return [n for n in names if r.search(n) and not (s and s.search(n))]


cat = {
    'cima': {
        'Moletons La France (ziper)': grab(r'^hoodie_zip(cls|opn)_.*lafrance'),
        'Moletons La France (fechados/oversize)': grab(r'^hoodie_(pullover|oversize)_.*lafrance'),
        'Moletons Denim Tears': grab(r'^hoodie_.*denimtears'),
        'True Religion (moletons, jaquetas, camisas)': grab(r'^(hoodie|jacket|bdshirt|flannel|cardigan)_.*truereligion'),
        'Jaquetas Bucks': grab(r'^jacket.*bucks'),
        'Camisa Jordan 23 manga longa (jersey)': grab(r'^jersey_basketball_sleeve_v_jordan_23'),
        'Camisetas Jordan manga longa': grab(r'^tshirt_ls_jordan_'),
        'Regata Bulls 9 (Nike atual)': grab(r'^jersey_basketball_nike_u_003_current_.*_09_'),
        'Compressao Nike manga longa': grab(r'^compressionshirt_full_ls_nike'),
        'Compressao Nike manga curta': grab(r'^compressionshirt_full_ss_nike'),
        'Moletons Nike': grab(r'^hoodie_(pullover|zipcls|zipopn|oversize)_nike'),
        'Polos (preta/branca/vermelha, Nike/Jordan)': grab(
            r'^polo_tuck_(solid_(blk|wht|red)$|nike|jordan|stripe_blkwht|collarcuff_redblk|malbon_logo_(blk|wht)|malbon_wordmark_(blk|wht))'),
        'Paletos (terno)': grab(r'^blazer_(cls|opn)_(lapel|jordan|pinstripe|sequin)'),
    },
    'baixo': {
        'Jeans True Religion': grab(r'^jeans_.*truereligion'),
        'Shorts Jordan': grab(r'^basketball_shorts_classic_retro_jordan'),
        'Shorts La France / True Religion / Denim Tears': grab(
            r'^basketball_shorts_.*(lafrance|truereligion|denimtears)'),
        'Calcas de terno': grab(r'^business_(solid|lapel|pinstripe|jordan|crop_jordan|crop_sequin|lafrance)'),
        'Joggers/cargo La France': grab(r'^(jogger|cargo|track)_.*lafrance'),
    },
}

trajes = {
    'La France azul + jeans True Religion rasgado': [
        'hoodie_zipcls_lafrance_butterfly_blu', 'jeans_chain_truereligion_ripped_1_blult'],
    'La France vermelho + jeans True Religion rasgado': [
        'hoodie_zipcls_lafrance_butterfly_red', 'jeans_chain_truereligion_ripped_1_blult'],
    'La France preto (marble) + jeans preto': [
        'hoodie_zipcls_lafrance_marble_blk', 'jeans_chain_truereligion_1_blk'],
    'La France preto (listras) + jeans claro': [
        'hoodie_zipcls_lafrance_stripes_blk', 'jeans_chain_truereligion_ripped_1_blult'],
    'True Religion preto (moletom + jeans com corrente)': [
        'hoodie_oversize_truereligion_logos_blk', 'jeans_chain_truereligion_1_blk'],
    'Regata Bulls 9 + jeans claro': [
        'jersey_basketball_nike_u_003_current_core_away_09_nikola_vucevic',
        'jeans_chain_truereligion_ripped_1_blult'],
    'Jaqueta Bucks preta + jeans preto': [
        'jacket_varsity_prostandard_oldenglish_bucks', 'jeans_chain_truereligion_1_blk'],
    'Jordan 23 preta manga longa + short Jordan 23 preto': [
        'jersey_basketball_sleeve_v_jordan_23jersey_blk', 'basketball_shorts_classic_retro_jordan_23_blk'],
    'Denim Tears camuflado azul + jeans preto': [
        'hoodie_zipcls_denimtears_floral_camo_blu', 'jeans_chain_truereligion_1_blk'],
    'Compressao Nike preta + short Jordan mesh': [
        'compressionshirt_full_ls_nike_swoosh_blk', 'basketball_shorts_classic_retro_jordan_mesh_blkwht'],
    'Moletom Nike vermelho + short Jordan vermelho': [
        'hoodie_pullover_nike_swoosh_red', 'basketball_shorts_classic_retro_jordan_23_red'],
    'Polo Nike preta + short Jordan preto': [
        'polo_tuck_nike_doubleswoosh_blk', 'basketball_shorts_classic_retro_jordan_jumpman_blk'],
    'Terno Jordan 23 preto': ['blazer_cls_jordan_23_blk', 'business_crop_jordan_23_blk'],
    'Terno Jordan 23 branco': ['blazer_cls_jordan_23_wht', 'business_crop_jordan_23_wht'],
    'Jordan vermelha + short Jordan mesh (o teste do Memphis)': [
        'tshirt_ss_jordan_jumpman_red', 'basketball_shorts_classic_retro_jordan_mesh_blkwht'],
}

allnames = set(names)
missing = [p for t in trajes.values() for p in t if p not in allnames]
if missing:
    raise SystemExit(f'missing: {missing}')
out = {'trajes_prontos': {k: {'top': v[0], 'bottom': v[1]} for k, v in trajes.items()},
       'pecas': cat}
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for side, groups in cat.items():
    for g, items in groups.items():
        print(f'{side:5} {len(items):4}  {g}')
print('trajes:', len(trajes))
