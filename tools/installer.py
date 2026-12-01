"""Instalador / desinstalador do Blacktop Studio (sem admin, sem baixar nada).

  Instalar - Install.bat  ->  runtime\\pythonw.exe -I tools\\installer.py
  (Aplicativos instalados do Windows) -> ... tools\\installer.py --uninstall

Instalar: copia a pasta para %LOCALAPPDATA%\\Programs\\BlacktopStudio, tira o bloqueio de
"arquivo baixada da internet", cria atalhos (Área de Trabalho + Menu Iniciar) e registra em
"Aplicativos instalados". Se já estava instalado, atualiza e mantém trajes, escolhas e mods.
Desinstalar: volta o jogo ao original (tira os arquivos que o mod pôs na pasta mods do jogo),
guarda os trajes em Documentos (opcional), apaga atalhos, registro e a pasta.

Para teste: BTO_TEST_ROOT=<pasta> troca destino, atalhos e chave do registro por coisas de teste.
"""
import json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)  # pasta do pacote (de onde o instalador está rodando)
sys.path.insert(0, HERE)

APP = 'Blacktop Studio'
VERSION = '1.0'
TEST = os.environ.get('BTO_TEST_ROOT')
if TEST:
    DEST = os.path.join(TEST, 'Programs', 'BlacktopStudio')
    DESKTOP = os.path.join(TEST, 'Desktop')
    STARTMENU = os.path.join(TEST, 'StartMenu', APP)
    DOCS = os.path.join(TEST, 'Documents')
    REGKEY = r'Software\BlacktopStudio_TEST_Uninstall'
else:
    DEST = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'BlacktopStudio')
    DESKTOP = STARTMENU = DOCS = None  # descobertos na hora (Área de Trabalho pode estar no OneDrive)
    REGKEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\BlacktopStudio'

# arquivos da pessoa: numa atualização só são copiados se ainda não existirem
USER_FILES = {'trajes.json', 'menu_config.json', 'config.json'}
USER_DIRS = ('quadras', 'bolas')
SHIPPED_WORK = {os.path.join('work', 'item_names.txt'), os.path.join('work', 'shoe_colorways.json')}
SKIP = {'__pycache__'}

TXT = {
    'title': ('Instalar Blacktop Studio', 'Install Blacktop Studio'),
    'intro': ('Menu F8 de roupas, tênis, quadra e bola do Blacktop (NBA 2K26).\n\n'
              'Vai instalar em:\n{d}\n\nE criar atalhos na Área de Trabalho e no Menu Iniciar.\n'
              'Não precisa de administrador.',
              'F8 menu for Blacktop outfits, shoes, court and ball (NBA 2K26).\n\n'
              'It will install to:\n{d}\n\nand add shortcuts to the Desktop and Start menu.\n'
              'No administrator needed.'),
    'update': ('Já está instalado: vai ATUALIZAR e manter seus trajes, escolhas e mods.',
               'Already installed: it will UPDATE and keep your outfits, choices and mods.'),
    'btn_install': ('Instalar', 'Install'),
    'btn_update': ('Atualizar', 'Update'),
    'btn_cancel': ('Cancelar', 'Cancel'),
    'btn_close': ('Fechar', 'Close'),
    'btn_play': ('Abrir agora', 'Start now'),
    'working': ('Instalando... {n} arquivos', 'Installing... {n} files'),
    'done': ('Pronto! Atalho "{s}" criado na Área de Trabalho.\n\n'
             'Antes de jogar: deixe o jogo em JANELA ou TELA CHEIA SEM BORDAS, e na Steam escolha '
             'a opção SEM EAC. No jogo, aperte F8 (ou Menu + Exibir no controle).',
             'Done! Shortcut "{s}" added to the Desktop.\n\n'
             'Before playing: set the game to WINDOWED or BORDERLESS, and in Steam pick the '
             'option WITHOUT EAC. In game press F8 (or Menu + View on a controller).'),
    'locked': ('Feche o overlay (botão Sair no menu F8) e o jogo, e tente de novo.\n\n{e}',
               'Close the overlay (Quit button in the F8 menu) and the game, then try again.\n\n{e}'),
    'fail': ('Não deu para instalar:\n{e}', 'Could not install:\n{e}'),
    'in_zip': ('Extraia o .zip primeiro (botão direito > Extrair tudo) e abra o instalador da pasta extraída.',
               'Extract the .zip first (right-click > Extract All) and run the installer from the extracted folder.'),
    'u_title': ('Desinstalar Blacktop Studio', 'Uninstall Blacktop Studio'),
    'u_intro': ('Vai remover o Blacktop Studio deste PC.', 'This removes Blacktop Studio from this PC.'),
    'u_game': ('Voltar o jogo ao original (tira roupas, quadra e bola do mod da pasta mods do jogo)',
               'Put the game back to original (removes the mod\'s outfits, court and ball from the game\'s mods folder)'),
    'u_keep': ('Guardar meus trajes em Documentos (BlacktopStudio_trajes.json)',
               'Keep my outfits in Documents (BlacktopStudio_trajes.json)'),
    'u_btn': ('Desinstalar', 'Uninstall'),
    'u_done': ('Desinstalado.{extra}', 'Uninstalled.{extra}'),
    'u_kept': ('\nSeus trajes ficaram em:\n{p}', '\nYour outfits were saved to:\n{p}'),
    'u_gamewarn': ('\n(Não deu para limpar a pasta mods do jogo: {e})', '\n(Could not clean the game mods folder: {e})'),
    'lang': ('English', 'Português'),
    'shortcut': ('NBA 2K26 + Blacktop Studio', 'NBA 2K26 + Blacktop Studio'),
    's_overlay': ('Blacktop Studio (só o overlay)', 'Blacktop Studio (overlay only)'),
    's_folder': ('Blacktop Studio - pasta do jogo', 'Blacktop Studio - game folder'),
    's_uninst': ('Desinstalar Blacktop Studio', 'Uninstall Blacktop Studio'),
    's_readme': ('Blacktop Studio - LEIA-ME', 'Blacktop Studio - README'),
}
try:
    import lang
    _L = 1 if lang.LANG == 'en' else 0
