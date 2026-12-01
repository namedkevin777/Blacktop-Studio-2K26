"""Menu de roupas do Blacktop (NBA 2K26).

Escolha um traje para cada time da NBA, clique em Aplicar e depois abra o jogo.
Os trajes ficam em trajes.json (nome -> top/bottom, nomes de pecas do jogo).
As escolhas ficam salvas em menu_config.json.

Linha de comando (teste): python -I menu_blacktop.pyw --build <saida.iff>
"""
import io, json, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from clof_patch import patch, patch_core, BENCH, PIECES, pieces_of  # noqa: E402
from blacktop_patch import vcz_pack  # noqa: E402

from paths import GAME  # noqa: E402  (acha a pasta do jogo sozinho)
MODS = os.path.join(GAME, 'mods')
# O jogo carregou o arquivo com ele nessas 4 pastas; ainda nao sabemos qual e a certa.
TARGETS = ['', 'shared', 'char', os.path.join('clothing', 'full')]
FILE = 'clothing_localoutfits.iff'
ORIG = os.path.join(HERE, 'work', 'outfits', 'clothing_localoutfits.zip')
TRAJES = os.path.join(HERE, 'trajes.json')
CONFIG = os.path.join(HERE, 'menu_config.json')
ORIGINAL = '(roupa original)'

TEAMS = [
    ('000_phi', 'Philadelphia 76ers'), ('001_mil', 'Milwaukee Bucks'),
    ('002_was', 'Washington Wizards'), ('003_chi', 'Chicago Bulls'),
    ('004_cle', 'Cleveland Cavaliers'), ('005_bos', 'Boston Celtics'),
    ('006_lac', 'LA Clippers'), ('008_mem', 'Memphis Grizzlies'),
    ('009_atl', 'Atlanta Hawks'), ('010_mia', 'Miami Heat'),
    ('011_nop', 'New Orleans Pelicans'), ('012_uta', 'Utah Jazz'),
    ('013_sac', 'Sacramento Kings'), ('014_nyk', 'New York Knicks'),
    ('015_lal', 'Los Angeles Lakers'), ('016_orl', 'Orlando Magic'),
    ('017_dal', 'Dallas Mavericks'), ('018_bkn', 'Brooklyn Nets'),
    ('019_den', 'Denver Nuggets'), ('020_ind', 'Indiana Pacers'),
    ('021_det', 'Detroit Pistons'), ('022_tor', 'Toronto Raptors'),
    ('023_hou', 'Houston Rockets'), ('024_okc', 'Oklahoma City Thunder'),
    ('025_sas', 'San Antonio Spurs'), ('026_pho', 'Phoenix Suns'),
    ('027_min', 'Minnesota Timberwolves'), ('028_por', 'Portland Trail Blazers'),
    ('029_gsw', 'Golden State Warriors'), ('031_cha', 'Charlotte Hornets'),
]

# Times clássicos / All-Time: no Blacktop todos usam só 2 trajes (regata + short branco ou preto),
# que ficam em clothing_coreoutfits.CLOF (achados pelo hash do traje, não têm nome de time).
CORE = 'clothing_coreoutfits.CLOF'
ERA = [  # (código, hash do traje no coreoutfits, nome)
    ('era_wht', 0xE1B520DD, 'Clássicos / All-Time (branco)'),
    ('era_blk', 0x363C8EDC, 'Clássicos / All-Time (preto)'),
]
ERA_HASH = {c: h for c, h, _ in ERA}
ALL_TEAMS = TEAMS + [(c, n) for c, _, n in ERA]


def load_json(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def build(choices, trajes):
    """choices: {team_code: traje_name}. Returns VCZ bytes, or None if all original."""
    spec, core = {}, {}
    for code, name in choices.items():
        if name and name != ORIGINAL and name in trajes:
            t = trajes[name]
            if code in ERA_HASH:
                core[ERA_HASH[code]] = pieces_of(t)
            else:
                spec['_' + code] = {k: t[k] for k in PIECES + ('acc',) if t.get(k)}
    if not spec and not core:
        return None
    zin = zipfile.ZipFile(ORIG)
    order = [i.filename for i in zin.infolist()]
    files = {n: zin.read(n) for n in order}
    if spec:
        files[BENCH] = patch(files[BENCH], spec)
    if core:
        files[CORE] = patch_core(files[CORE], core)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as zo:
        for n in order:
            zo.writestr(zipfile.ZipInfo(n, (2014, 1, 1, 17, 0, 0)), files[n])
    return vcz_pack(buf.getvalue())


def install(data):
    for t in TARGETS:
        d = os.path.join(MODS, t)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, FILE), 'wb') as f:
            f.write(data)


def uninstall():
    n = 0
    for t in TARGETS:
        p = os.path.join(MODS, t, FILE)
        if os.path.exists(p):
            os.remove(p)
            n += 1
    return n


