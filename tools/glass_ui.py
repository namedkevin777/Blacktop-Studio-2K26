"""Componentes de interface "vidro" (estilo visionOS) para tkinter, sem bibliotecas extras.

Como o vidro funciona: a janela usa o fundo acrylic do Windows 11. Preto puro (#000000) vira
o vidro desfocado e as outras cores são SOMADAS a ele, então um cinza escuro aparece como um
vidro mais claro (painel), e o vermelho aparece como vidro vermelho. Por isso as bordas
arredondadas são suavizadas misturando a cor com o fundo de trás (preto = vidro).

- rrect(...)        retângulo arredondado com cantos suavizados (anti-aliasing)
- Panel             painel de vidro arredondado com um Frame dentro (.inner)
- GlassList         lista no lugar do tk.Listbox (mesmos métodos que o overlay usa)
- Pill              botão em pílula (config(text=, state=, fg=, bg=), ['state'])
- field(...)        campo de texto (tk.Entry) dentro de uma pílula
- Sidebar           barra lateral vertical com ícones (Segoe Fluent Icons)
"""
import time
import tkinter as tk
import tkinter.font as tkfont

# ---------- cores (sobre o vidro: cores são somadas ao fundo desfocado)
GLASS = '#000000'      # vidro puro
PANEL = '#121214'      # painel (vidro um pouco mais claro que o fundo)
RIM = '#2c2c31'        # filete na borda dos painéis
RIM_TOP = '#55555c'    # brilho da borda de cima
RAISED = '#232327'     # pílulas, campos, linhas sob o mouse
SEL_ON = '#e0160b'     # item escolhido (lista com foco) — vermelho vivo
SEL_OFF = '#2b2b30'    # item escolhido (lista sem foco)
ACC = '#ff1f12'
ACC_HI = '#ff3a2e'
ACC_DIM = '#4a0a06'
FG = '#f5f5f7'
DIM = '#9a9aa0'
FAINT = '#5e5e64'
LABEL = '#ff2d20'
UI = 'Segoe UI Variable Display'
ICONS = 'Segoe Fluent Icons'


# ---------- animação (leve: só redesenha o canvas, ~60 quadros/s, cancela a anterior)
_anims = {}
FRAME_MS = 7  # ~144 quadros/s quando o desenho cabe no tempo
try:  # relógio do Windows em 1 ms (o padrão de 15,6 ms deixava a animação a ~60/30 quadros)
    import ctypes
    ctypes.windll.winmm.timeBeginPeriod(1)
except Exception:
    pass


def ease_out(t):
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.4):
    """Passa um pouco do ponto e volta (efeito mola)."""
    t -= 1
    return 1 + t * t * ((s + 1) * t + s)


def tween(widget, key, ms, step, curve=ease_out, done=None):
    """Chama step(e) com e indo de 0 a 1 em ms milissegundos."""
    k = (str(widget), key)
    old = _anims.pop(k, None)
    if old:
        try:
            widget.after_cancel(old)
        except tk.TclError:
            pass
    t0 = time.perf_counter()

    def tick():
        _anims.pop(k, None)
        try:
            f0 = time.perf_counter()
            t = min(1.0, (f0 - t0) * 1000 / ms)
            step(curve(t))
            if t < 1:
                spent = (time.perf_counter() - f0) * 1000
                _anims[k] = widget.after(max(1, round(FRAME_MS - spent)), tick)
            elif done:
                done()
        except tk.TclError:  # janela fechada no meio
            pass
    tick()


def _rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, t):
    pa, pb = _rgb(a), _rgb(b)
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(pa, pb))


# ---------- cantos suavizados
_corner_cache = {}
SS = 4  # supersampling por eixo


