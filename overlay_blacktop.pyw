"""Overlay de roupas do Blacktop (NBA 2K26).

Fica rodando em segundo plano. F8 abre/fecha o menu por cima do jogo
(o jogo precisa estar em janela ou tela cheia sem bordas).

Teclas no menu:
  Cima/Baixo  navegar        Direita/Enter  escolher traje
  Esquerda    voltar         Espaco         aplicar no jogo
  F8 / Esc    fechar menu
"""
import ctypes, ctypes.wintypes as wt, os, sys, threading, time
import importlib.machinery

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
menu = importlib.machinery.SourceFileLoader(
    'menu_blacktop', os.path.join(HERE, 'menu_blacktop.pyw')).load_module()
import mem_set  # noqa: E402
import shoe_team  # noqa: E402
import court  # noqa: E402
import ball  # noqa: E402
import wardrobe  # noqa: E402
import lang  # noqa: E402
import glass_ui as g  # noqa: E402
import item_names  # noqa: E402
from lang import T  # noqa: E402
from memscan import find_pid  # noqa: E402

HOTKEY_VK, HOTKEY_NAME = 0x77, 'F8'
u32 = ctypes.WinDLL('user32', use_last_error=True)
k32 = ctypes.WinDLL('kernel32', use_last_error=True)

SETTINGS = os.path.join(HERE, 'work', 'overlay_settings.json')


def glass_on():
    try:
        import json
        return bool(json.load(open(SETTINGS, encoding='utf-8')).get('vidro', True))
    except (OSError, ValueError):
        return True


# Visual "vidro escuro" estilo macOS. Com vidro ligado, preto puro (#000000) vira o vidro
# desfocado do Windows 11 (acrylic); por isso texto e botões nunca usam preto puro.
GLASS = glass_on()
BG = '#000000' if GLASS else '#0c0c0e'
PANEL = g.PANEL                       # painéis de vidro mais claro (estilo visionOS)
FG, DIM = '#f5f5f7', '#a1a1a6'
ACC, ACC_HI = g.ACC, g.ACC_HI         # vermelho vivo
LABEL = g.LABEL                       # títulos pequenos
SEL = '#6e1712'                       # linha selecionada (vermelho fundo)
SEG, SEG_ON = '#1e1212', ACC          # controle segmentado (abas)
EDGE = '#5a1a16'                      # borda da janela / divisórias
FIELD = '#1a1010'                     # campos de texto
INK = '#111113'                       # "preto" do texto (preto puro vira vidro)
UI = 'Segoe UI Variable Display'
FONT = (UI, 12)
SMALL = (UI, 10)
TITLE = (UI, 17, 'bold')

def nice(item):
    """'tshirt_ss_solid_wht' -> 'Camiseta Branca Lisa Manga Curta' (no idioma escolhido)."""
    return item_names.pretty(item, lang.LANG)


