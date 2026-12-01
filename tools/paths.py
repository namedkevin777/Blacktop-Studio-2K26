"""Acha a pasta do NBA 2K26 sozinho (para o mod funcionar em qualquer PC).

Ordem: config.json do mod ({"jogo": "C:\\...\\NBA 2K26"}) -> bibliotecas da Steam
(registro + libraryfolders.vdf) -> caminho padrão.
"""
import json, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(HERE, 'config.json')
DEFAULT = r'D:\SteamLibrary\steamapps\common\NBA 2K26'
EXE = 'NBA2K26.exe'


def _ok(p):
    return bool(p) and os.path.isfile(os.path.join(p, EXE))


def _steam_libraries():
    roots = []
    try:
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam'),
                          (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ('SteamPath', 'InstallPath'):
                        try:
                            roots.append(winreg.QueryValueEx(k, name)[0])
                        except OSError:
                            pass
            except OSError:
                pass
    except ImportError:
        pass
    roots.append(r'C:\Program Files (x86)\Steam')
    libs = []
    for r in roots:
        r = os.path.normpath(r)
        libs.append(r)
        try:
            txt = open(os.path.join(r, 'steamapps', 'libraryfolders.vdf'), encoding='utf-8', errors='replace').read()
            libs += [p.replace('\\\\', '\\') for p in re.findall(r'"path"\s+"([^"]+)"', txt)]
        except OSError:
            pass
    seen, out = set(), []
    for p in libs:
        if p.lower() not in seen:
            seen.add(p.lower())
            out.append(p)
    return out


def find_game():
    try:
        p = json.load(open(CONFIG, encoding='utf-8-sig')).get('jogo')
        if _ok(p):
            return p
    except (OSError, ValueError, AttributeError):
        pass
    for lib in _steam_libraries():
        p = os.path.join(lib, 'steamapps', 'common', 'NBA 2K26')
        if _ok(p):
            return p
    return DEFAULT


GAME = find_game()
MODS = os.path.join(GAME, 'mods')


def venuelab_tools():
    """Pasta tools do 2K VenueLab (só para ferramentas de textura; opcional)."""
    for p in (os.path.join(HERE, '2K VenueLab 2.15', 'app', 'tools'),):
        if os.path.isdir(p):
            return p
    return None


if __name__ == '__main__':
    print('jogo:', GAME, '(ok)' if _ok(GAME) else '(NAO ENCONTRADO - crie config.json com {"jogo": "..."})')