def _corner(r, fill, rim, bg, rim_w=1):
    """PhotoImage r x r do canto de cima-esquerda; os outros cantos são espelhos."""
    key = (r, fill, rim, bg, rim_w)
    if key in _corner_cache:
        return _corner_cache[key]
    imgs = {}
    F, R, B = _rgb(fill), _rgb(rim or fill), _rgb(bg)
    cov = []
    for y in range(r):
        row = []
        for x in range(r):
            outer = inner = 0
            for sy in range(SS):
                for sx in range(SS):
                    dx = r - (x + (sx + 0.5) / SS)
                    dy = r - (y + (sy + 0.5) / SS)
                    d2 = dx * dx + dy * dy
                    if d2 <= r * r:
                        outer += 1
                        if d2 <= (r - rim_w) ** 2:
                            inner += 1
            n = SS * SS
            row.append((outer / n, inner / n))
        cov.append(row)

    def color(o, i):
        ring = o - i
        return '#' + ''.join(f'{min(255, round(f * i + rr * ring + b * (1 - o))):02x}'
                             for f, rr, b in zip(F, R, B))
    for name, fx, fy in (('nw', 0, 0), ('ne', 1, 0), ('sw', 0, 1), ('se', 1, 1)):
        img = tk.PhotoImage(width=r, height=r)
        rows = []
        for y in range(r):
            yy = r - 1 - y if fy else y
            line = []
            for x in range(r):
                xx = r - 1 - x if fx else x
                line.append(color(*cov[yy][xx]))
            rows.append('{' + ' '.join(line) + '}')
        img.put(' '.join(rows))
        imgs[name] = img
    _corner_cache[key] = imgs
    return imgs


