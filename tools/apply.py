"""Apply a translation to the UEDAIP-Source checkout.

  python -I apply.py [--lang es] [--branch bw] [--report report.md] [--strict]

Every file that has a translation is first restored from the git commit (HEAD, i.e. the
mod's original English) and then the tables are applied, so the result is always the
same and the script can be re-run after any mod update.

translations/<lang>/<branch>/
  maps/<mission>.json      string tables for campaign/**/<mission>/staredit/scenario.chk
  briefing/<mission>.json  {English: translation} for "name =" lines of briefing.ini
  rez_lines.json           {English line: translated line} for rez/*.txt
  stat_txt.official.json   official Blizzard translation (made by official.py)
  stat_txt.json            own translation of strings changed/added by the mod
  tips_txt.official.json, tips_txt.json   same for loading tips
  rez_json/<name>.json     {Key: raw value} for rez/<name>.json (RC3.json...)
  remove.json              {path: reason} files of the mod to delete (e.g. copies of
                           original voice lines that hide the localized dub)

--report writes a Markdown summary (strings skipped because the English changed).
--strict exits with code 1 if anything was skipped or not found.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import glob, json, os, subprocess, sys

import config, chk_text, rez_text


def git(*args, **kw):
    return subprocess.run(['git', '-C', config.REPO, *args], check=True, **kw)


def restore(rel):
    git('checkout', 'HEAD', '--', rel)


def tracked():
    out = subprocess.run(['git', '-C', config.REPO, 'ls-files'], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def find(files, suffix):
    """Tracked files ending with suffix (case-insensitive)."""
    suffix = suffix.lower()
    return [f for f in files if f.lower().endswith(suffix)]


def load(p):
    return json.load(open(p, encoding='utf-8'))


def main():
    p = config.parser(__doc__.splitlines()[0])
    p.add_argument('--report')
    p.add_argument('--strict', action='store_true')
    a = p.parse_args()
    tr = config.tr_dir(a.lang, a.branch)
    if not os.path.isdir(tr):
        raise SystemExit(f'no translation at {tr}')
    files = tracked()
    problems, log = [], []

    def say(s):
        print(s)
        log.append(s)

    for table in sorted(glob.glob(os.path.join(tr, 'maps', '*.json'))):
        mission = os.path.splitext(os.path.basename(table))[0]
        hits = find(files, f'/{mission}/staredit/scenario.chk')
        if len(hits) != 1:
            problems.append(f'maps/{mission}: {len(hits)} maps found in the repo')
            continue
        restore(hits[0])
        done, skipped = chk_text.apply(os.path.join(config.REPO, hits[0]), table)
        say(f'{hits[0]}: {done} strings')
        if skipped:
            problems.append(f'{mission}: English changed, not applied: ids {skipped}')

    for table in sorted(glob.glob(os.path.join(tr, 'briefing', '*.json'))):
        mission = os.path.splitext(os.path.basename(table))[0]
        hits = find(files, f'/{mission}/staredit/briefing.ini')
        if len(hits) != 1:
            problems.append(f'briefing/{mission}: {len(hits)} files found')
            continue
        restore(hits[0])
        say(f'{hits[0]}: {rez_text.lines_apply(os.path.join(config.REPO, hits[0]), load(table))} lines')

    lines = os.path.join(tr, 'rez_lines.json')
    if os.path.exists(lines):
        t = {k: v for k, v in load(lines).items() if not k.startswith('_')}
        for rel in [f for f in files if f.lower().startswith('rez/') and f.lower().endswith('.txt')]:
            restore(rel)
            n = rez_text.lines_apply(os.path.join(config.REPO, rel), t)
            if n:
                say(f'{rel}: {n} lines')

    for table in sorted(glob.glob(os.path.join(tr, 'rez_json', '*.json'))):
        hits = find(files, 'rez/' + os.path.basename(table))
        if len(hits) != 1:
            problems.append(f'rez_json/{os.path.basename(table)}: {len(hits)} files found')
            continue
        restore(hits[0])
        n, missing = rez_text.json_apply(os.path.join(config.REPO, hits[0]), load(table))
        say(f'{hits[0]}: {n} strings')
        if missing:
            problems.append(f'{hits[0]}: keys not found {missing}')

    for name in ('stat_txt', 'tips_txt'):
        parts = [os.path.join(tr, f'{name}.official.json'), os.path.join(tr, f'{name}.json')]
        parts = [x for x in parts if os.path.exists(x)]
        hits = find(files, f'rez/{name}.xml')
        if not parts or len(hits) != 1:
            continue
        table = {}
        for x in parts:                  # own translation overrides the official one
            table.update(load(x))
        restore(hits[0])
        n, missing = rez_text.xml_apply(os.path.join(config.REPO, hits[0]), table)
        say(f'{hits[0]}: {n} strings')
        if missing:
            problems.append(f'{hits[0]}: ids not found {missing}')

    rem = os.path.join(tr, 'remove.json')
    if os.path.exists(rem):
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
            f.write(f'## UEDAIP translation ({a.lang}, {a.branch})\n\n')
            f.write('### Needs attention\n\n' + ('\n'.join(f'- {x}' for x in problems) if problems else 'Nothing: every string applied.') + '\n\n')
            f.write('<details><summary>Applied</summary>\n\n```\n' + '\n'.join(log) + '\n```\n</details>\n')
    if a.strict and problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