except Exception:
    _L = 0


def t(k, **kw):
    return TXT[k][_L].format(**kw)


# ---------- partes sem janela (testáveis)
def known_folder(name):
    """Desktop / Programs (Menu Iniciar) / MyDocuments do usuário (vale OneDrive)."""
    out = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                          f"[Environment]::GetFolderPath('{name}')"],
                         capture_output=True, text=True, creationflags=0x08000000)
    return out.stdout.strip()


def unblock(path):
    try:
        os.remove(path + ':Zone.Identifier')  # marca "veio da internet"
    except OSError:
        pass


def stop_running(dest):
    """Fecha overlay/menu que estejam rodando de dentro da pasta instalada."""
    ps = (f"Get-Process pythonw,python -ErrorAction SilentlyContinue | "
          f"Where-Object {{ $_.Path -and $_.Path.StartsWith('{dest}', 'OrdinalIgnoreCase') "
          f"-and $_.Id -ne {os.getpid()} }} | Stop-Process -Force")
    subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps],
                   capture_output=True, creationflags=0x08000000)
    time.sleep(0.5)


def plan_copy(src, dest):
    """Lista (origem, destino) do que copiar. Arquivos da pessoa só se não existirem."""
    jobs = []
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            s = os.path.join(root, f)
            rel = os.path.relpath(s, src)
            d = os.path.join(dest, rel)
            top = rel.split(os.sep)[0]
            user = (rel in USER_FILES or top in USER_DIRS
                    or (top == 'work' and rel not in SHIPPED_WORK))
            if user and os.path.exists(d):
                continue
            jobs.append((s, d))
    return jobs


def copy_files(src, dest, progress=None):
    jobs = plan_copy(src, dest)
    for i, (s, d) in enumerate(jobs):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        unblock(d)
        if progress and i % 100 == 0:
            progress(i, len(jobs))
    for root, _, files in os.walk(dest):  # o que já estava lá também
        for f in files:
            unblock(os.path.join(root, f))
    return len(jobs)