def mix(a, b, t):
    """Cor entre a e b (t de 0 a 1)."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(pa, pb))


def glow_line(tk, parent, height=2, color=None, edge=None):
    """Filete de 'vidro líquido': brilho vermelho no meio que some nas pontas."""
    cv = tk.Canvas(parent, height=height, bg=BG, highlightthickness=0, bd=0)
    color, edge = color or ACC_HI, edge or EDGE

    def draw(e=None):
        cv.delete('all')
        w = max(cv.winfo_width(), 2)
        steps = 64
        for i in range(steps):
            x0, x1 = w * i // steps, w * (i + 1) // steps + 1
            t = 1 - abs((i + 0.5) / steps * 2 - 1)      # 0 nas pontas, 1 no meio
            c = mix('#2a0a08', color, t ** 1.6)
            cv.create_rectangle(x0, 0, x1, height, fill=c, outline='')
        if height > 2:
            cv.create_line(0, 0, w, 0, fill=edge)
    cv.bind('<Configure>', draw)
    return cv


dwm = ctypes.WinDLL('dwmapi')


class MARGINS(ctypes.Structure):
    _fields_ = [('l', ctypes.c_int), ('r', ctypes.c_int), ('t', ctypes.c_int), ('b', ctypes.c_int)]


class ACCENTPOLICY(ctypes.Structure):
    _fields_ = [('state', ctypes.c_int), ('flags', ctypes.c_int), ('color', ctypes.c_uint32),
                ('anim', ctypes.c_int)]


class WINCOMPATTRDATA(ctypes.Structure):
    _fields_ = [('attr', ctypes.c_int), ('data', ctypes.c_void_p), ('size', ctypes.c_size_t)]


def glass_tint():
    """Tinta do vidro (AABBGGRR). "vidro_escuro" em work\\overlay_settings.json, de 0 a 100:
    100 = preto quase sólido, 0 = só o desfoque. Padrão 70."""
    try:
        import json
        pct = float(json.load(open(SETTINGS, encoding='utf-8')).get('vidro_escuro', 70))
    except (OSError, ValueError, TypeError):
        pct = 70
    a = round(max(0, min(100, pct)) * 2.55)
    return (a << 24) | 0x050505


def apply_glass(hwnd):
    """Windows 11: cantos arredondados, modo escuro e fundo acrylic (vidro desfocado)."""
    def attr(a, v):
        val = ctypes.c_int(v)
        return dwm.DwmSetWindowAttribute(wt.HWND(hwnd), a, ctypes.byref(val), 4)
    res = {'cantos': attr(33, 2), 'escuro': attr(20, 1)}  # DWMWA_WINDOW_CORNER_PREFERENCE, DARK_MODE
    if GLASS:
        # acrylic com tinta própria (quase preta): o acrylic padrão do sistema é cinza claro e
        # deixa tudo cinza e o vermelho pastel, porque as cores do tk somam por cima do vidro
        # o frame estendido faz o preto (#000000) do tk virar transparente; sem isso o
        # Windows trata a janela como opaca e o vidro fica escondido atrás do preto
        # flags precisa ser 0: com flags=2 (o valor dos exemplos da internet) o Windows pinta a
        # tinta quase opaca e o vidro some (medido: só ~5% do fundo aparecia)
        res['backdrop'] = attr(38, 1)  # DWMWA_SYSTEMBACKDROP_TYPE = nenhum (usamos o nosso)
        ap = ACCENTPOLICY(4, 0, glass_tint(), 0)  # ACCENT_ENABLE_ACRYLICBLURBEHIND
        data = WINCOMPATTRDATA(19, ctypes.cast(ctypes.byref(ap), ctypes.c_void_p), ctypes.sizeof(ap))
        ok = u32.SetWindowCompositionAttribute(wt.HWND(hwnd), ctypes.byref(data))
        res['acrylic'] = 0 if ok else 1
        if not ok:  # sem a API antiga: volta para o acrylic do sistema
            m = MARGINS(-1, -1, -1, -1)
            res['frame'] = dwm.DwmExtendFrameIntoClientArea(wt.HWND(hwnd), ctypes.byref(m))
            res['sistema'] = attr(38, 3)
    log('vidro:', {k: hex(v & 0xffffffff) for k, v in res.items()})
    return res


u32.GetAncestor.restype = wt.HWND
u32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
u32.GetForegroundWindow.restype = wt.HWND
u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
u32.SetForegroundWindow.argtypes = [wt.HWND]
u32.BringWindowToTop.argtypes = [wt.HWND]
u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u32.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]


LOG = os.path.join(HERE, 'work', 'overlay_log.txt')
u32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]


def log(*a):
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a) + '\n')
    except OSError:
        pass


def describe(hwnd):
    if not hwnd:
        return 'None'
    t = ctypes.create_unicode_buffer(200)
    u32.GetWindowTextW(hwnd, t, 200)
    r = wt.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    ex = u32.GetWindowLongW(hwnd, -20) & 0xffffffff
    p = wt.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
    return (f'0x{int(hwnd):x} "{t.value}" pid={p.value} rect=({r.left},{r.top},{r.right},{r.bottom}) '
            f'topmost={bool(ex & 8)} vis={bool(u32.IsWindowVisible(hwnd))}')


def bring_to_front(hwnd):
    """Put our window above everything (also above a 'topmost' borderless game)
    and give it keyboard focus."""
    HWND_TOPMOST = wt.HWND(-1)
    flags = 0x0001 | 0x0002 | 0x0040  # NOSIZE | NOMOVE | SHOWWINDOW
    u32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, flags)
    fg = u32.GetForegroundWindow()
    fg_thread = u32.GetWindowThreadProcessId(fg, None) if fg else 0
    me = k32.GetCurrentThreadId()
    attached = bool(fg_thread and fg_thread != me and u32.AttachThreadInput(me, fg_thread, True))
    try:
        u32.BringWindowToTop(hwnd)
        ok = u32.SetForegroundWindow(hwnd)
        if not ok or u32.GetForegroundWindow() != hwnd:
            # Windows only lets the app that got the last key press take focus;
            # a tap of Alt counts as that.
            u32.keybd_event(0x12, 0, 0, 0)
            u32.keybd_event(0x12, 0, 2, 0)
            ok = u32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            u32.AttachThreadInput(me, fg_thread, False)
    log('front: antes fg=', describe(fg), '| attached=', attached, 'setfg=', ok)
    log('       agora fg=', describe(u32.GetForegroundWindow()), '| nosso=', describe(hwnd))


def game_hwnd():
    try:
        pid = find_pid()
    except SystemExit:
        return None
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd):
            found.append(hwnd)
            return False
        return True
    u32.EnumWindows(cb, 0)
    return found[0] if found else None


class Overlay:
    def __init__(self):
        import tkinter as tk
        self.tk = tk
        self.trajes = {k: v for k, v in menu.load_json(menu.TRAJES, {}).items() if not k.startswith('_')}
        self.names = [menu.ORIGINAL] + list(self.trajes)
        self._trajes_mtime = os.path.getmtime(menu.TRAJES) if os.path.exists(menu.TRAJES) else None
        saved =menu.load_json(menu.CONFIG, {})
        self.choice = {c: (saved.get(c) if saved.get(c) in self.names else menu.ORIGINAL)
                       for c, _ in menu.ALL_TEAMS}
        self.dirty = False
        self.lock = threading.Lock()
        self.ready = False

        r = self.root = tk.Tk()
        r.title('Blacktop Studio')
        r.overrideredirect(True)
        r.attributes('-topmost', True)
        if not GLASS:
            r.attributes('-alpha', 0.96)  # layered window would turn the acrylic off
        r.configure(bg=BG)
        g.install(r)
        w, h = 1120, 720
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        r.geometry(f'{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}')
        self.mode = 'roupas'
        self.tr = []  # (widget, chave do texto) para trocar de idioma

        # barra lateral (estilo visionOS): uma pílula de vidro com os ícones das abas
        self.side = g.Sidebar(r, self.side_items(), self.set_mode, bg=BG)
        self.side.pack(side='left', fill='y', padx=(16, 0), pady=16)
        main = tk.Frame(r, bg=BG)
        main.pack(side='left', fill='both', expand=True, padx=(16, 20), pady=(16, 12))

        # cabeçalho: título grande + idioma / sair / fechar
        head = tk.Frame(main, bg=BG)
        head.pack(fill='x', pady=(0, 14))
        tt = tk.Frame(head, bg=BG)
        tt.pack(side='left')
        tk.Label(tt, text='BLACKTOP', font=(UI, 9, 'bold'), fg=ACC, bg=BG).pack(anchor='w', padx=2)
        self.title = tk.StringVar()
        self.title_lbl = tk.Label(tt, textvariable=self.title, font=(UI, 24, 'bold'), fg=FG, bg=BG)
        self.title_lbl.pack(anchor='w')
        g.Pill(head, icon='', circle=True, command=self.hide, bg=BG).pack(side='right')
        b = g.Pill(head, text=T('quit'), icon='', kind='danger', command=self.quit, bg=BG)
        b.pack(side='right', padx=(0, 10))
        self.tr.append((b, 'quit'))
        b = g.Pill(head, text=T('lang_btn'), icon='', command=self.flip_lang, bg=BG)
        b.pack(side='right', padx=(0, 10))
        self.tr.append((b, 'lang_btn'))

        # painel de vidro principal (o conteúdo de cada aba entra em self.main)
        self.card = g.Panel(main, radius=30, bg=BG)
        self.card.pack(fill='both', expand=True)
        self.main = P = self.card.inner

        body = tk.Frame(P, bg=PANEL)
        left = tk.Frame(body, bg=PANEL)
        left.pack(side='left', fill='both', expand=True)
        right = tk.Frame(body, bg=PANEL)
        right.pack(side='left', fill='both', expand=True, padx=(22, 0))
        for parent, k in ((left, 'h_team'), (right, 'h_outfit')):
            x = self.section(parent, k)
            x.pack(anchor='w', padx=8, pady=(0, 6))
        self.teams = self.mklist(left)
        self.teams.pack(fill='both', expand=True)
        self.outs = self.mklist(right)
        self.outs.pack(fill='both', expand=True)
        self.fill_outs()
        self.refresh_teams(0)
        self.body = body

        # abas QUADRA e BOLA (lista de arquivos para instalar em mods\)
        self.pickers = {}
        self.court_busy = False
        for key, title, mod, get in (('quadra', 'h_court', court, court.courts),
                                     ('bola', 'h_ball', ball, ball.balls)):
            fr = tk.Frame(P, bg=PANEL)
            self.section(fr, title).pack(anchor='w', padx=8, pady=(0, 6))
            lbx = self.mklist(fr)
            lbx.pack(fill='both', expand=True)
            self.pickers[key] = {'frame': fr, 'lb': lbx, 'mod': mod, 'get': get, 'list': []}
            lbx.bind('<Return>', lambda e: (self.apply_court(), 'break')[1])
            lbx.bind('<space>', lambda e: (self.apply_court(), 'break')[1])
            lbx.bind('<Double-Button-1>', lambda e: self.apply_court())
            lbx.bind('<Key>', lambda e, k=key: self.jump(k, e))
        self.refresh_courts()
        self.build_creator(P)

        # barra de baixo em pílula: botão vermelho + mensagem
        bar = g.Panel(main, radius=32, pad=12, height=64, bg=BG)
        bar.pack(fill='x', pady=(14, 0))
        self.apply_btn = g.Pill(bar.inner, text=T('btn_apply'), kind='primary', command=self.apply,
                                icon='', bg=PANEL)
        self.apply_btn.pack(side='left')
        self.status = tk.StringVar()
        tk.Label(bar.inner, textvariable=self.status, font=(UI, 11), fg=FG, bg=PANEL,
                 wraplength=720, justify='left', anchor='w').pack(side='left', fill='x', padx=18)
        self.help = tk.StringVar()
        tk.Label(main, textvariable=self.help, font=SMALL, fg=DIM, bg=BG).pack(pady=(10, 0))
        nxt = {'roupas': 'quadra', 'quadra': 'bola', 'bola': 'criar', 'criar': 'roupas'}
        r.bind_all('<Control-s>', lambda e: (self.apply() if self.mode == 'criar' else None, 'break')[1])
        r.bind_all('<Tab>', lambda e: (self.set_mode(nxt[self.mode]), 'break')[1])
        self.set_mode('roupas', focus=False)

        self.teams.bind('<<ListboxSelect>>', lambda e: self.sync_outs())
        self.teams.bind('<Return>', lambda e: self.to_outs())
        self.teams.bind('<Right>', lambda e: self.to_outs())
        self.teams.bind('<Double-Button-1>', lambda e: self.to_outs())
        self.outs.bind('<Return>', lambda e: self.pick())
        self.outs.bind('<Right>', lambda e: self.pick())
        self.outs.bind('<ButtonRelease-1>', lambda e: self.pick())
        self.outs.bind('<Left>', lambda e: self.to_teams())
        for wdg in (self.teams, self.outs):
            wdg.bind('<space>', lambda e: (self.apply(), 'break')[1])
        r.bind('<Escape>', lambda e: self.esc())

        self.set_status(T('st_search_game'))
        self.bg = '--bg' in sys.argv  # started by the launcher: stay hidden until F8
        if self.bg:
            r.withdraw()
            self.visible = False
        else:
            self.visible = True
            r.after(200, self.show)
        threading.Thread(target=self.hotkey_loop, daemon=True).start()
        threading.Thread(target=self.poll_loop, daemon=True).start()
        threading.Thread(target=self.warm_loop, daemon=True).start()
        threading.Thread(target=self.watch_game, daemon=True).start()
        threading.Thread(target=self.warm_names, daemon=True).start()
        threading.Thread(target=self.pad_loop, daemon=True).start()

    # ---------- peças da interface
    @staticmethod
    def side_items():
        icons = {'roupas': '', 'quadra': '', 'bola': '', 'criar': ''}
        return [(k, icons[k], T('tab_' + k)) for k in ('roupas', 'quadra', 'bola', 'criar')]

    def section(self, parent, key):
        """Título pequeno de seção (vermelho claro) que troca de idioma."""
        x = self.tk.Label(parent, text=T(key), font=(UI, 10, 'bold'), fg=LABEL, bg=PANEL)
        self.tr.append((x, key))
        return x

    def mklist(self, parent, height=None):
        return g.GlassList(parent, bg=PANEL, height=height, font=FONT)

    # ---------- idioma
    def flip_lang(self):
        lang.set_lang('pt' if lang.LANG == 'en' else 'en')
        for w, k in self.tr:
            w.config(text=T(k))
        for p in self.pickers.values():
            p['list'] = []
        self.side.set_items(self.side_items())
        self.fill_outs()
        self.refresh_teams()
        self.cr_draw()
        self.cr_fill()
        self.set_mode(self.mode, focus=False)
        self.set_status(T('st_lang'))

    def fill_outs(self):
        self.outs.delete(0, 'end')
        for n in self.names:
            self.outs.insert('end', T('orig_outfit') if n == menu.ORIGINAL else n)

    # ---------- lists
    def team_label(self, code, name):
        c = self.choice[code]
        c = T('orig_short') if c == menu.ORIGINAL else c.split(' - ', 1)[-1]
        return f'{name}   ·   {c}'

    def refresh_teams(self, sel=None):
        cur = sel if sel is not None else (self.teams.curselection() or (0,))[0]
        self.teams.delete(0, 'end')
        self.teams.insert('end', T('all_teams'))
        for code, name in self.team_list():
            self.teams.insert('end', self.team_label(code, name))
        self.teams.selection_clear(0, 'end')
        self.teams.selection_set(cur)
        self.teams.activate(cur)
        self.teams.see(cur)
        self.sync_outs()

    def current_team(self):
        i = (self.teams.curselection() or (0,))[0]
        return None if i == 0 else menu.ALL_TEAMS[i - 1][0]

    @staticmethod
    def team_list():
        """Times da NBA e, no fim, os 2 trajes dos clássicos/All-Time (nome no idioma do menu)."""
        return menu.TEAMS + [(c, T(c)) for c, _, _ in menu.ERA]

    def sync_outs(self):
        code = self.current_team()
        name = self.choice[code] if code else None
        self.outs.selection_clear(0, 'end')
        if name in self.names:
            i = self.names.index(name)
            self.outs.selection_set(i)
            self.outs.activate(i)
            self.outs.see(i)

    def to_outs(self):
        self.outs.focus_set()
        if not self.outs.curselection():
            self.outs.selection_set(0)
            self.outs.activate(0)
        return 'break'

    def to_teams(self):
        self.teams.focus_set()
        return 'break'

    def pick(self):
        sel = self.outs.curselection()
        if not sel:
            return 'break'
        name = self.names[sel[0]]
        code = self.current_team()
        for c in ([code] if code else list(self.choice)):
            self.choice[c] = name
        self.dirty = True
        self.save()
        self.refresh_teams()
        self.teams.focus_set()
        self.set_status(T('st_changed'))
        return 'break'

    def save(self):
        import json
        with open(menu.CONFIG, 'w', encoding='utf-8') as f:
            json.dump(self.choice, f, indent=1, ensure_ascii=False)

    # ---------- quadra
    def tab_lists(self):
        m = self.mode
        return ([self.cr_slots, self.cr_res] if m == 'criar' else
                [self.pickers[m]['lb']] if m in self.pickers else [self.teams, self.outs])

    def animate_in(self, lists):
        """Título entra deslizando + listas aparecem subindo (leve: só redesenho de canvas)."""
        lbl = self.title_lbl

        def step(e):
            lbl.pack_configure(padx=(round(18 * (1 - e)), 0))
            lbl.config(fg=g.mix(g.FAINT, FG, e))
        g.tween(lbl, 'in', 280, step)
        for lb in lists:
            lb.fade_in()

    def set_mode(self, mode, focus=True):
        changed = mode != self.mode
        self.mode = mode
        self.side.select(mode)
        self.title.set(T('tab_' + mode))
        if changed:
            self.root.after_idle(lambda: self.animate_in(self.tab_lists()))
        self.body.pack_forget()
        self.cr_frame.pack_forget()
        for p in self.pickers.values():
            p['frame'].pack_forget()
        if mode == 'criar':
            self.cr_frame.pack(fill='both', expand=True)
            self.apply_btn.config(text=T('btn_save'))
            self.help.set(T('help_criar', k=HOTKEY_NAME) + '\n' + T('help_pad'))
            if focus:
                self.cr_slots.focus_set()
        elif mode in self.pickers:
            p = self.pickers[mode]
            p['frame'].pack(fill='both', expand=True)
            self.apply_btn.config(text=T('btn_install', what=T('n_' + mode)))
            self.help.set(T('help_pick', k=HOTKEY_NAME) + '\n' + T('help_pad'))
            self.refresh_courts()
            if focus:
                p['lb'].focus_set()
        else:
            self.body.pack(fill='both', expand=True)
            self.apply_btn.config(text=T('btn_apply'))
            self.help.set(T('help_roupas', k=HOTKEY_NAME) + '\n' + T('help_pad'))
            if focus:
                self.teams.focus_set()

    def jump(self, key, e):
        """Typing a letter jumps to the next item that starts with it."""
        ch = (e.char or '').lower()
        if not ch.isalnum():
            return
        p = self.pickers[key]
        lbx, n = p['lb'], len(p['list'])
        start = ((lbx.curselection() or (-1,))[0] + 1)
        for j in range(n):
            i = (start + j) % n
            if p['list'][i][0].lower().startswith(ch):
                lbx.selection_clear(0, 'end')
                lbx.selection_set(i)
                lbx.activate(i)
                lbx.see(i)
                break
        return 'break'

    def refresh_courts(self):
        for key, p in self.pickers.items():
            if key != self.mode and p['list']:
                continue
            p['list'] = p['get']()
            cur = p['mod'].current()
            sel = 0
            rows = []
            for i, (label, folder) in enumerate(p['list']):
                mark = '   ·   ' + T('installed_mark') if folder == cur else ''
                if folder is None:
                    label = T('orig_ball' if key == 'bola' else 'orig_court')
                rows.append(label + mark)
                if folder == cur:
                    sel = i
            p['lb'].delete(0, 'end')
            p['lb'].insert('end', *rows)
            p['lb'].selection_set(sel)
            p['lb'].activate(sel)
            p['lb'].see(sel)

    def apply_court(self):
        if self.court_busy or self.mode not in self.pickers:
            return
        p = self.pickers[self.mode]
        sel = p['lb'].curselection()
        if not sel:
            return
        label, folder = p['list'][sel[0]]
        mod, noun = p['mod'], T('N_' + self.mode)
        if folder is None:
            label = T('orig_ball' if self.mode == 'bola' else 'orig_court')
        self.court_busy = True
        self.apply_btn.config(state='disabled')
        self.set_status(T('st_installing', label=label))

        def work():
            err = ''
            try:
                mod.install(folder)
            except Exception as e:
                err = f'{type(e).__name__}: {e}'

            def done():
                self.court_busy = False
                self.apply_btn.config(state='normal')
                self.refresh_courts()
                if err:
                    self.set_status(T('st_fail', e=err))
                else:
                    self.set_status(T('st_installed', noun=noun, label=label))
            self.root.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    # ---------- criar roupa
    def build_creator(self, r):
        tk = self.tk
        fr = self.cr_frame = tk.Frame(r, bg=PANEL)
        top = tk.Frame(fr, bg=PANEL)
        top.pack(fill='x', pady=(0, 4))
        self.section(top, 'h_name').pack(side='left', padx=(8, 0))
        box, self.cr_name = g.field(top, bg=PANEL, font=FONT, icon='')
        box.pack(side='left', fill='x', expand=True, padx=(14, 0))
        self.cr_del = g.Pill(top, text=T('btn_delete'), icon='', kind='danger',
                             command=self.cr_delete, bg=PANEL)
        self.cr_del.pack(side='left', padx=(10, 0))
        self.tr.append((self.cr_del, 'btn_delete'))
        self.cr_mode = tk.StringVar()  # "Novo traje" / "Editando: ..." + quantos salvos
        tk.Label(fr, textvariable=self.cr_mode, font=SMALL, fg=DIM, bg=PANEL, anchor='w').pack(
            fill='x', padx=8, pady=(4, 10))
        body = tk.Frame(fr, bg=PANEL)
        body.pack(fill='both', expand=True)
        left = tk.Frame(body, bg=PANEL)
        left.pack(side='left', fill='both', expand=True)
        right = tk.Frame(body, bg=PANEL)
        right.pack(side='left', fill='both', expand=True, padx=(22, 0))
        self.section(left, 'h_parts').pack(anchor='w', padx=8, pady=(0, 6))
        self.cr_slots = self.mklist(left, height=8)
        self.cr_slots.pack(fill='x')
        self.cr_info = tk.StringVar()
        tk.Label(left, textvariable=self.cr_info, font=SMALL, fg=DIM, bg=PANEL, justify='left',
                 wraplength=420, anchor='nw').pack(fill='both', expand=True, padx=8, pady=(10, 0))
        self.cr_title = tk.StringVar(value='PEÇAS')
        tk.Label(right, textvariable=self.cr_title, font=(UI, 10, 'bold'), fg=LABEL, bg=PANEL).pack(
            anchor='w', padx=8, pady=(0, 6))
        box, self.cr_search = g.field(right, bg=PANEL, font=FONT, icon='')
        box.pack(fill='x', pady=(0, 8))
        self.cr_res = self.mklist(right)
        self.cr_res.pack(fill='both', expand=True)

        self.cr = {}          # traje em edição
        self.cr_edit = None   # nome (chave) do traje pronto que está sendo editado; None = novo
        self.cr_del_armed = None  # deletar pede 2 cliques
        self.cr_items = []    # [(texto, valor)] da lista da direita
        self.cr_after = None
        s, q, res = self.cr_slots, self.cr_search, self.cr_res
        s.bind('<<ListboxSelect>>', lambda e: self.cr_fill(reset=True))
        for k in ('<Right>', '<Return>'):
            s.bind(k, lambda e: (q.focus_set(), 'break')[1])
        for k in ('<Delete>', '<BackSpace>'):
            s.bind(k, lambda e: (self.cr_clear(), 'break')[1])
        s.bind('<Key>', self.cr_type)
        q.bind('<KeyRelease>', self.cr_query)
        for k in ('<Down>', '<Return>'):
            q.bind(k, lambda e: (self.cr_to_res(), 'break')[1])
        res.bind('<Return>', lambda e: (self.cr_choose(), 'break')[1])
        res.bind('<Double-Button-1>', lambda e: self.cr_choose())
        res.bind('<Left>', lambda e: (s.focus_set(), 'break')[1])
        res.bind('<Up>', lambda e: (q.focus_set(), 'break')[1]
                 if (res.curselection() or (0,))[0] == 0 else None)
        self.cr_name.bind('<Return>', lambda e: (s.focus_set(), 'break')[1])
        self.cr_draw(0)

    def cr_slot(self):
        i = (self.cr_slots.curselection() or (0,))[0]
        return wardrobe.SLOTS[i][0]

    def cr_value(self, key):
        v = self.cr.get(key)
        if key == 'base':
            return ''
        if key == 'acc':
            return T('v_items', n=len(v)) if v else '—'
        if key == 'tenis':
            return wardrobe.shoe_name(v) if v is not None else T('v_player')
        if key == 'tenis_cor':
            return v or T('v_default')
        return nice(v) if v else '—'

    def cr_draw(self, sel=None):
        cur = sel if sel is not None else (self.cr_slots.curselection() or (0,))[0]
        self.cr_slots.delete(0, 'end')
        for key, _ in wardrobe.SLOTS:
            label = T('slot_' + key)
            v = self.cr_value(key)
            self.cr_slots.insert('end', f'{label}' + (f'   ·   {v}' if v else '   ›'))
        self.cr_slots.selection_set(cur)
        self.cr_slots.activate(cur)
        lines = []
        for key, _ in wardrobe.SLOTS[1:]:
            label = T('slot_' + key)
            v = self.cr.get(key)
            if key == 'acc':
                v = ', '.join(nice(x) for x in v) if v else None
            elif key in ('top', 'bottom', 'under', 'bag') and v:
                v = nice(v)
            elif key == 'tenis' and v is not None:
                v = f'{wardrobe.shoe_name(v)} ({v})'
            if v:
                lines.append(f'{label}: {v}')
        self.cr_info.set('\n'.join(lines) or T('info_empty'))
        n = len(self.trajes)
        self.cr_mode.set((T('mode_edit', k=self.cr_edit) if self.cr_edit else T('mode_new'))
                         + '   ·   ' + T('n_saved', n=n))
        self.cr_del.config(state='normal' if self.cr_edit else 'disabled')

    def cr_fill(self, reset=False):
        key = self.cr_slot()
        label = T('slot_' + key)
        if reset:
            self.cr_search.delete(0, 'end')
        q = self.cr_search.get()
        if key == 'base':
            items = [(T('it_new'), '')] + \
                    [(n, n) for n in self.trajes if all(w in n.lower() for w in q.lower().split())]
        elif key == 'tenis':
            items = [(T('it_noshoe'), None)] + \
                    [(f'{n}   ({c} {T("cores")})', i) for n, c, i in wardrobe.shoes()
                     if all(w in n.lower() for w in q.lower().split())]
        elif key == 'tenis_cor':
            if self.cr.get('tenis') is None:
                items = [(T('it_pickshoe'), None)]
            else:
                items = [(T('it_defcolor'), None)] + \
                        [x for x in wardrobe.colorways(self.cr['tenis'])
                         if all(w in x[0].lower() for w in q.lower().split())]
        else:
            names = wardrobe.items(key)
            found = wardrobe.search(names, q)
            have = self.cr.get('acc') or [] if key == 'acc' else [self.cr.get(key)]
            seen = {}

            def nm(n):  # nome legível; repetidos ganham (2), (3)...
                t = nice(n)
                seen[t] = seen.get(t, 0) + 1
                return t if seen[t] == 1 else f'{t}  ({seen[t]})'
            items = [('✓  ' + nm(n), n) for n in have if n] if key == 'acc' else []
            items += [(('✓  ' if n in have else '') + nm(n), n) for n in found if not (key == 'acc' and n in have)]
            if key != 'acc' and self.cr.get(key):
                items.insert(0, (T('it_remove'), None))
            n = f'{len(names):,}'.replace(',', '.' if lang.LANG == 'pt' else ',')
            label += f'  ({T("n_pieces", n=n)}' + (T('showing', n=600) if len(found) >= 600 else '') + ')'
        self.cr_title.set(label.upper() if key == 'base' else label)
        self.cr_items = items
        self.cr_res.delete(0, 'end')
        for t, _ in items:
            self.cr_res.insert('end', t)

    def cr_type(self, e):
        """Digitar com a lista de partes focada já começa a busca."""
        if e.char and e.char.isprintable() and e.char != ' ' and not (e.state & 4):
            self.cr_search.focus_set()
            self.cr_search.insert('end', e.char)
            self.cr_query()
            return 'break'

    def cr_query(self, e=None):
        if e is not None and e.keysym in ('Down', 'Return', 'Up', 'Escape', 'Tab'):
            return
        if self.cr_after:
            self.root.after_cancel(self.cr_after)
        self.cr_after = self.root.after(150, self.cr_fill)

    def cr_to_res(self):
        if not self.cr_items:
            return
        self.cr_res.focus_set()
        self.cr_res.selection_clear(0, 'end')
        self.cr_res.selection_set(0)
        self.cr_res.activate(0)
        self.cr_res.see(0)

    def cr_clear(self):
        key = self.cr_slot()
        self.cr.pop(key, None)
        if key == 'tenis':
            self.cr.pop('tenis_cor', None)
        self.cr_draw()
        self.cr_fill()

    def cr_choose(self):
        sel = self.cr_res.curselection()
        if not sel:
            return
        text, val = self.cr_items[sel[0]]
        key = self.cr_slot()
        i = (self.cr_slots.curselection() or (0,))[0]
        nxt = i
        if key == 'base':
            self.cr_del_armed = None
            self.cr_name.delete(0, 'end')
            if not val:  # novo traje em branco
                self.cr, self.cr_edit = {}, None
                self.set_status(T('st_new'))
            else:
                t = self.trajes.get(val) or {}
                self.cr = {k: (list(v) if isinstance(v, list) else v) for k, v in t.items()}
                if isinstance(self.cr.get('acc'), str):
                    self.cr['acc'] = [self.cr['acc']]
                self.cr_edit = val
                self.cr_name.insert(0, wardrobe.strip_num(val))
                self.set_status(T('st_loaded'))
            nxt = 1
        elif key == 'acc':
            acc = self.cr.setdefault('acc', [])
            pair = wardrobe.partner(val)
            if val in acc:
                acc[:] = [a for a in acc if a not in (val, pair)]
            else:
                acc += [x for x in (val, pair) if x and x not in acc]
            if not acc:
                self.cr.pop('acc')
            self.cr_draw(i)
            self.cr_fill()
            self.cr_res.selection_set(min(sel[0], self.cr_res.size() - 1))
            self.cr_res.activate(min(sel[0], self.cr_res.size() - 1))
            self.cr_res.see(sel[0])
            return  # fica na lista para escolher mais acessórios
        elif key == 'tenis_cor' and self.cr.get('tenis') is None:
            return
        else:
            if val is None:
                self.cr.pop(key, None)
            else:
                self.cr[key] = val
            if key == 'tenis':
                self.cr.pop('tenis_cor', None)
                nxt = i + 1 if val is not None else i
            else:
                nxt = min(i + 1, len(wardrobe.SLOTS) - 1) if key in ('top', 'bottom') else i
        self.cr_draw(nxt)
        self.cr_slots.focus_set()
        self.cr_fill(reset=True)

    def cr_save(self):
        import json
        name = self.cr_name.get().strip()
        if not name:
            self.set_status(T('st_need_name'))
            self.cr_name.focus_set()
            return
        if not self.cr.get('top') or not self.cr.get('bottom'):
            self.set_status(T('st_need_parts'))
            return
        try:
            raw = menu.load_json(menu.TRAJES, {})
        except ValueError:
            self.set_status(T('st_save_err'))
            return
        out = {}
        for k in ('top', 'bottom', 'under', 'bag', 'acc', 'tenis', 'tenis_cor'):
            if self.cr.get(k) not in (None, '', []):
                out[k] = self.cr[k]
        old = self.cr_edit if self.cr_edit in raw else None
        if old:  # editando: grava por cima, mesmo número e mesmo lugar na lista
            key = wardrobe.renamed(old, name)
            raw = {(key if k == old else k): (out if k == old else v) for k, v in raw.items()}
        else:
            key = wardrobe.next_name({k: v for k, v in raw.items() if not k.startswith('_')}, name)
            raw[key] = out
        self.write_trajes(raw)
        if old and key != old:  # renomeou: os times que usavam o traje continuam com ele
            for c, n in self.choice.items():
                if n == old:
                    self.choice[c] = key
            self.save()
        self.cr_edit = key
        self.reload_trajes()
        self.cr_name.delete(0, 'end')
        self.cr_name.insert(0, wardrobe.strip_num(key))
        self.cr_draw()
        self.cr_fill()
        self.set_status(T('st_updated' if old else 'st_saved', k=key))

    def write_trajes(self, raw):
        import json
        tmp = menu.TRAJES + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(raw, f, indent=1, ensure_ascii=False)
        os.replace(tmp, menu.TRAJES)

    def cr_delete(self):
        key = self.cr_edit
        if not key:
            self.set_status(T('st_del_none'))
            return
        if self.cr_del_armed != key:  # 1º clique só pede confirmação
            self.cr_del_armed = key
            self.set_status(T('st_del_confirm', k=key))
            self.cr_del.config(fg='#ffffff', bg=g.SEL_ON)
            self.root.after(5000, self.cr_disarm)
            return
        self.cr_disarm()
        try:
            raw = menu.load_json(menu.TRAJES, {})
        except ValueError:
            self.set_status(T('st_save_err'))
            return
        raw.pop(key, None)
        self.write_trajes(raw)
        used = [c for c, n in self.choice.items() if n == key]
        for c in used:
            self.choice[c] = menu.ORIGINAL
        if used:
            self.save()
        self.cr, self.cr_edit = {}, None
        self.cr_name.delete(0, 'end')
        self.reload_trajes()
        self.cr_draw(0)
        self.cr_fill(reset=True)
        self.set_status(T('st_deleted', k=key, n=len(used)))

    def cr_disarm(self):
        self.cr_del_armed = None
        self.cr_del.config(fg=None, bg=None)

    # ---------- apply
    def apply(self):
        if self.mode == 'criar':
            return self.cr_save()
        if self.mode in self.pickers:
            return self.apply_court()
        if str(self.apply_btn['state']) == 'disabled':
            return
        self.apply_btn.config(state='disabled')
        if not self.ready:
            self.set_status(T('st_working_first'))
        else:
            self.set_status(T('st_working'))
        spec = {c: (tuple(menu.pieces_of(self.trajes[n]))
                    if n in self.trajes else None)
                for c, n in self.choice.items()}
        core = {menu.ERA_HASH[c]: spec.pop(c) for c in list(spec) if c in menu.ERA_HASH}
        choice = dict(self.choice)

        def work():
            err, msg = '', ''
            try:
                with self.lock:
                    mem_set.apply_live(spec, core)
                    self.ready = True
                msg = T('st_done')
                shoes = shoe_team.from_trajes(choice, self.trajes)
                if any(shoes.values()) or os.path.exists(shoe_team.BACKUP):
                    self.root.after(0, lambda: self.set_status(
                        T('st_shoes_now')))
                    try:
                        with self.lock:
                            rep = shoe_team.apply(shoes)
                        log('tenis:', rep)
                        if rep:
                            msg += T('msg_shoes', r='; '.join(rep))
                    except (Exception, SystemExit) as e:
                        log('tenis erro:', repr(e))
                        msg += T('msg_shoes_fail', e=e)
                try:
                    data = menu.build(choice, self.trajes)
                    menu.uninstall() if data is None else menu.install(data)
                except Exception as e:
                    msg += T('msg_file_fail', e=e)
            except SystemExit as e:
                err = str(e)
            except Exception as e:
                err = f'{type(e).__name__}: {e}'

            def done():
                self.apply_btn.config(state='normal')
                if err:
                    self.set_status(T('st_fail', e=err))
                else:
                    self.dirty = False
                    self.set_status(msg)
            self.root.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    def watch_game(self):
        """Fecha o overlay sozinho quando o jogo fecha (depois de ter sido visto aberto)."""
        seen, gone = False, 0
        start = time.time()
        while True:
            try:
                find_pid()
                seen, gone = True, 0
            except SystemExit:
                gone += 1
                # launcher mode: give up if the game never opened (e.g. cancelled in Steam)
                if (seen and gone >= 3) or (self.bg and not seen and time.time() - start > 600):
                    self.root.after(0, self.quit)
                    return
            time.sleep(10)

    def warm_loop(self):
        while not self.ready:
            try:
                find_pid()  # SystemExit while the game is closed
                with self.lock:
                    if not self.ready:
                        self.root.after(0, lambda: self.set_status(
                            T('st_preparing')))
                        t0 = time.time()
                        try:  # one memory pass for clothes + players + shoes
                            shoe_team.warm_all(shoe_team.from_trajes(self.choice, self.trajes))
                        except (Exception, SystemExit) as e:
                            log('warm_all:', repr(e))
                        mem_set.warm()  # instant if warm_all found the clothes
                        log(f'pronto em {time.time() - t0:.0f}s')
                        self.ready = True
                self.root.after(0, lambda: self.set_status(
                    T('st_ready', k=HOTKEY_NAME)))
                threading.Thread(target=self.auto_shoes, daemon=True).start()
                return
            except SystemExit:
                self.root.after(0, lambda: self.set_status(
                    T('st_closed', k=HOTKEY_NAME)))
            except Exception as e:
                msg = f'{type(e).__name__}: {e}'
                self.root.after(0, lambda: self.set_status(T('st_prep_err', e=msg)))
            time.sleep(15)

    def auto_shoes(self):
        """Shoes live only in game memory, so they are lost when the game closes.
        When the game is found, put back the shoes of the saved outfits by itself."""
        for _ in range(10):
            shoes = shoe_team.from_trajes(self.choice, self.trajes)
            if not any(shoes.values()):
                return
            try:
                with self.lock:
                    rep = shoe_team.apply(shoes)
                log('tenis auto:', rep)
                if rep:
                    self.root.after(0, lambda: self.set_status(
                        T('st_auto_shoes', r='; '.join(rep))))
                return
            except (Exception, SystemExit) as e:
                log('tenis auto erro:', repr(e))
                time.sleep(60)  # player list may not be loaded yet

    # ---------- show / hide
    def set_status(self, s):
        self.status.set(s)

    def esc(self):
        f = self.root.focus_get()
        if f is self.outs:
            self.to_teams()
        elif self.mode == 'criar' and f in (self.cr_search, self.cr_res, self.cr_name):
            self.cr_slots.focus_set()
        else:
            self.hide()

    def focus_self(self):
        self.root.lift()
        self.root.attributes('-topmost', True)
        try:
            bring_to_front(u32.GetAncestor(self.root.winfo_id(), 2))  # GA_ROOT = real window
        except Exception:
            pass
        self.root.focus_force()
        if self.mode == 'criar':
            self.cr_slots.focus_set()
        else:
            (self.pickers[self.mode]['lb'] if self.mode in self.pickers else self.teams).focus_set()

    def reload_trajes(self):
        """Le o trajes.json de novo se mudou (para criar trajes com o jogo aberto)."""
        try:
            m = os.path.getmtime(menu.TRAJES)
        except OSError:
            return
        if m == getattr(self, '_trajes_mtime', None):
            return
        first = not hasattr(self, '_trajes_mtime')
        self._trajes_mtime = m
        if first:
            return
        try:
            tr = {k: v for k, v in menu.load_json(menu.TRAJES, {}).items() if not k.startswith('_')}
        except ValueError:
            self.set_status(T('st_trajes_err'))
            return
        self.trajes = tr
        self.names = [menu.ORIGINAL] + list(tr)
        self.fill_outs()
        self.choice = {c: (n if n in self.names else menu.ORIGINAL) for c, n in self.choice.items()}
        self.refresh_teams()
        self.sync_outs()
        self.set_status(T('st_list_updated', n=len(tr)))

    def show(self):
        self.reload_trajes()
        self.root.deiconify()
        self.visible = True
        if not getattr(self, '_glass_done', False):
            self.root.update_idletasks()
            try:
                apply_glass(u32.GetAncestor(self.root.winfo_id(), 2))
            except Exception as e:
                log('vidro erro:', repr(e))
            self._glass_done = True
        self.root.after(50, self.focus_self)
        self.root.after(30, lambda: self.animate_in(self.tab_lists()))

    def hide(self):
        self.root.withdraw()
        self.visible = False
        h = game_hwnd()
        if h:
            u32.SetForegroundWindow(h)

    def toggle(self):
        self.hide() if self.visible else self.show()

    def request_toggle(self, src):
        now = time.time()
        if now - getattr(self, '_last_toggle', 0) < 0.4:  # F8 can arrive by both paths
            return
        self._last_toggle = now
        log('F8 via', src, '; visivel=', self.visible, '; fg=', describe(u32.GetForegroundWindow()))
        self.root.after(0, self.toggle)

    def poll_loop(self):
        """The game blocks Windows hotkeys while it has focus, so also read the
        key state directly."""
        u32.GetAsyncKeyState.restype = ctypes.c_short
        down = False
        while True:
            pressed = bool(u32.GetAsyncKeyState(HOTKEY_VK) & 0x8000)
            if pressed and not down:
                self.request_toggle('teclado')
            down = pressed
            time.sleep(0.03)

    def warm_names(self):
        """Prepara a busca por nome legível em segundo plano (~2 s), para a 1ª busca não travar."""
        time.sleep(3)
        try:  # só com o menu fechado e em pedaços, para não roubar quadros da animação
            for slot in ('top', 'bottom', 'under', 'bag', 'acc'):
                for i, n in enumerate(wardrobe.items(slot)):
                    while self.visible:
                        time.sleep(0.25)
                    item_names.search_text(n)
                    nice(n)
                    if i % 64 == 0:
                        time.sleep(0.003)
        except Exception as e:
            log('nomes:', repr(e))

    # ---------- controle (XInput: Xbox e compatíveis; PS5/PS4 via Steam Input)
    PAD_BTN = {0x0001: 'Up', 0x0002: 'Down', 0x0004: 'Left', 0x0008: 'Right', 0x1000: 'A',
               0x2000: 'B', 0x4000: 'X', 0x8000: 'Y', 0x0100: 'LB', 0x0200: 'RB'}
    PAD_TOGGLE = 0x0010 | 0x0020  # Menu + Exibir (Start + Back) juntos

    def pad_loop(self):
        """Lê o controle direto (sem instalar nada). Menu+Exibir abre/fecha; com o menu aberto
        o direcional/analógico navega, A escolhe, B volta, X aplica, LB/RB trocam de aba."""
        try:
            xi = ctypes.WinDLL('xinput1_4')
        except OSError:
            try:
                xi = ctypes.WinDLL('xinput9_1_0')
            except OSError:
                log('controle: XInput não encontrado')
                return

        class STATE(ctypes.Structure):
            _fields_ = [('packet', wt.DWORD), ('buttons', wt.WORD), ('lt', ctypes.c_ubyte),
                        ('rt', ctypes.c_ubyte), ('lx', ctypes.c_short), ('ly', ctypes.c_short),
                        ('rx', ctypes.c_short), ('ry', ctypes.c_short)]
        st = STATE()
        prev, combo, held = 0, False, {}  # held: botão -> hora da próxima repetição
        idle = [0] * 4  # controles desconectados: só testa de novo a cada ~2 s
        while True:
            now = time.time()
            btn = 0
            for i in range(4):
                if idle[i] > now:
                    continue
                if xi.XInputGetState(i, ctypes.byref(st)) != 0:
                    idle[i] = now + 2
                    continue
                b = st.buttons
                dz = 16000  # analógico esquerdo vira direcional
                b |= (0x0001 if st.ly > dz else 0) | (0x0002 if st.ly < -dz else 0)
                b |= (0x0004 if st.lx < -dz else 0) | (0x0008 if st.lx > dz else 0)
                btn |= b
            if btn & self.PAD_TOGGLE == self.PAD_TOGGLE:
                if not combo:
                    combo = True
                    self.request_toggle('controle')
            else:
                combo = False
            if self.visible and not combo:
                for mask, name in self.PAD_BTN.items():
                    if btn & mask and not prev & mask:
                        held[name] = now + 0.35
                        self.root.after(0, lambda n=name: self.pad_press(n))
                    elif btn & mask and name in ('Up', 'Down', 'Left', 'Right') and now >= held.get(name, 9e9):
                        held[name] = now + 0.06  # segurar = rolar a lista
                        self.root.after(0, lambda n=name: self.pad_press(n))
            prev = btn
            time.sleep(0.016)

    def pad_press(self, name):
        if not self.visible:
            return
        try:
            f = self.root.focus_get()
        except (KeyError, self.tk.TclError):
            f = None
        if f is None:  # janela sem foco (jogo na frente): age na lista da aba atual
            self.focus_self()
            f = self.cr_slots if self.mode == 'criar' else (
                self.pickers[self.mode]['lb'] if self.mode in self.pickers else self.teams)
        order = ['roupas', 'quadra', 'bola', 'criar']
        if name in ('LB', 'RB'):
            i = order.index(self.mode) + (1 if name == 'RB' else -1)
            self.set_mode(order[i % 4], focus=True)
            return
        if name == 'B':
            self.esc()
            return
        if name == 'X':
            if self.mode in self.pickers:
                self.apply_court()
            else:
                self.apply()
            return
        if name == 'Y':
            self.flip_lang()
            return
        crs = self.mode == 'criar'
        if crs and f is self.cr_slots and name in ('A', 'Right'):
            self.cr_to_res()  # no controle não dá para digitar: pula a busca
            return
        if crs and f is self.cr_search and name in ('Left', 'Up'):
            self.cr_slots.focus_set()
            return
        ev = {'A': '<Return>'}.get(name, f'<{name}>')
        try:
            f.event_generate(ev)
        except self.tk.TclError:
            pass

    def hotkey_loop(self):
        log('overlay iniciado')
        if not u32.RegisterHotKey(None, 1, 0x4000, HOTKEY_VK):  # MOD_NOREPEAT
            log('RegisterHotKey falhou', ctypes.get_last_error())  # poll_loop still works
            return
        msg = wt.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312:  # WM_HOTKEY
                self.request_toggle('atalho')

    def quit(self):
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    # uma instancia so
    k32.CreateMutexW.restype = wt.HANDLE
    global _mutex
    _mutex = k32.CreateMutexW(None, False, 'BlacktopStudio_NBA2K26')
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    try:  # PC novo: pega o arquivo base de roupas do próprio jogo
        import first_run
        if first_run.ensure():
            log('primeira vez: arquivo de roupas extraído do jogo')
    except (Exception, SystemExit) as e:
        log('first_run:', repr(e))
    Overlay().run()


if __name__ == '__main__':
    main()
