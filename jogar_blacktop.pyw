"""Abre o overlay do Blacktop (escondido, F8 mostra) e depois o NBA 2K26 pela Steam.
Na janela da Steam, escolha a opcao sem EAC, como sempre.
Na 1a vez pergunta a pasta do jogo (ja preenchida com a que o mod achou).
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
import paths  # noqa: E402

if not os.path.exists(paths.CONFIG):
    import setup_path
    if not setup_path.ask():
        sys.exit()
subprocess.Popen([sys.executable, '-I', os.path.join(HERE, 'overlay_blacktop.pyw'), '--bg'],
                 cwd=HERE, creationflags=0x00000008 | 0x00000200)  # DETACHED | NEW_GROUP
os.startfile('steam://rungameid/3472040')