def game_icon(dest):
    try:
        cfg = json.load(open(os.path.join(dest, 'config.json'), encoding='utf-8-sig'))
        exe = os.path.join(cfg['jogo'], 'NBA2K26.exe')
        if os.path.isfile(exe):
            return exe
    except (OSError, ValueError, KeyError):
        pass
    try:
        import paths
        exe = os.path.join(paths.GAME, 'NBA2K26.exe')
        if os.path.isfile(exe):
            return exe
    except Exception:
        pass
    return os.path.join(dest, 'runtime', 'pythonw.exe')


def shortcut_list(dest):
    pyw = os.path.join(dest, 'runtime', 'pythonw.exe')
    icon = game_icon(dest)
    desk = DESKTOP or known_folder('Desktop')
    menu = STARTMENU or os.path.join(known_folder('Programs'), APP)
    main = (t('shortcut'), pyw, f'-I "{os.path.join(dest, "jogar_blacktop.pyw")}"', icon)
    items = [(os.path.join(desk, main[0] + '.lnk'),) + main[1:]]
    for name, target, args, ic in (
            main,
            (t('s_overlay'), pyw, f'-I "{os.path.join(dest, "overlay_blacktop.pyw")}"', icon),
            (t('s_folder'), pyw, f'-I "{os.path.join(dest, "tools", "setup_path.py")}"', icon),
            (t('s_uninst'), pyw, f'-I "{os.path.join(dest, "tools", "installer.py")}" --uninstall', pyw),
            (t('s_readme'), os.path.join(dest, 'LEIA-ME.txt' if _L == 0 else 'README.txt'), '', '')):
        items.append((os.path.join(menu, name + '.lnk'), target, args, ic))
    return items


def make_shortcuts(dest):
    lines = ['$s = New-Object -ComObject WScript.Shell']
    made = []
    for lnk, target, args, icon in shortcut_list(dest):
        os.makedirs(os.path.dirname(lnk), exist_ok=True)
        q = lambda x: x.replace("'", "''")  # noqa: E731
        lines.append(f"$l = $s.CreateShortcut('{q(lnk)}'); $l.TargetPath = '{q(target)}'; "
                     f"$l.Arguments = '{q(args)}'; $l.WorkingDirectory = '{q(dest)}'; "
                     + (f"$l.IconLocation = '{q(icon)},0'; " if icon else '') + '$l.Save()')
        made.append(lnk)
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', '\n'.join(lines)],
                       capture_output=True, text=True, creationflags=0x08000000)
    if r.returncode != 0:
        raise OSError(r.stderr.strip()[:400])
    # guarda onde criou, para o desinstalador achar mesmo se o idioma mudar
    json.dump(made, open(os.path.join(dest, 'work', 'atalhos.json'), 'w', encoding='utf-8'), indent=1)
    return made


def dir_size_kb(p):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs) // 1024


def register(dest):
    import winreg
    pyw = os.path.join(dest, 'runtime', 'pythonw.exe')
    k = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGKEY)
    vals = {'DisplayName': APP, 'DisplayVersion': VERSION, 'Publisher': 'Blacktop Studio',
            'InstallLocation': dest, 'DisplayIcon': game_icon(dest),
            'UninstallString': f'"{pyw}" -I "{os.path.join(dest, "tools", "installer.py")}" --uninstall',
            'InstallDate': time.strftime('%Y%m%d')}
    for n, v in vals.items():
        winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)
    for n, v in (('NoModify', 1), ('NoRepair', 1), ('EstimatedSize', dir_size_kb(dest))):
        winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, v)
    winreg.CloseKey(k)


def install(progress=None):
    if os.path.normcase(os.path.abspath(SRC)) == os.path.normcase(os.path.abspath(DEST)):
        raise RuntimeError('already running from the install folder')
    stop_running(DEST)
    n = copy_files(SRC, DEST, progress)
    os.makedirs(os.path.join(DEST, 'work'), exist_ok=True)
    made = make_shortcuts(DEST)
    register(DEST)
    return n, made


def restore_game(dest):
    """Tira do jogo o que o mod instalou (roupas, quadra, bola)."""
    import importlib.machinery
    sys.path.insert(0, os.path.join(dest, 'tools'))
    os.chdir(dest)
    menu = importlib.machinery.SourceFileLoader('menu_blacktop', os.path.join(dest, 'menu_blacktop.pyw')).load_module()
    import court, ball
    if TEST:  # teste: só confere que carrega, não mexe no jogo de verdade
        return (menu.uninstall, court.install, ball.install) and 'test'
    n = menu.uninstall()
    court.install(None)
    ball.install(None)
    return n


