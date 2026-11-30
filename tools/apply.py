"""Apply a translation to the UEDAIP-Source checkout.

  python -I apply.py [--lang es] [--branch bw] [--layout replace|locale]
                     [--report report.md] [--strict]

Every file that has a translation is first taken from the git commit (HEAD, i.e. the
mod's original English) and then the tables are applied, so the result is always the
same and the script can be re-run after any mod update.

--layout replace (default): the English files are overwritten with the translation and
  the files in remove.json are deleted. Gives a mod that is only in that language.
--layout locale: the English files are left untouched and the translated copies are
  written to locales/<locale>/Assets/<same path> (e.g. locales/esES/Assets/rez/...).
  The game loads them only when it runs in that language, so several languages can
  ship inside the same mod. remove.json is not applied (a locale folder cannot hide
  a file of the mod; those copies have to be removed from the mod itself).

translations/<lang>/<branch>/
  maps/<mission>.json      string tables for campaign/**/<mission>/staredit/scenario.chk,
                           or for packaged maps campaign/**/<mission>.scx (the chk and the
                           briefing.ini / rez/*.txt inside are rewritten with mpq.py)
  briefing/<mission>.json  {English: translation} for "name =" lines of briefing.ini
  rez_lines.json           {English line: translated line} for rez/*.txt and
                           campaign/**/rez/*.txt (per-mission screens)
  stat_txt.official.json   official Blizzard translation (made by official.py)
  stat_txt.json            own translation of strings changed/added by the mod
  tips_txt.official.json, tips_txt.json   same for loading tips
  stat_txt.add.json        {id: text} new entries appended to stat_txt.xml: keys that
                           samase plugins look up (mtl.dll: ARMOR_TYPE_1-3, DAMAGE_TYPE_1-4)
  rez_json/<name>.json     {Key: raw value} for rez/<name>.json (RC3.json...)
  ini_terms.json           {"samase/mtl.ini": {"key": "text", "replace": [[en, tr]...]}}
                           term replacements inside 'key = value' lines (tooltips)
  remove.json              {path: reason} files of the mod to delete (e.g. copies of
                           original voice lines that hide the localized dub)

--report writes a Markdown summary (strings skipped because the English changed).
--strict exits with code 1 if anything was skipped or not found.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import glob, json, os, shutil, subprocess, sys, tempfile

import config, chk_text, official, rez_text
from mpq import MPQ, replace_files

LOCALE_DIR = None        # set by --layout locale: locales/<locale>/Assets inside the repo


def git(*args, **kw):
    return subprocess.run(['git', '-C', config.REPO, *args], check=True, **kw)


def restore(rel):
    """English file from HEAD, ready to be translated; returns the path to write to."""
    if LOCALE_DIR is None:
        git('checkout', 'HEAD', '--', rel)
        return os.path.join(config.REPO, rel)
    # --filters: same line endings as a checkout of the file on this machine
    data = git('cat-file', '--filters', f'HEAD:{rel}', capture_output=True).stdout
    path = os.path.join(config.REPO, LOCALE_DIR, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return path


def unused(path):
    """A file restored but with nothing to translate: drop the locale copy."""
    if LOCALE_DIR is not None:
        os.remove(path)


def tracked():
    out = subprocess.run(['git', '-C', config.REPO, 'ls-files'], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def find(files, suffix):
    """Tracked files ending with suffix (case-insensitive)."""
    suffix = suffix.lower()
    return [f for f in files if f.lower().endswith(suffix)]


def exact(files, rel):
    """Tracked files with exactly this path (case-insensitive)."""
    return [f for f in files if f.lower() == rel.lower()]


def load(p):
    return json.load(open(p, encoding='utf-8'))


def filled(table):
    """Drop comments ('_...') and entries not translated yet (empty), so a table made by
    extract.py can be applied while it is still being filled in."""
    return {k: v for k, v in table.items() if v and not k.startswith('_')}


def main():
    p = config.parser(__doc__.splitlines()[0])
    p.add_argument('--report')
    p.add_argument('--strict', action='store_true')
    p.add_argument('--layout', choices=('replace', 'locale'), default='replace',
                   help='replace: overwrite the English files (default); '
                        'locale: write to locales/<locale>/Assets/')
    a = p.parse_args()
    tr = config.tr_dir(a.lang, a.branch)
    if not os.path.isdir(tr):
        raise SystemExit(f'no translation at {tr}')
    global LOCALE_DIR
    if a.layout == 'locale':
        LOCALE_DIR = os.path.join('locales', config.locale(a.lang), 'Assets')
        # start from a clean locale folder (only this language; other locales untouched)
        shutil.rmtree(os.path.join(config.REPO, 'locales', config.locale(a.lang)), ignore_errors=True)
    files = tracked()
    if LOCALE_DIR is not None:
        files = [f for f in files if not f.lower().startswith('locales/')]
    problems, log = [], []

    def say(s):
        print(s)
        log.append(s)

    def rel_out(path):
        return os.path.relpath(path, config.REPO).replace(os.sep, '/')

    # packaged maps (.scx/.scm) are handled together with the texts inside them, below
    packed = {m: rel for m, rel in official.map_list(files) if not rel.lower().endswith('.chk')}

    for table in sorted(glob.glob(os.path.join(tr, 'maps', '*.json'))):
        mission = os.path.splitext(os.path.basename(table))[0]
        if mission in packed:
            continue
        hits = find(files, f'/{mission}/staredit/scenario.chk')
        if len(hits) != 1:
            problems.append(f'maps/{mission}: {len(hits)} maps found in the repo')
            continue
        path = restore(hits[0])
        done, skipped = chk_text.apply(path, table)
        say(f'{rel_out(path)}: {done} strings')
        if not done:
            unused(path)
        if skipped:
            problems.append(f'{mission}: English changed, not applied: ids {skipped}')

    for table in sorted(glob.glob(os.path.join(tr, 'briefing', '*.json'))):
        mission = os.path.splitext(os.path.basename(table))[0]
        if mission in packed:
            continue
        hits = find(files, f'/{mission}/staredit/briefing.ini')
        if len(hits) != 1:
            problems.append(f'briefing/{mission}: {len(hits)} files found')
            continue
        path = restore(hits[0])
        n = rez_text.lines_apply(path, filled(load(table)))
        say(f'{rel_out(path)}: {n} lines')
        if not n:
            unused(path)

    lines = os.path.join(tr, 'rez_lines.json')
    if os.path.exists(lines):
        t = filled(load(lines))
        # rez/*.txt and per-mission screens (vanilla: campaign/**/rez/pre_mission*.txt)
        for rel in [f for f in files if f.lower().endswith('.txt') and
                    (f.lower().startswith('rez/') or (f.lower().startswith('campaign/') and '/rez/' in f.lower()))]:
            path = restore(rel)
            n = rez_text.lines_apply(path, t)
            if n:
                say(f'{rel_out(path)}: {n} lines')
            else:
                unused(path)

    # packaged maps: scenario.chk (maps/<name>.json), staredit\briefing.ini
    # (briefing/<name>.json) and rez\*.txt (rez_lines.json) inside the archive
    lines_table = filled(load(lines)) if os.path.exists(lines) else {}
    for mission, rel in sorted(packed.items()):
        mtable = os.path.join(tr, 'maps', mission + '.json')
        btable = os.path.join(tr, 'briefing', mission + '.json')
        path = restore(rel)
        data = open(path, 'rb').read()
        m = MPQ(data=data)
        new, notes = {}, []
        with tempfile.TemporaryDirectory() as td:
            tmp = os.path.join(td, 'file')
            if os.path.exists(mtable):
                open(tmp, 'wb').write(m.read(official.SCX_CHK))
                done, skipped = chk_text.apply(tmp, mtable)
                if done:
                    new[official.SCX_CHK] = open(tmp, 'rb').read()
                notes.append(f'{done} strings')
                if skipped:
                    problems.append(f'{mission}: English changed, not applied: ids {skipped}')
            for name in (m.read('(listfile)') or b'').decode('latin-1').split():
                low = name.lower()
                if low == 'staredit\\briefing.ini' and os.path.exists(btable):
                    tab = filled(load(btable))
                elif low.startswith('rez\\') and low.endswith('.txt'):
                    tab = lines_table
                else:
                    continue
                if not tab or m.find(name) is None:
                    continue
                open(tmp, 'wb').write(m.read(name))
                n = rez_text.lines_apply(tmp, tab)
                if n:
                    new[name] = open(tmp, 'rb').read()
                    notes.append(f'{name}: {n} lines')
        if new:
            open(path, 'wb').write(replace_files(data, new))
            say(f'{rel_out(path)}: ' + ', '.join(notes))
        else:
            unused(path)

    for table in sorted(glob.glob(os.path.join(tr, 'rez_json', '*.json'))):
        hits = exact(files, 'rez/' + os.path.basename(table))
        if len(hits) != 1:
            problems.append(f'rez_json/{os.path.basename(table)}: {len(hits)} files found')
            continue
        path = restore(hits[0])
        n, missing = rez_text.json_apply(path, filled(load(table)))
        say(f'{rel_out(path)}: {n} strings')
        if missing:
            problems.append(f'{hits[0]}: keys not found {missing}')

    # rez/<name>.xml (stat_txt, tips_txt, GLUHIST, network...): <name>.official.json +
    # <name>.json; the same table also goes to rez/<name>.json when the mod ships one
    names = sorted({os.path.basename(x).split('.')[0] for x in glob.glob(os.path.join(tr, '*.json'))
                    if not x.endswith('.pending.json')})
    for name in names:
        parts = [os.path.join(tr, f'{name}.official.json'), os.path.join(tr, f'{name}.json')]
        parts = [x for x in parts if os.path.exists(x)]
        hits = exact(files, f'rez/{name}.xml')
        if not parts or len(hits) != 1:
            continue
        table = {}
        for x in parts:                  # own translation overrides the official one
            table.update(filled(load(x)))
        path = restore(hits[0])
        n, missing = rez_text.xml_apply(path, table)
        say(f'{rel_out(path)}: {n} strings')
        if missing:
            problems.append(f'{hits[0]}: ids not found {missing}')
        add = os.path.join(tr, f'{name}.add.json')
        if os.path.exists(add):
            new = rez_text.xml_add(path, filled(load(add)))
            say(f'{rel_out(path)}: {len(new)} strings added')
        twin = exact(files, f'rez/{name}.json')   # not locales/*/Assets/rez/ (other languages)
        if len(twin) == 1 and not os.path.exists(os.path.join(tr, 'rez_json', f'{name}.json')):
            path = restore(twin[0])
            raw = {k: json.dumps(v, ensure_ascii=False)[1:-1] for k, v in table.items()}
            n, _ = rez_text.json_apply(path, raw)
            if n:
                say(f'{rel_out(path)}: {n} strings')
            else:
                unused(path)

    # ini_terms.json: {"samase/mtl.ini": {"key": "text", "replace": [[en, tr], ...]}}
    terms = os.path.join(tr, 'ini_terms.json')
    if os.path.exists(terms):
        for rel, spec in load(terms).items():
            if rel.startswith('_'):
                continue
            hits = exact(files, rel)
            if len(hits) != 1:
                problems.append(f'ini_terms: {rel} not found')
                continue
            path = restore(hits[0])
            n = rez_text.terms_apply(path, spec['key'], spec['replace'])
            say(f'{rel_out(path)}: {n} lines')

    rem = os.path.join(tr, 'remove.json')
    if os.path.exists(rem) and LOCALE_DIR is not None:
        say('remove.json not applied (locale layout): those files must be removed from the mod itself')
    elif os.path.exists(rem):
        n = 0
        for rel in load(rem):
            if rel.startswith('_'):
                continue
            path = os.path.join(config.REPO, rel)
            if os.path.exists(path):
                os.remove(path)
                n += 1
        say(f'removed {n} files listed in remove.json')

    for x in problems:
        print('WARNING', x)
    if a.report:
        with open(a.report, 'w', encoding='utf-8') as f:
            f.write(f'## UEDAIP translation ({a.lang}, {a.branch}, {a.layout})\n\n')
            f.write('### Needs attention\n\n' + ('\n'.join(f'- {x}' for x in problems) if problems else 'Nothing: every string applied.') + '\n\n')
            f.write('<details><summary>Applied</summary>\n\n```\n' + '\n'.join(log) + '\n```\n</details>\n')
    if a.strict and problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
