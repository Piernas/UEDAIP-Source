"""Use Blizzard's official translation as the base of a UEDAIP translation.

  python -I official.py extract [--lang es]        copy official texts out of the game (CASC)
  python -I official.py rez     [--lang es] [--branch bw]
  python -I official.py maps    [--lang es] [--branch bw]

extract  needs the game installed with that language. Writes official/<locale>/ and
         official/enUS/ (rez/* and campaign/**/scenario.chk). Only files installed
         locally can be read; English campaign maps are usually not installed.
rez      for every rez/<name>.xml of the mod that the game also has (stat_txt, tips_txt,
         GLUHIST, network...): strings whose English is
         identical to Blizzard's enUS get the official translation
         (<name>.official.json); the rest go to <name>.pending.json with the official
         text of the same id as "ref", for a translator.
maps     creates/updates maps/<mission>.json for every mission of the mod (read from the
         git commit, i.e. English). Keeps existing translations whose English did not
         change, and adds "ref": the official translation of the same string ID in
         Blizzard's original mission (UEDAIP kept Blizzard's string IDs).
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import html, json, os, re, subprocess

import config
from visible import analyse, decode

ESC = re.compile(r'\\(u[0-9a-fA-F]{4}|[nrt"\\/])')


def unescape(v):
    def r(m):
        s = m.group(1)
        if s[0] == 'u':
            return chr(int(s[1:], 16))
        return {'n': '\n', 'r': '\r', 't': '\t'}.get(s, s)
    return ESC.sub(r, v)


def to_mod_format(v):
    """Official json value ('Name\\u0000*\\u0000Category', escaped) -> UEDAIP xml value.
    Blizzard's esES has at least one typo, 'Ragnasaurio\\\\00Planeta…' (a literal \\00
    instead of \\u0000): it is treated as a separator too. A stray backslash would make
    the xml -> json conversion invalid (mtl.dll then shows ??? for every name)."""
    return re.split(r'\x00|\\0+', unescape(v))[0]


def dash_id(k):
    """UEDAIP xml uses FIRST_UNIT_STRING_5, Blizzard's json FIRST_UNIT_STRING-5."""
    return re.sub(r'_(\d+)$', r'-\1', k)


def load_official_json(locale, name):
    p = os.path.join(config.OFFICIAL, locale, 'rez', name)
    return {e['Key']: e['Value'] for e in json.load(open(p, encoding='utf-8-sig'))}


def git_show(rel):
    return subprocess.run(['git', '-C', config.REPO, 'show', 'HEAD:' + rel], capture_output=True, check=True).stdout


def extract(lang):
    from casc import CASC
    c = CASC(config.game_dir())
    n = missing = 0
    for p in sorted(c.root()):
        low = p.lower()
        for loc in ('enUS', config.locale(lang)):
            pre = f'locales/{loc.lower()}/assets/'
            if not low.startswith(pre):
                continue
            rest = low[len(pre):]
            if not (rest.startswith('rez/') or (rest.startswith('campaign/') and rest.endswith('scenario.chk'))):
                continue
            if rest.endswith(('.wav', '.ogg', '.pcx', '.dds', '.grp', '.webm', '.png')):
                continue
            d = c.read(p)
            if d is None:
                missing += 1
                continue
            dst = os.path.join(config.OFFICIAL, loc, *p.split('/')[3:])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(d)
            n += 1
    print(f'{n} files extracted to {config.OFFICIAL} ({missing} listed but not installed)')