def uninstall(dest, restore=True, keep=True):
    """Faz tudo menos apagar a pasta (isso fica para remove_folder_later). Devolve (guardado, aviso)."""
    stop_running(dest)
    kept = warn = None
    if keep and os.path.isfile(os.path.join(dest, 'trajes.json')):
        docs = DOCS or known_folder('MyDocuments')
        os.makedirs(docs, exist_ok=True)
        kept = os.path.join(docs, 'BlacktopStudio_trajes.json')
        shutil.copy2(os.path.join(dest, 'trajes.json'), kept)
    if restore:
        try:
            restore_game(dest)
        except (Exception, SystemExit) as e:
            warn = str(e) or repr(e)
    try:
        made = json.load(open(os.path.join(dest, 'work', 'atalhos.json'), encoding='utf-8'))
    except (OSError, ValueError):
        made = [x[0] for x in shortcut_list(dest)]
    for lnk in made:
        try:
            os.remove(lnk)
        except OSError:
            pass
    for d in {os.path.dirname(x) for x in made}:
        if os.path.basename(d) == APP:
            shutil.rmtree(d, ignore_errors=True)
    try:
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REGKEY)
    except OSError:
        pass
    return kept, warn


def remove_folder_later(dest):
    """O próprio Python do desinstalador está dentro da pasta: apaga depois que ele fechar."""
    tmp = os.environ.get('TEMP', 'C:\\')
    os.chdir(tmp)  # restore_game entrou na pasta; pasta "em uso" não é apagada
    # string (não lista): o cmd não entende as aspas escapadas com \" que o Python poria
    cmd = f'cmd /c ping -n 3 127.0.0.1 >nul & rmdir /s /q "{dest}"'
    subprocess.Popen(cmd, cwd=tmp,
                     creationflags=0x00000008 | 0x08000000)  # DETACHED_PROCESS | CREATE_NO_WINDOW


# ---------- janelas
BG, PANEL, FG, DIM, ACC, ACC_HI, EDGE = '#0c0c0e', '#17171a', '#f5f5f7', '#9a9aa0', '#ff1f12', '#ff3a2e', '#2c2c31'
UI = 'Segoe UI Variable Display'


def window(title):
    import tkinter as tk
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    r = tk.Tk()
    r.title(title)
    r.configure(bg=BG, padx=26, pady=22)
    r.resizable(False, False)
    return tk, r


def button(tk, parent, text, cmd, primary=False):
    return tk.Button(parent, text=text, command=cmd, font=(UI, 11, 'bold' if primary else 'normal'),
                     fg='#ffffff' if primary else FG, bg=ACC if primary else PANEL,
                     activebackground=ACC_HI if primary else EDGE, activeforeground='#ffffff',
                     disabledforeground='#9a6a66', bd=0, padx=24 if primary else 16, pady=7, cursor='hand2')


def center(r):
    r.update_idletasks()
    w, h = r.winfo_reqwidth(), r.winfo_reqheight()
    r.geometry(f'+{(r.winfo_screenwidth() - w) // 2}+{(r.winfo_screenheight() - h) // 3}')
    r.attributes('-topmost', True)
    r.after(400, lambda: r.attributes('-topmost', False))


