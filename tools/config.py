"""Shared paths and options for the UEDAIP translation tools.

Paths can be overridden with environment variables:
  UEDAIP_REPO     checkout of UEDAIP-Source (default: ../UEDAIP-Source next to this folder)
  STARCRAFT_DIR   StarCraft Remastered install (default: read from the registry);
                  only needed by tools that read the game's CASC (official.py, voices.py)

Every tool accepts --lang (translation language, default es) and --branch (UEDAIP
branch the translation is for: bw, vanilla, beyond; default bw).
"""
import argparse
import os

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
REPO = os.path.normpath(os.environ.get('UEDAIP_REPO') or os.path.join(ROOT, '..', 'UEDAIP-Source'))
OFFICIAL = os.path.join(ROOT, 'official')          # extracted Blizzard texts (not in git)

# translation language -> StarCraft Remastered locale
LOCALES = {'es': 'esES', 'mx': 'esMX', 'ko': 'koKR', 'de': 'deDE', 'fr': 'frFR', 'it': 'itIT',
           'pl': 'plPL', 'pt': 'ptBR', 'ru': 'ruRU', 'ja': 'jaJP', 'zh': 'zhCN', 'tw': 'zhTW'}


def game_dir():
    if os.environ.get('STARCRAFT_DIR'):
        return os.environ['STARCRAFT_DIR']
    try:
        import winreg
        for root in (r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',
                     r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'):
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sub:
                        try:
                            if winreg.QueryValueEx(sub, 'DisplayName')[0] == 'StarCraft':
                                return winreg.QueryValueEx(sub, 'InstallLocation')[0]
                        except OSError:
                            pass
    except (ImportError, OSError):
        pass
    raise SystemExit('StarCraft install not found: set STARCRAFT_DIR')


def tr_dir(lang, branch):
    """translations/<lang>/<branch>"""
    return os.path.join(ROOT, 'translations', lang, branch)


def parser(description):
    p = argparse.ArgumentParser(description=description)
    p.add_argument('--lang', default='es', help='translation language (default: es)')
    p.add_argument('--branch', default='bw', help='UEDAIP branch: bw, vanilla, beyond (default: bw)')
    return p


def locale(lang):
    return LOCALES.get(lang, lang)