def gui():
    import tkinter as tk
    from tkinter import ttk, messagebox

    trajes = {k: v for k, v in load_json(TRAJES, {}).items() if not k.startswith('_')}
    names = [ORIGINAL] + list(trajes)
    saved = load_json(CONFIG, {})

    root = tk.Tk()
    root.title('Blacktop - Roupas por time')
    root.geometry('900x720')

    top = ttk.Frame(root, padding=10)
    top.pack(fill='x')
    ttk.Label(top, text='Mesmo traje para todos:').pack(side='left')
    all_var = tk.StringVar(value=names[1] if len(names) > 1 else ORIGINAL)
    ttk.Combobox(top, textvariable=all_var, values=names, state='readonly',
                 width=55).pack(side='left', padx=6)

    # lista rolavel de times
    box = ttk.Frame(root)
    box.pack(fill='both', expand=True, padx=10)
    canvas = tk.Canvas(box, highlightthickness=0)
    sb = ttk.Scrollbar(box, orient='vertical', command=canvas.yview)
    inner = ttk.Frame(canvas)
    inner.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.create_window((0, 0), window=inner, anchor='nw')
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side='left', fill='both', expand=True)
    sb.pack(side='right', fill='y')
    canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(-e.delta // 120, 'units'))

    vars_ = {}
    for i, (code, label) in enumerate(TEAMS):
        ttk.Label(inner, text=label, width=26).grid(row=i, column=0, sticky='w', pady=2)
        v = tk.StringVar(value=saved.get(code, ORIGINAL) if saved.get(code) in names else ORIGINAL)
        ttk.Combobox(inner, textvariable=v, values=names, state='readonly',
                     width=60).grid(row=i, column=1, sticky='w', padx=6)
        vars_[code] = v

    def set_all():
        for v in vars_.values():
            v.set(all_var.get())
    ttk.Button(top, text='Aplicar para todos', command=set_all).pack(side='left')

    status = tk.StringVar(value=f'{len(trajes)} trajes carregados de trajes.json')

    def save_choices():
        ch = {c: v.get() for c, v in vars_.items()}
        with open(CONFIG, 'w', encoding='utf-8') as f:
            json.dump(ch, f, indent=1, ensure_ascii=False)
        return ch

    def do_apply():
        ch = save_choices()
        try:
            root.config(cursor='watch'); root.update()
            data = build(ch, trajes)
            if data is None:
                n = uninstall()
                status.set(f'Todos com roupa original: {n} arquivo(s) removido(s).')
            else:
                install(data)
                k = sum(1 for x in ch.values() if x != ORIGINAL)
                status.set(f'Pronto! {k} time(s) com traje novo. Pode abrir o jogo.')
        except PermissionError:
            messagebox.showerror('Erro', 'Nao consegui gravar na pasta mods.\n'
                                 'Feche o jogo e tente de novo.')
        except Exception as e:  # mostra qualquer erro em vez de fechar
            messagebox.showerror('Erro', f'{type(e).__name__}: {e}')
        finally:
            root.config(cursor='')

    def do_restore():
        if not messagebox.askyesno('Restaurar', 'Voltar todos os times para a roupa original?'):
            return
        for v in vars_.values():
            v.set(ORIGINAL)
        save_choices()
        try:
            n = uninstall()
            status.set(f'Roupas originais restauradas ({n} arquivo(s) removido(s)).')
        except PermissionError:
            messagebox.showerror('Erro', 'Feche o jogo e tente de novo.')

    def do_live():
        """Troca ao vivo no jogo aberto e tambem grava o arquivo (para a proxima vez)."""
        import threading
        ch = save_choices()
        spec = {c: (tuple(pieces_of(trajes[n]))
                    if n in trajes else None)
                for c, n in ch.items()}
        live_btn.state(['disabled'])
        status.set('Trocando no jogo... (a 1a vez depois de abrir o jogo leva ~1 a 2 minutos)')

        def work():
            msg, err = '', ''
            try:
                from mem_set import apply_live
                n = apply_live(spec)
                msg = f'Trocado no jogo aberto ({n} times). Comece uma partida nova de Blacktop.'
                try:
                    data = build(ch, trajes)
                    if data is None:
                        uninstall()
                    else:
                        install(data)
                    msg += ' Arquivo tambem gravado.'
                except Exception as e:
                    msg += f' (Nao consegui gravar o arquivo: {e})'
            except SystemExit as e:
                err = str(e)
            except Exception as e:
                err = f'{type(e).__name__}: {e}'

            def done():
                live_btn.state(['!disabled'])
                if err:
                    status.set('Nao deu certo.')
                    messagebox.showerror('Aplicar no jogo aberto', err)
                else:
                    status.set(msg)
            root.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    bottom = ttk.Frame(root, padding=10)
    bottom.pack(fill='x')
    live_btn = ttk.Button(bottom, text='Aplicar no jogo aberto', command=do_live)
    live_btn.pack(side='left', padx=(0, 6))
    ttk.Button(bottom, text='Aplicar', command=do_apply).pack(side='left')
    ttk.Button(bottom, text='Restaurar originais', command=do_restore).pack(side='left', padx=6)
    ttk.Label(bottom, textvariable=status).pack(side='left', padx=10)

    root.mainloop()


if __name__ == '__main__':
    if '--build' in sys.argv:
        out = sys.argv[sys.argv.index('--build') + 1]
        tr = load_json(TRAJES, {})
        names = [k for k in tr if not k.startswith('_')]
        # teste: um traje diferente por time, em rodizio
        ch = {code: names[i % len(names)] for i, (code, _) in enumerate(TEAMS)}
        data = build(ch, tr)
        open(out, 'wb').write(data)
        print('ok', out, len(data))
    else:
        gui()
