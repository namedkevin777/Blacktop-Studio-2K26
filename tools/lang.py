"""Textos do mod em português e inglês. O idioma fica em work\\overlay_settings.json ("idioma")."""
import json, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS = os.path.join(HERE, 'work', 'overlay_settings.json')


def _load():
    try:
        return json.load(open(SETTINGS, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


LANG = 'en' if _load().get('idioma') == 'en' else 'pt'


def set_lang(lang):
    global LANG
    LANG = 'en' if lang == 'en' else 'pt'
    s = _load()
    s['idioma'] = LANG
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    json.dump(s, open(SETTINGS, 'w', encoding='utf-8'), indent=1)


def T(key, **kw):
    pt, en = S[key]
    s = en if LANG == 'en' else pt
    return s.format(**kw) if kw else s


S = {
    # cabeçalho / abas
    'tab_roupas': ('Roupas', 'Outfits'),
    'tab_quadra': ('Quadra', 'Court'),
    'tab_bola': ('Bola', 'Ball'),
    'tab_criar': ('Criar roupa', 'Create outfit'),
    'quit': ('Sair', 'Quit'),
    'lang_btn': ('English', 'Português'),
    'h_team': ('TIME', 'TEAM'),
    'h_outfit': ('TRAJE', 'OUTFIT'),
    'h_court': ('QUADRA DO BLACKTOP', 'BLACKTOP COURT'),
    'h_ball': ('BOLA DO JOGO (vale no Blacktop também)', 'GAME BALL (also used in Blacktop)'),
    'h_name': ('NOME DO TRAJE', 'OUTFIT NAME'),
    'h_parts': ('PARTES', 'PARTS'),
    # botões e ajuda
    'btn_apply': ('Aplicar no jogo  (Espaço)', 'Apply in game  (Space)'),
    'btn_install': ('Instalar {what}  (Enter)', 'Install {what}  (Enter)'),
    'btn_save': ('Salvar traje  (Ctrl+S)', 'Save outfit  (Ctrl+S)'),
    'n_quadra': ('quadra', 'court'),
    'n_bola': ('bola', 'ball'),
    'N_quadra': ('Quadra', 'Court'),
    'N_bola': ('Bola', 'Ball'),
    'help_roupas': ('{k}/Esc fecha   ↑↓ navegar   → ou Enter escolher   ← voltar   Espaço aplicar   Tab troca aba',
                    '{k}/Esc close   ↑↓ move   → or Enter pick   ← back   Space apply   Tab next tab'),
    'help_pick': ('{k}/Esc fecha   ↑↓ navegar   letra pula   Enter instalar   Tab troca aba',
                  '{k}/Esc close   ↑↓ move   letter jumps   Enter install   Tab next tab'),
    'help_criar': ('{k}/Esc fecha   ↑↓ escolher a parte   → ou Enter buscar peça   Enter coloca   Del tira   '
                   'Ctrl+S salva   Tab troca aba',
                   '{k}/Esc close   ↑↓ pick a part   → or Enter search items   Enter adds   Del removes   '
                   'Ctrl+S saves   Tab next tab'),
    'help_pad': ('Controle:  Menu+Exibir abre/fecha   A escolhe   B volta   X aplica/salva   LB/RB troca aba   Y idioma',
                 'Controller:  Menu+View open/close   A pick   B back   X apply/save   LB/RB switch tab   Y language'),
    # listas
    'orig_outfit': ('(roupa original)', '(original outfit)'),
    'orig_short': ('original', 'original'),
    'orig_court': ('Original do Blacktop', 'Blacktop original'),
    'orig_ball': ('Original (bola oficial NBA)', 'Original (official NBA ball)'),
    'installed_mark': ('instalada', 'installed'),
    'all_teams': ('★  TODOS OS TIMES', '★  ALL TEAMS'),
    'btn_delete': ('Deletar traje', 'Delete outfit'),
    'it_new': ('+  Novo traje (em branco)', '+  New outfit (blank)'),
    'mode_new': ('Novo traje', 'New outfit'),
    'mode_edit': ('Editando: {k}  (Salvar grava por cima)', 'Editing: {k}  (Save overwrites it)'),
    'n_saved': ('{n} trajes salvos (sem limite) · 32 usados por vez: 30 times + 2 clássicos',
                '{n} saved outfits (no limit) · 32 worn at once: 30 teams + 2 classic'),
    'st_new': ('Traje novo em branco. Escolha as peças e dê um nome.', 'New blank outfit. Pick the parts and a name.'),
    'st_updated': ('Traje atualizado: {k}', 'Outfit updated: {k}'),
    'st_del_none': ('Escolha o traje em "Editar um traje" para deletar.',
                    'Pick the outfit in "Edit an outfit" to delete it.'),
    'st_del_confirm': ('Clique em "Deletar traje" de novo para apagar "{k}".',
                       'Click "Delete outfit" again to delete "{k}".'),
    'st_deleted': ('Traje deletado: {k}. {n} time(s) voltaram à roupa original.',
                   'Outfit deleted: {k}. {n} team(s) went back to the original outfit.'),
    'era_wht': ('Clássicos / All-Time (lado branco)', 'Classic / All-Time (white side)'),
    'era_blk': ('Clássicos / All-Time (lado preto)', 'Classic / All-Time (black side)'),
    # criar roupa
    'slot_base': ('Editar um traje', 'Edit an outfit'),
    'slot_top': ('Parte de cima', 'Top'),
    'slot_bottom': ('Parte de baixo', 'Bottom'),
    'slot_under': ('Por baixo (camiseta / compressão)', 'Underneath (tee / compression)'),
    'slot_bag': ('Mochila', 'Backpack'),
    'slot_acc': ('Acessórios (vários)', 'Accessories (several)'),
    'slot_tenis': ('Tênis', 'Shoes'),
    'slot_tenis_cor': ('Cor do tênis', 'Shoe colorway'),
    'v_items': ('{n} itens', '{n} items'),
    'v_player': ('do jogador', "player's own"),
    'v_default': ('padrão', 'default'),
    'info_empty': ('Traje vazio. Escolha uma parte e aperte → para buscar a peça.',
                   'Empty outfit. Pick a part and press → to search for an item.'),
    'it_noshoe': ('(nenhum — usa o tênis do jogador)', "(none — keep the player's shoes)"),
    'it_defcolor': ('(cor padrão)', '(default colorway)'),
    'it_pickshoe': ('Escolha o tênis primeiro', 'Pick the shoe first'),
    'it_remove': ('(tirar esta peça)', '(remove this item)'),
    'n_pieces': ('{n} peças', '{n} items'),
    'showing': (', mostrando {n}', ', showing {n}'),
    'cores': ('cores', 'colors'),
    # status
    'st_search_game': ('Procurando o jogo...', 'Looking for the game...'),
    'st_changed': ('Alterado. Aperte Espaço (ou o botão) para aplicar no jogo.',
                   'Changed. Press Space (or the button) to apply it in the game.'),
    'st_installing': ('Instalando "{label}"...', 'Installing "{label}"...'),
    'st_fail': ('Não deu certo: {e}', "Didn't work: {e}"),
    'st_installed': ('{noun} "{label}" instalada. Vale na próxima partida (não precisa reabrir o jogo).',
                     '{noun} "{label}" installed. It applies from the next match (no game restart needed).'),
    'st_loaded': ('Traje carregado. Salvar grava por cima dele (mesmo se mudar o nome).',
                  'Outfit loaded. Save overwrites it (even if you change the name).'),
    'st_need_name': ('Dê um nome ao traje (campo NOME DO TRAJE lá em cima).',
                     'Give the outfit a name (OUTFIT NAME field at the top).'),
    'st_need_parts': ('O traje precisa de parte de cima e de baixo (sem a de cima o jogador fica invisível).',
                      'The outfit needs a top and a bottom (without a top the player turns invisible).'),
    'st_save_err': ('trajes.json com erro; não salvei.', 'trajes.json has an error; not saved.'),
    'st_saved': ('Traje "{k}" salvo. Escolha ele para um time na aba Roupas e aplique.',
                 'Outfit "{k}" saved. Pick it for a team in the Outfits tab and apply.'),
    'st_working_first': ('Trocando... (1ª vez nesta sessão do jogo: ~1 a 2 min)',
                         'Applying... (first time this game session: ~1-2 min)'),
    'st_working': ('Trocando...', 'Applying...'),
    'st_done': ('Pronto! Comece uma partida nova de Blacktop.', 'Done! Start a new Blacktop match.'),
    'st_shoes_now': ('Roupas trocadas. Trocando tênis...', 'Outfits applied. Applying shoes...'),
    'msg_shoes': (' Tênis: {r}', ' Shoes: {r}'),
    'msg_shoes_fail': (' (tênis não trocado: {e})', ' (shoes not changed: {e})'),
    'msg_file_fail': (' (arquivo não gravado: {e})', ' (file not written: {e})'),
    'st_preparing': ('Preparando (procurando roupas e tênis no jogo, ~1 min)...',
                     'Getting ready (finding outfits and shoes in the game, ~1 min)...'),
    'st_ready': ('Pronto. Escolha os trajes. {k} abre/fecha este menu.',
                 'Ready. Pick the outfits. {k} opens/closes this menu.'),
    'st_closed': ('Jogo fechado. Abra o NBA 2K26; {k} abre/fecha este menu.',
                  'Game closed. Start NBA 2K26; {k} opens/closes this menu.'),
    'st_prep_err': ('Erro ao preparar: {e}', 'Setup error: {e}'),
    'st_auto_shoes': ('Tênis dos trajes salvos aplicados. {r}', 'Shoes of the saved outfits applied. {r}'),
    'st_trajes_err': ('trajes.json com erro; mantive a lista anterior.',
                      'trajes.json has an error; kept the previous list.'),
    'st_list_updated': ('Lista de trajes atualizada ({n} trajes).', 'Outfit list updated ({n} outfits).'),
    'st_lang': ('Menu em português.', 'Menu in English.'),
    # janela da pasta do jogo
    'p_title': ('Blacktop Studio - pasta do jogo', 'Blacktop Studio - game folder'),
    'p_text': ('Pasta do NBA 2K26 (a que tem o NBA2K26.exe).\nJá vem com a que o mod achou; se estiver certa, só clique em OK.',
               'NBA 2K26 folder (the one with NBA2K26.exe).\nIt is filled with the folder the mod found; if it is right, just click OK.'),
    'p_browse': ('Procurar...', 'Browse...'),
    'p_ok': ('OK', 'OK'),
    'p_cancel': ('Cancelar', 'Cancel'),
    'p_bad': ('NBA2K26.exe não está nessa pasta.', 'NBA2K26.exe is not in that folder.'),
    'p_found': ('Jogo encontrado.', 'Game found.'),
}
