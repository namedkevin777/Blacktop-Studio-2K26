"""Janela para escolher a pasta do NBA 2K26 (já vem preenchida com a que o mod achou).
Grava config.json {"jogo": ...}. Rodada sozinha na 1ª vez pelo launcher, ou por
"Escolher pasta do jogo.bat"."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lang  # noqa: E402
import paths  # noqa: E402
from lang import T  # noqa: E402

BG, FG, DIM, ACC, ACC_HI, FIELD, EDGE = '#141010', '#f5f5f7', '#a1a1a6', '#ff3b30', '#ff6961', '#1f1414', '#5a1a16'
UI = 'Segoe UI Variable Display'


def ask():
    """Mostra a janela. True se a pasta foi salva."""
    import tkinter as tk
    from tkinter import filedialog
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    r = tk.Tk()
    r.configure(bg=BG, padx=22, pady=18)
    r.resizable(False, False)
    out = {'ok': False}
    var = tk.StringVar(value=paths.GAME)
    msg = tk.StringVar()
    widgets = {}

    def check(*_):
        good = paths._ok(var.get().strip())
        msg.set(T('p_found') if good else T('p_bad'))
        widgets['msg'].config(fg='#30d158' if good else ACC_HI)
        widgets['ok'].config(state='normal' if good else 'disabled')

    def retext():
        r.title(T('p_title'))
        for k, w in widgets.items():
            if k in ('text', 'browse', 'ok', 'cancel', 'lang'):
                w.config(text=T({'text': 'p_text', 'browse': 'p_browse', 'ok': 'p_ok',
                                 'cancel': 'p_cancel', 'lang': 'lang_btn'}[k]))
        check()

    def browse():
        d = filedialog.askdirectory(initialdir=var.get() if os.path.isdir(var.get()) else None,
                                    title=T('p_title'), parent=r)
        if d:
            var.set(os.path.normpath(d))

    def ok():
        p = var.get().strip()
        if not paths._ok(p):
            return
        try:
            cfg = json.load(open(paths.CONFIG, encoding='utf-8-sig'))
        except (OSError, ValueError):
            cfg = {}
        cfg['jogo'] = p
        json.dump(cfg, open(paths.CONFIG, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        out['ok'] = True
        r.destroy()

    def flip():
        lang.set_lang('pt' if lang.LANG == 'en' else 'en')
        retext()

    top = tk.Frame(r, bg=BG)
    top.pack(fill='x')
    tk.Label(top, text='Blacktop Studio', font=(UI, 16, 'bold'), fg=ACC, bg=BG).pack(side='left')
    widgets['lang'] = tk.Button(top, command=flip, font=(UI, 10), fg=FG, bg=FIELD, activebackground=EDGE,
                                activeforeground=FG, bd=0, padx=10, pady=2, cursor='hand2')
    widgets['lang'].pack(side='right')
    widgets['text'] = tk.Label(r, font=(UI, 11), fg=DIM, bg=BG, justify='left')
    widgets['text'].pack(anchor='w', pady=(10, 8))
    row = tk.Frame(r, bg=BG)
    row.pack(fill='x')
    e = tk.Entry(row, textvariable=var, font=(UI, 11), width=58, bg=FIELD, fg=FG, insertbackground=ACC_HI,
                 relief='flat', bd=6, highlightthickness=1, highlightbackground=EDGE, highlightcolor=ACC)
    e.pack(side='left', fill='x', expand=True)
    widgets['browse'] = tk.Button(row, command=browse, font=(UI, 10), fg=FG, bg=FIELD, activebackground=EDGE,
                                  activeforeground=FG, bd=0, padx=12, pady=5, cursor='hand2')
    widgets['browse'].pack(side='left', padx=(8, 0))
    widgets['msg'] = tk.Label(r, textvariable=msg, font=(UI, 10), bg=BG)
    widgets['msg'].pack(anchor='w', pady=(6, 12))
    bot = tk.Frame(r, bg=BG)
    bot.pack(fill='x')
    widgets['ok'] = tk.Button(bot, command=ok, font=(UI, 11, 'bold'), fg='#ffffff', bg=ACC,
                              activebackground=ACC_HI, activeforeground='#ffffff', disabledforeground='#d99a95',
                              bd=0, padx=26, pady=6, cursor='hand2')
    widgets['ok'].pack(side='right')
    widgets['cancel'] = tk.Button(bot, command=r.destroy, font=(UI, 11), fg=DIM, bg=BG, activebackground=FIELD,
                                  activeforeground=FG, bd=0, padx=14, pady=6, cursor='hand2')
    widgets['cancel'].pack(side='right', padx=(0, 8))
    var.trace_add('write', check)
    r.bind('<Return>', lambda ev: ok())
    r.bind('<Escape>', lambda ev: r.destroy())
    retext()
    r.update_idletasks()
    w, h = r.winfo_reqwidth(), r.winfo_reqheight()
    r.geometry(f'+{(r.winfo_screenwidth() - w) // 2}+{(r.winfo_screenheight() - h) // 2}')
    r.attributes('-topmost', True)
    r.after(300, lambda: r.attributes('-topmost', False))
    r.mainloop()
    return out['ok']


if __name__ == '__main__':
    ask()
