"""Usado nas Opcoes de inicializacao da Steam:

  "<pasta do mod>\\runtime\\pythonw.exe" -I "<pasta do mod>\\steam_launch.pyw" %command%

A Steam troca %command% pelo jogo que ela ia abrir. Este programa abre o
overlay escondido (F8 mostra) e depois roda o jogo, esperando ele fechar.
Se a Steam abrir o modo COM EAC (start_protected_game.exe), o overlay NAO e
aberto: com o anti-cheat ligado nao mexemos na memoria do jogo.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
cmd = sys.argv[1:]
LOG = os.path.join(HERE, 'work', 'steam_launch_log.txt')

with open(LOG, 'a', encoding='utf-8') as f:
    f.write(repr(cmd) + '\n')

eac = any('start_protected_game' in c.lower() for c in cmd)
if not eac:
    subprocess.Popen([sys.executable, '-I', os.path.join(HERE, 'overlay_blacktop.pyw'), '--bg'],
                     cwd=HERE, creationflags=0x00000008 | 0x00000200)  # DETACHED | NEW_GROUP
if cmd:
    game_dir = os.path.dirname(cmd[0]) or None
    sys.exit(subprocess.call(cmd, cwd=game_dir))