def rez(lang, branch):
    loc = config.locale(lang)
    out = config.tr_dir(lang, branch)
    os.makedirs(out, exist_ok=True)
    # every rez/<name>.xml of the mod that Blizzard also ships (stat_txt, tips_txt,
    # GLUHIST, network...)
    ls = subprocess.run(['git', '-C', config.REPO, 'ls-files', 'rez'], capture_output=True, text=True, check=True).stdout
    names = sorted(os.path.basename(f)[:-4] for f in ls.splitlines()
                   if f.lower().endswith('.xml') and f.count('/') == 1
                   and os.path.exists(os.path.join(config.OFFICIAL, 'enUS', 'rez', os.path.basename(f)[:-4] + '.json')))
    for name in names:
        x = git_show(f'rez/{name}.xml').decode('utf-8-sig')
        mod = {i: html.unescape(v).replace('\r\n', '\n')
               for i, v in re.findall(r'<id>([^<]*)</id>\s*<value>(.*?)</value>', x, re.S)}
        en = load_official_json('enUS', name + '.json')
        tr = load_official_json(loc, name + '.json')
        same, pending = {}, []
        for k, v in mod.items():
            kj = k if k in en else dash_id(k)
            if kj in en and to_mod_format(en[kj]).replace('\r\n', '\n') == v and kj in tr:
                same[k] = to_mod_format(tr[kj])
            elif re.search('[A-Za-z]', v):
                e = {'id': k, 'en': v}
                if kj in tr:
                    e['ref'] = to_mod_format(tr[kj])
                pending.append(e)
        json.dump(same, open(os.path.join(out, f'{name}.official.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(pending, open(os.path.join(out, f'{name}.pending.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{name}: {len(mod)} strings, {len(same)} with official translation, {len(pending)} to translate')


def flatten(s):
    """Official transmission ('     NAME\\n     text...') -> 'NAME\\ntext'."""
    s = s.replace('\r\n', '\n')
    lines = s.split('\n')
    if len(lines) > 1 and all(l.startswith(' ') or not l for l in lines) and lines[0].strip():
        return lines[0].strip() + '\n' + ' '.join(l.strip() for l in lines[1:] if l.strip())
    return s


SCX_CHK = 'staredit\\scenario.chk'


def map_list(files):
    """[(mission, path)] of the maps of a mod: unpacked campaign/**/<mission>/staredit/
    scenario.chk, and packaged campaign/**/<name>.scx/.scm (mission = name, lowercase)."""
    out = []
    for rel in sorted(files):
        low = rel.lower()
        if low.endswith('/staredit/scenario.chk'):
            out.append((rel.split('/')[-3].lower(), rel))
        elif low.startswith('campaign/') and low.endswith(('.scx', '.scm')):
            out.append((os.path.splitext(os.path.basename(rel))[0].lower(), rel))
    return out


def map_chk(rel, data):
    """scenario.chk bytes of a map file (unpacked chk or .scx/.scm archive)."""
    if rel.lower().endswith('.chk'):
        return data
    from mpq import MPQ
    return MPQ(data=data).read(SCX_CHK)


def maps(lang, branch):
    loc = config.locale(lang)
    out = os.path.join(config.tr_dir(lang, branch), 'maps')
    os.makedirs(out, exist_ok=True)
    ls = subprocess.run(['git', '-C', config.REPO, 'ls-files', 'campaign'], capture_output=True, text=True, check=True).stdout
    official = {}
    base = os.path.join(config.OFFICIAL, loc, 'campaign')
    for r, _, fs in os.walk(base):
        for f in fs:
            if f.lower() == 'scenario.chk':
                official[os.path.relpath(os.path.join(r, f), base).replace(os.sep, '/').lower()] = os.path.join(r, f)
    total = 0
    for mission, rel in map_list(ls.splitlines()):
        _, _, vis = analyse(map_chk(rel, git_show(rel)))
        key = rel.lower()[len('campaign/'):]
        of = official.get(key)
        if not of:   # variants of a mission (vanilla: protoss06rtl, protoss06sd -> protoss06)
            of = official.get(re.sub(r'(\d+)[a-z]+(/staredit/scenario\.chk)$', r'\1\2', key))
        ref = {}
        if of:
            _, _, vo = analyse(open(of, 'rb').read())
            ref = {sid: flatten(decode(s)) for sid, k, s in vo}
        path = os.path.join(out, mission + '.json')
        old = {}
        if os.path.exists(path):
            old = {(e['id'], e['en']): e.get('tr', '') for e in json.load(open(path, encoding='utf-8'))}
        table = []
        for sid, kinds, s in vis:
            en = s.decode('utf-8', 'replace').replace('\r\n', '\n')
            e = {'id': sid, 'type': ','.join(kinds), 'en': en, 'tr': old.get((sid, en), '')}
            if sid in ref:
                e['ref'] = ref[sid]
            table.append(e)
        json.dump(table, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        todo = sum(1 for e in table if not e['tr'])
        total += todo
        print(f'{mission:10} {len(table):4} strings, {sum("ref" in e for e in table):4} with official ref, {todo:4} untranslated')
    print('untranslated in total:', total)


if __name__ == '__main__':
    p = config.parser(__doc__.splitlines()[0])
    p.add_argument('step', choices=['extract', 'rez', 'maps'])
    a = p.parse_args()
    {'extract': lambda: extract(a.lang), 'rez': lambda: rez(a.lang, a.branch), 'maps': lambda: maps(a.lang, a.branch)}[a.step]()
