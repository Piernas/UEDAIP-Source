"""Extract every translatable text of a mod into tables, without Blizzard's texts.

  python -I extract.py [--lang xx] [--branch bw]

For other mods, or for languages where the official translation is not wanted. Reads
the checkout (UEDAIP_REPO) at its git commit and creates/updates
translations/<lang>/<branch>/:

  maps/<mission>.json      every visible string of campaign/**/staredit/scenario.chk
                           (and of the .scx/.scm maps),
                           with "tr" empty (adds "ref" only if official/ exists)
  <name>.pending.json      every string of rez/<name>.xml (stat_txt, tips_txt...) that
                           has letters; translate them into <name>.json {id: text}
  briefing/<mission>.json  {English: ""} for the "name =" lines of briefing.ini
  rez_lines.json           {English line: ""} for rez/*.txt and campaign/**/rez/*.txt

Existing translations are kept. apply.py skips empty entries, so the tables can be
applied while they are still being filled in. Other files that contain text are only
listed at the end (rez/*.json like RC3.json, samase/*.ini tooltips): those are
translated by hand with rez_json/<name>.json and ini_terms.json (see README).
Packaged maps (campaign/**/<name>.scx/.scm) are read too: maps/<name>.json for their
scenario.chk, briefing/<name>.json and rez_lines.json for the texts inside them.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import html, json, re, subprocess

import config, official

LETTERS = re.compile('[A-Za-z]')


def ls():
    out = subprocess.run(['git', '-C', config.REPO, 'ls-files'], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def show(rel):
    data = subprocess.run(['git', '-C', config.REPO, 'show', 'HEAD:' + rel], capture_output=True, check=True).stdout
    return data.decode('utf-8-sig', 'replace').replace('\r\n', '\n')


def load(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(data, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def merge_keys(path, keys):
    """{English: translation}: keep what is translated, add new keys with ''."""
    old = load(path, {})
    new = {k: old.get(k, '') for k in keys}
    save(path, new)
    return sum(1 for v in new.values() if not v)


def main():
    p = config.parser(__doc__.splitlines()[0])
    a = p.parse_args()
    out = config.tr_dir(a.lang, a.branch)
    files = ls()
    low = [f.lower() for f in files]

    # maps (same tables as official.py maps; "ref" only when official/ has the maps)
    official.maps(a.lang, a.branch)

    # rez/<name>.xml string tables
    for f in files:
        if not (f.lower().startswith('rez/') and f.lower().endswith('.xml') and f.count('/') == 1):
            continue
        name = os.path.basename(f)[:-4]
        x = show(f)
        strings = [(i, html.unescape(v)) for i, v in re.findall(r'<id>([^<]*)</id>\s*<value>(.*?)</value>', x, re.S)]
        done = load(os.path.join(out, f'{name}.json'), {})
        done.update(load(os.path.join(out, f'{name}.official.json'), {}))
        pending = [{'id': i, 'en': v} for i, v in strings if LETTERS.search(v) and not done.get(i)]
        save(os.path.join(out, f'{name}.pending.json'), pending)
        print(f'{f}: {len(strings)} strings, {len(pending)} to translate -> {name}.pending.json')

    # briefing.ini choices
    for f in files:
        if f.lower().endswith('/staredit/briefing.ini'):
            mission = f.split('/')[-3].lower()
            keys = [l[7:].strip() for l in show(f).split('\n') if l.startswith('name = ')]
            todo = merge_keys(os.path.join(out, 'briefing', f'{mission}.json'), keys)
            print(f'{f}: {len(keys)} lines, {todo} to translate')

    # load screens, epilogues, per-mission screens
    keys = []

    def add_lines(text):
        for l in text.replace('\r\n', '\n').split('\n'):
            if l.strip() and not l.lstrip().startswith('</') and LETTERS.search(l) and l not in keys:
                keys.append(l)

    for f in files:
        fl = f.lower()
        if fl.endswith('.txt') and (fl.startswith('rez/') or (fl.startswith('campaign/') and '/rez/' in fl)):
            add_lines(show(f))

    # texts inside packaged maps (.scx/.scm): staredit\briefing.ini, rez\*.txt
    from mpq import MPQ
    for mission, rel in official.map_list(files):
        if rel.lower().endswith('.chk'):
            continue
        data = subprocess.run(['git', '-C', config.REPO, 'show', 'HEAD:' + rel], capture_output=True, check=True).stdout
        m = MPQ(data=data)
        for name in (m.read('(listfile)') or b'').decode('latin-1').split():
            low = name.lower()
            if m.find(name) is None:
                continue
            if low == 'staredit\\briefing.ini':
                text = m.read(name).decode('utf-8-sig', 'replace').replace('\r\n', '\n')
                bkeys = [l[7:].strip() for l in text.split('\n') if l.startswith('name = ')]
                todo = merge_keys(os.path.join(out, 'briefing', f'{mission}.json'), bkeys)
                print(f'{rel} ({name}): {len(bkeys)} lines, {todo} to translate')
            elif low.startswith('rez\\') and low.endswith('.txt'):
                add_lines(m.read(name).decode('utf-8-sig', 'replace'))
    if keys:
        todo = merge_keys(os.path.join(out, 'rez_lines.json'), keys)
        print(f'rez_lines.json: {len(keys)} lines, {todo} to translate')

    # only listed
    other = [f for f in files if f.lower().startswith('rez/') and f.lower().endswith('.json')
             and not f.lower().endswith('.ui.json') and '"Value"' in show(f)]
    tips = [f for f in files if f.lower().startswith('samase/') and f.lower().endswith('.ini')
            and re.search(r'(?m)^\s*text\s*=', show(f))]
    if other:
        print('Key/Value json with text (translate with rez_json/<name>.json):', ', '.join(other))
    if tips:
        print('samase tooltips (translate with ini_terms.json):', ', '.join(tips))


if __name__ == '__main__':
    main()