def gui_install():
    global _L
    tk, r = window(t('title'))
    updating = os.path.isfile(os.path.join(DEST, 'overlay_blacktop.pyw'))
    in_zip = 'temp' in SRC.lower() and '.zip' in SRC.lower()
    head = tk.Frame(r, bg=BG)
    head.pack(fill='x')
    tk.Label(head, text=APP, font=(UI, 18, 'bold'), fg=ACC, bg=BG).pack(side='left')
    tk.Label(head, text=f'  v{VERSION}', font=(UI, 11), fg=DIM, bg=BG).pack(side='left', pady=(6, 0))
    lang_b = button(tk, head, t('lang'), lambda: flip())
    lang_b.pack(side='right')
    msg = tk.Label(r, font=(UI, 11), fg=FG, bg=BG, justify='left', wraplength=560)
    msg.pack(anchor='w', pady=(14, 6))
    note = tk.Label(r, font=(UI, 10, 'bold'), fg=ACC_HI, bg=BG, justify='left', wraplength=560)
    note.pack(anchor='w')
    bar = tk.Frame(r, bg=BG)
    bar.pack(fill='x', pady=(18, 0))
    go = button(tk, bar, '', lambda: run(), primary=True)
    go.pack(side='right')
    cancel = button(tk, bar, '', r.destroy)
    cancel.pack(side='right', padx=(0, 8))
    state = {'done': False}

    def texts():
        r.title(t('title'))
        lang_b.config(text=t('lang'))
        if state['done']:
            return
        msg.config(text=t('in_zip') if in_zip else t('intro', d=DEST))
        note.config(text=t('update') if updating and not in_zip else '')
        go.config(text=t('btn_update' if updating else 'btn_install'), state='disabled' if in_zip else 'normal')
        cancel.config(text=t('btn_cancel'))

    def flip():
        global _L
        _L = 1 - _L
        try:
            lang.set_lang('en' if _L else 'pt')
        except Exception:
            pass
        texts()

    def prog(i, n):
        msg.config(text=t('working', n=f'{i}/{n}'))
        r.update()

    def run():
        go.config(state='disabled')
        cancel.config(state='disabled')
        note.config(text='')
        r.update()
        try:
            install(prog)
        except PermissionError as e:
            msg.config(text=t('locked', e=e))
            go.config(state='normal')
            cancel.config(state='normal')
            return
        except Exception as e:
            msg.config(text=t('fail', e=e))
            go.config(state='normal')
            cancel.config(state='normal')
            return
        state['done'] = True
        msg.config(text=t('done', s=t('shortcut')))
        go.config(text=t('btn_play'), state='normal', command=play)
        cancel.config(text=t('btn_close'), state='normal')

    def play():
        pyw = os.path.join(DEST, 'runtime', 'pythonw.exe')
        subprocess.Popen([pyw, '-I', os.path.join(DEST, 'jogar_blacktop.pyw')], cwd=DEST)
        r.destroy()

    texts()
    r.bind('<Escape>', lambda e: r.destroy())
    center(r)
    r.mainloop()


def gui_uninstall():
    dest = SRC  # o desinstalador roda de dentro da pasta instalada
    tk, r = window(t('u_title'))
    tk.Label(r, text=APP, font=(UI, 18, 'bold'), fg=ACC, bg=BG).pack(anchor='w')
    msg = tk.Label(r, text=t('u_intro'), font=(UI, 11), fg=FG, bg=BG, justify='left', wraplength=560)
    msg.pack(anchor='w', pady=(12, 10))
    restore, keep = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
    for var, k in ((restore, 'u_game'), (keep, 'u_keep')):
        tk.Checkbutton(r, text=t(k), variable=var, font=(UI, 10), fg=FG, bg=BG, selectcolor=PANEL,
                       activebackground=BG, activeforeground=FG, wraplength=540, justify='left',
                       anchor='w').pack(anchor='w', pady=2)
    bar = tk.Frame(r, bg=BG)
    bar.pack(fill='x', pady=(18, 0))
    go = button(tk, bar, t('u_btn'), lambda: run(), primary=True)
    go.pack(side='right')
    cancel = button(tk, bar, t('btn_cancel'), r.destroy)
    cancel.pack(side='right', padx=(0, 8))

    def run():
        go.config(state='disabled')
        cancel.config(state='disabled')
        r.update()
        kept, warn = uninstall(dest, restore.get(), keep.get())
        extra = (t('u_kept', p=kept) if kept else '') + (t('u_gamewarn', e=warn) if warn else '')
        msg.config(text=t('u_done', extra=extra))
        go.pack_forget()
        cancel.config(text=t('btn_close'), state='normal', command=lambda: (r.destroy(), remove_folder_later(dest)))
        r.protocol('WM_DELETE_WINDOW', lambda: (r.destroy(), remove_folder_later(dest)))

    center(r)
    r.mainloop()


if __name__ == '__main__':
    if '--uninstall' in sys.argv:
        gui_uninstall()
    else:
        gui_install()