def rrect(cv, x0, y0, x1, y1, r, fill, rim=None, bg=GLASS, tags=()):
    """Retângulo arredondado suavizado no canvas cv. rim = cor do filete da borda (1 px)."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    r = int(max(1, min(r, (x1 - x0) // 2, (y1 - y0) // 2)))
    im = _corner(r, fill, rim, bg)
    kw = dict(outline='', tags=tags)
    cv.create_rectangle(x0 + r, y0, x1 - r, y1, fill=fill, **kw)
    cv.create_rectangle(x0, y0 + r, x1, y1 - r, fill=fill, **kw)
    if rim:
        cv.create_line(x0 + r, y0, x1 - r, y0, fill=rim, tags=tags)
        cv.create_line(x0 + r, y1 - 1, x1 - r, y1 - 1, fill=rim, tags=tags)
        cv.create_line(x0, y0 + r, x0, y1 - r, fill=rim, tags=tags)
        cv.create_line(x1 - 1, y0 + r, x1 - 1, y1 - r, fill=rim, tags=tags)
    cv.create_image(x0, y0, image=im['nw'], anchor='nw', tags=tags)
    cv.create_image(x1, y0, image=im['ne'], anchor='ne', tags=tags)
    cv.create_image(x0, y1, image=im['sw'], anchor='sw', tags=tags)
    cv.create_image(x1, y1, image=im['se'], anchor='se', tags=tags)


def glow(cv, x0, x1, y, color=RIM_TOP, base=RIM, steps=48, tags=()):
    """Filete de luz: mais claro no meio, some nas pontas (borda de cima do vidro)."""
    w = x1 - x0
    for i in range(steps):
        a, b = x0 + w * i // steps, x0 + w * (i + 1) // steps + 1
        t = 1 - abs((i + 0.5) / steps * 2 - 1)
        cv.create_line(a, y, b, y, fill=mix(base, color, t ** 1.4), tags=tags)


# ---------- painel
class Panel(tk.Canvas):
    """Painel de vidro arredondado. Coloque os widgets em .inner (fundo = cor do painel)."""

    def __init__(self, parent, radius=28, pad=None, fill=PANEL, rim=RIM, bg=GLASS, shine=True, **kw):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, **kw)
        self.r, self.fill, self.rim, self.back, self.shine = radius, fill, rim, bg, shine
        self.pad = radius // 2 + 6 if pad is None else pad
        self.inner = tk.Frame(self, bg=fill)
        self._win = self.create_window(self.pad, self.pad, window=self.inner, anchor='nw')
        self.bind('<Configure>', self._draw)

    def _draw(self, e=None):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete('bgshape')
        rrect(self, 0, 0, w, h, self.r, self.fill, self.rim, self.back, tags=('bgshape',))
        if self.shine:
            glow(self, self.r, w - self.r, 0, tags=('bgshape',))
        self.tag_lower('bgshape')
        self.itemconfigure(self._win, width=max(1, w - 2 * self.pad), height=max(1, h - 2 * self.pad))


# ---------- lista
class GlassList(tk.Canvas):
    """Lista com linha escolhida em pílula. Métodos iguais aos do tk.Listbox que o overlay usa:
    insert, delete, get, size, curselection, selection_set, selection_clear, activate, see,
    bind (incl. <<ListboxSelect>>). Teclas: setas, PageUp/Down, Home/End; roda do mouse."""

    def __init__(self, parent, bg=PANEL, height=None, row=40, font=(UI, 12), **kw):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, takefocus=1, **kw)
        self.items, self.sel, self.top, self.row, self.back = [], None, 0, row, bg
        self.sy = None      # posição (em linhas) da pílula escolhida; anima até self.sel
        self.fade = 1.0     # 0..1 ao abrir a aba (texto aparece subindo)
        self.font = tkfont.Font(font=font)
        self.hover = None
        self._trunc = {}
        if height:
            self.configure(height=height * row)
        self.bindtags((str(self), 'GlassList', str(self.winfo_toplevel()), 'all'))
        self._redraw_pending = False
        self.bind('<Configure>', lambda e: self.redraw(), add='+')

    # API tipo Listbox
    def insert(self, index, *texts):
        if index == 'end':
            self.items.extend(texts)
        else:
            self.items[index:index] = texts
        self.redraw()

    def delete(self, first, last=None):
        if first == 0 and last == 'end':
            self.items, self.sel, self.top, self.sy = [], None, 0, None
        else:
            last = first if last is None else (len(self.items) - 1 if last == 'end' else last)
            del self.items[first:last + 1]
            if self.sel is not None and self.sel >= len(self.items):
                self.sel = None
        self.redraw()

    def get(self, first, last=None):
        if last is None:
            return self.items[first] if 0 <= first < len(self.items) else ''
        last = len(self.items) - 1 if last == 'end' else last
        return tuple(self.items[first:last + 1])

    def size(self):
        return len(self.items)

    def curselection(self):
        return () if self.sel is None else (self.sel,)

    def selection_set(self, i, last=None):
        i = len(self.items) - 1 if i == 'end' else i
        if 0 <= i < len(self.items):
            self.sel = self.sy = i
        self.redraw()

    def selection_clear(self, first=0, last=None):
        self.sel = self.sy = None
        self.redraw()

    def fade_in(self, ms=260):
        """Linhas aparecem subindo de leve (ao abrir a aba)."""
        def step(e):
            self.fade = e
            self._draw()
        tween(self, 'fade', ms, step)

    def activate(self, i):
        pass

    def see(self, i):
        if not self.items:
            return
        i = max(0, min(i, len(self.items) - 1))
        h = max(self.winfo_height(), self.row)
        y = i * self.row
        if y < self.top:
            self.top = y
        elif y + self.row > self.top + h:
            self.top = y + self.row - h
        self.redraw()

    # desenho
    def redraw(self):
        if not self._redraw_pending:
            self._redraw_pending = True
            self.after_idle(self._draw)

    def _fit(self, text, width):
        key = (text, width)
        if key not in self._trunc:
            if self.font.measure(text) <= width:
                self._trunc[key] = text
            else:
                lo, hi = 0, len(text)
                while lo < hi:
                    m = (lo + hi + 1) // 2
                    if self.font.measure(text[:m] + '…') <= width:
                        lo = m
                    else:
                        hi = m - 1
                self._trunc[key] = text[:lo] + '…'
        return self._trunc[key]

    def _draw(self):
        self._redraw_pending = False
        tk.Canvas.delete(self, 'all')   # o delete desta classe é o da lista
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4:
            return
        total = len(self.items) * self.row
        self.top = max(0, min(self.top, total - h)) if total > h else 0
        first = self.top // self.row
        last = min(len(self.items), (self.top + h) // self.row + 2)
        try:
            focused = self.focus_get() is self
        except (KeyError, tk.TclError):
            focused = False
        pad = 4
        r = (self.row - 6) // 2
        x1 = w - pad - 10
        if self.hover is not None and self.hover != self.sel and first <= self.hover < last:
            y = self.hover * self.row - self.top
            rrect(self, pad, y + 3, x1, y + self.row - 3, r, mix(self.back, RAISED, 0.7), None, self.back)
        if self.sel is not None:  # pílula escolhida (desliza até a linha nova) com relevo
            sy = self.sel if self.sy is None else self.sy
            y = round(sy * self.row) - self.top
            if -self.row < y < h:
                fill = SEL_ON if focused else SEL_OFF
                rrect(self, pad + 2, y + 6, x1 - 2, y + self.row - 1, r, mix(self.back, '#000000', 0.6), None, self.back)
                rrect(self, pad, y + 3, x1, y + self.row - 4, r, fill, None, self.back)
                self.create_line(pad + r, y + 4, x1 - r, y + 4, fill=mix(fill, '#ffffff', 0.32))
        dy = round((1 - self.fade) * 14)
        col = mix(self.back, FG, self.fade) if self.fade < 1 else FG
        for i in range(first, last):
            y = i * self.row - self.top + dy
            on = i == self.sel
            self.create_text(pad + 18, y + self.row // 2 - (1 if on else 0), anchor='w', font=self.font,
                             fill=('#ffffff' if self.fade >= 1 else col) if on else col,
                             text=self._fit(self.items[i], w - pad - 46))
        if total > h:  # barrinha de rolagem fina
            bh = max(30, h * h // total)
            by = (h - bh) * self.top // max(1, total - h)
            rrect(self, w - 6, by + 2, w - 2, by + bh - 2, 2, FAINT, None, self.back)

    # interação
    def _index_at(self, y):
        i = (self.top + y) // self.row
        return i if 0 <= i < len(self.items) else None

    def _select(self, i, event=True):
        if i is None or not self.items:
            return
        i = max(0, min(i, len(self.items) - 1))
        old = self.sy if self.sy is not None else self.sel
        self.sel = i
        if old is None or abs(old - i) > 12:
            self.sy = i
        else:  # desliza da linha antiga até a nova
            def step(e, a=old):
                self.sy = a + (i - a) * e
                self._draw()
            tween(self, 'sel', 150, step)
        self.see(i)
        if event:
            self.event_generate('<<ListboxSelect>>')

    def _scroll(self, rows):
        self.top += rows * self.row
        self.redraw()


def _class_bindings(root):
    c = 'GlassList'
    root.bind_class(c, '<Button-1>', lambda e: (e.widget.focus_set(), e.widget._select(e.widget._index_at(e.y))))
    root.bind_class(c, '<Up>', lambda e: e.widget._select((e.widget.sel if e.widget.sel is not None else 1) - 1))
    root.bind_class(c, '<Down>', lambda e: e.widget._select((e.widget.sel if e.widget.sel is not None else -1) + 1))
    page = lambda w: max(1, w.winfo_height() // w.row - 1)  # noqa: E731
    root.bind_class(c, '<Prior>', lambda e: e.widget._select((e.widget.sel or 0) - page(e.widget)))
    root.bind_class(c, '<Next>', lambda e: e.widget._select((e.widget.sel or 0) + page(e.widget)))
    root.bind_class(c, '<Home>', lambda e: e.widget._select(0))
    root.bind_class(c, '<End>', lambda e: e.widget._select(len(e.widget.items) - 1))
    root.bind_class(c, '<MouseWheel>', lambda e: e.widget._scroll(-3 if e.delta > 0 else 3))
    root.bind_class(c, '<FocusIn>', lambda e: e.widget.redraw())
    root.bind_class(c, '<FocusOut>', lambda e: e.widget.redraw())

    def motion(e):
        i = e.widget._index_at(e.y)
        if i != e.widget.hover:
            e.widget.hover = i
            e.widget.redraw()

    def leave(e):
        if e.widget.hover is not None:
            e.widget.hover = None
            e.widget.redraw()
    root.bind_class(c, '<Motion>', motion)
    root.bind_class(c, '<Leave>', leave)


# ---------- botão em pílula
class Pill(tk.Canvas):
    """Botão em pílula. kind: 'primary' (vermelho), 'ghost' (vidro), 'danger' (texto vermelho).
    icon: caractere da fonte Segoe Fluent Icons (opcional), circle=True para botão redondo."""

    def __init__(self, parent, text='', command=None, kind='ghost', icon=None, bg=PANEL,
                 height=40, font=None, circle=False, padx=22, **kw):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, height=height,
                         cursor='hand2', takefocus=0, **kw)
        self.opts = {'text': text, 'command': command, 'state': 'normal', 'fg': None, 'bg': None}
        self.kind, self.icon, self.back, self.h, self.circle, self.padx = kind, icon, bg, height, circle, padx
        self.font = tkfont.Font(font=font or (UI, 11, 'bold' if kind == 'primary' else 'normal'))
        self.ifont = tkfont.Font(family=ICONS, size=12)
        self.hot = self.down = False
        self.hv = 0.0  # 0..1, acende suave ao passar o mouse
        self.bind('<Enter>', lambda e: self._glow(True))
        self.bind('<Leave>', lambda e: (self._glow(False), self._set(down=False)))
        self.bind('<ButtonPress-1>', lambda e: self._set(down=True))
        self.bind('<ButtonRelease-1>', self._click)
        self.bind('<Configure>', lambda e: self._draw())
        self._resize()

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self._draw()

    def _glow(self, on):
        self.hot = on
        a, b = self.hv, 1.0 if on else 0.0

        def step(e):
            self.hv = a + (b - a) * e
            self._draw()
        tween(self, 'hv', 140, step)

    def _click(self, e):
        was = self.down
        self._set(down=False)
        if was and self.opts['state'] != 'disabled' and self.opts['command'] and \
                0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.opts['command']()

    def _resize(self):
        if self.circle:
            w = self.h - 3  # a pílula visível tem h-3 de altura (3 px são da sombra)
        else:
            w = self.font.measure(self.opts['text']) + 2 * self.padx + (self.ifont.measure(self.icon) + 8 if self.icon else 0)
        super().configure(width=w)

    def configure(self, cnf=None, **kw):
        kw.update(cnf or {})
        mine = {k: kw.pop(k) for k in list(kw) if k in self.opts}
        self.opts.update(mine)
        if kw:
            super().configure(**kw)
        if 'text' in mine:
            self._resize()
        self._draw()

    config = configure

    def cget(self, key):
        return self.opts[key] if key in self.opts else super().cget(key)

    def __getitem__(self, key):
        return self.cget(key)

    def _draw(self):
        tk.Canvas.delete(self, 'all')   # o delete desta classe é o da lista
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4:
            w = int(super().cget('width'))
        off = self.opts['state'] == 'disabled'
        hv = 0 if off else self.hv
        if self.kind == 'primary':
            fill = ACC_DIM if off else mix(SEL_ON, ACC_HI, hv)
            fg = '#9a6a66' if off else '#ffffff'
        else:
            fill = mix(mix(self.back, RAISED, 0.75), mix(self.back, RAISED, 1.0), hv)
            fg = FAINT if off else (LABEL if self.kind == 'danger' else FG)
        fill = self.opts['bg'] or fill
        if self.down and not off:
            fill = mix(fill, '#000000', 0.22)
        fg = self.opts['fg'] or fg
        # relevo: sombra embaixo + filete de luz em cima; apertado = afunda 2 px sem sombra
        d = 2 if self.down and not off else 0
        r = (h - 3) // 2
        if not d:
            rrect(self, 2, 3, w - 2, h, r, mix(self.back, '#000000', 0.6), None, self.back)
        rrect(self, 0, d, w, h - 3 + d, r, fill, None, self.back)
        if not d:
            self.create_line(r, 1, w - r, 1, fill=mix(fill, '#ffffff', 0.28 + 0.12 * hv))
        h = h - 3 + 2 * d  # centro do texto acompanha a pílula
        cx = w // 2
        if self.icon and not self.opts['text']:
            self.create_text(cx, h // 2, text=self.icon, font=self.ifont, fill=fg)
        elif self.icon:
            tw = self.font.measure(self.opts['text'])
            iw = self.ifont.measure(self.icon) + 8
            x = cx - (tw + iw) // 2
            self.create_text(x, h // 2 + 1, text=self.icon, font=self.ifont, fill=fg, anchor='w')
            self.create_text(x + iw, h // 2, text=self.opts['text'], font=self.font, fill=fg, anchor='w')
        else:
            self.create_text(cx, h // 2, text=self.opts['text'], font=self.font, fill=fg)


# ---------- campo de texto em pílula
def field(parent, bg=PANEL, height=40, font=(UI, 12), icon=None):
    """Retorna (contêiner, entry). Empacote o contêiner; use o entry normalmente."""
    fill = RAISED
    cv = tk.Canvas(parent, bg=bg, highlightthickness=0, bd=0, height=height)
    ent = tk.Entry(cv, font=font, bg=fill, fg=FG, insertbackground=ACC_HI, relief='flat', bd=0,
                   highlightthickness=0, disabledbackground=fill)
    x0 = 18 + (26 if icon else 0)
    win = cv.create_window(x0, height // 2, window=ent, anchor='w')
    state = {'focus': False}

    def draw(e=None):
        w = cv.winfo_width()
        cv.delete('shape')
        rrect(cv, 0, 0, w, height, height // 2, fill, SEL_ON if state['focus'] else None, bg, tags=('shape',))
        if icon:
            cv.create_text(18, height // 2, text=icon, font=(ICONS, 12), fill=DIM, anchor='w', tags=('shape',))
        cv.tag_lower('shape')
        cv.itemconfigure(win, width=max(10, w - x0 - 16))

    def foc(on):
        state['focus'] = on
        draw()
    cv.bind('<Configure>', draw)
    cv.bind('<Button-1>', lambda e: ent.focus_set())
    ent.bind('<FocusIn>', lambda e: foc(True), add='+')
    ent.bind('<FocusOut>', lambda e: foc(False), add='+')
    return cv, ent


# ---------- barra lateral
class Sidebar(tk.Canvas):
    """Barra vertical em pílula com ícone + nome de cada aba. items: [(key, icon, text)]."""

    def __init__(self, parent, items, command, bg=GLASS, width=92, **kw):
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, width=width, **kw)
        self.items, self.command, self.back = items, command, bg
        self.sel, self.hot, self.pos = items[0][0], None, None
        self.ifont = tkfont.Font(family=ICONS, size=17)
        self.tfont = tkfont.Font(family=UI, size=9)
        self.slot = 74
        self.bind('<Configure>', lambda e: self.draw())
        self.bind('<Motion>', self._motion)
        self.bind('<Leave>', lambda e: self._hover(None))
        self.bind('<Button-1>', self._click)

    def set_items(self, items):
        self.items = items
        self.draw()

    def _idx(self, key):
        return next((i for i, it in enumerate(self.items) if it[0] == key), 0)

    def select(self, key):
        """Quadrado vermelho desliza até a aba nova com um pouco de mola."""
        a = self.pos if self.pos is not None else self._idx(key)
        b = self._idx(key)
        self.sel = key
        if a == b:
            self.pos = b
            self.draw()
            return

        def step(e):
            self.pos = a + (b - a) * e
            self.draw()
        tween(self, 'pos', 320, step, curve=ease_back)

    def _geom(self):
        w, h = self.winfo_width(), self.winfo_height()
        total = len(self.items) * self.slot + 24
        y0 = max(0, (h - total) // 2)
        return w, y0, total

    def _key_at(self, y):
        w, y0, total = self._geom()
        i = (y - y0 - 12) // self.slot
        return self.items[i][0] if 0 <= i < len(self.items) and y >= y0 + 12 else None

    def _hover(self, k):
        if k != self.hot:
            self.hot = k
            self.draw()

    def _motion(self, e):
        self._hover(self._key_at(e.y))
        self.configure(cursor='hand2' if self.hot else '')

    def _click(self, e):
        k = self._key_at(e.y)
        if k:
            self.command(k)

    def draw(self):
        tk.Canvas.delete(self, 'all')   # o delete desta classe é o da lista
        w, y0, total = self._geom()
        if w < 4:
            return
        rrect(self, 4, y0, w - 4, y0 + total, (w - 8) // 2, PANEL, RIM, self.back)
        glow(self, 4 + (w - 8) // 2, w - 4 - (w - 8) // 2, y0)
        s = 30
        cyy = lambda i: y0 + 12 + i * self.slot + self.slot // 2  # noqa: E731
        pos = self._idx(self.sel) if self.pos is None else self.pos
        for i, (key, icon, text) in enumerate(self.items):  # hover por baixo
            if key == self.hot and abs(pos - i) > 0.5:
                cy = cyy(i)
                rrect(self, w // 2 - s, cy - s + 2, w // 2 + s, cy + s - 2, 18, RAISED, None, PANEL)
        # quadrado da aba escolhida, com sombra e luz em cima (relevo)
        cy = round(cyy(0) + pos * self.slot)
        rrect(self, w // 2 - s + 3, cy - s + 7, w // 2 + s - 3, cy + s + 2, 18,
              mix(PANEL, '#000000', 0.7), None, PANEL)
        rrect(self, w // 2 - s, cy - s + 2, w // 2 + s, cy + s - 2, 18, SEL_ON, None, PANEL)
        self.create_line(w // 2 - s + 16, cy - s + 3, w // 2 + s - 16, cy - s + 3,
                         fill=mix(SEL_ON, '#ffffff', 0.38))
        for i, (key, icon, text) in enumerate(self.items):
            cy = cyy(i)
            near = max(0.0, 1 - abs(pos - i))  # 1 = em cima do quadrado vermelho
            lift = round(2 * near)             # ícone escolhido sobe um pouco
            self.create_text(w // 2, cy - 9 - lift, text=icon, font=self.ifont,
                             fill=mix(FG, '#ffffff', near))
            self.create_text(w // 2, cy + 17 - lift, text=text, font=self.tfont,
                             fill=mix(DIM, '#ffffff', near))


def install(root):
    """Chame uma vez depois de criar a janela."""
    _class_bindings(root)
