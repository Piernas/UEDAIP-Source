"""List what is NEW in the mod and has no translation yet.

  python -I todo.py [--lang es] [--branch bw] [--report todo.md]

Runs extract.py on a temporary copy of translations/<lang>/<branch> (the real tables
are not touched) and compares the result with the tables in the repo. Reported:

  - maps: visible strings that are new or whose English changed, and new maps
  - rez/<name>.xml (stat_txt, tips_txt...): new strings without translation
  - briefing.ini choices and load-screen lines (rez_lines.json) that are new

Entries that are already in the tables with an empty translation (left in English on
purpose, or still pending) are not reported again. Exit code 0 always; the CI turns the
report into an issue.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import contextlib, glob, io, json, shutil, tempfile

import config


def load(p, default=None):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def compare(old_dir, new_dir):
    """[(section, [lines])] with what is new in new_dir compared with old_dir."""
    out = []

    # maps/<mission>.json: [{id, type, en, tr}]
    for p in sorted(glob.glob(os.path.join(new_dir, 'maps', '*.json'))):
        name = os.path.basename(p)
        old = load(os.path.join(old_dir, 'maps', name))
        known = {(e['id'], e['en']) for e in old} if old is not None else set()
        new = [e for e in load(p) if not e.get('tr') and (e['id'], e['en']) not in known]
        if new:
            head = f'maps/{name}' + (' (NEW MAP)' if old is None else '')
            out.append((head, [f"id {e['id']} ({e['type']}): {e['en']}" for e in new]))

    # <name>.pending.json: [{id, en}] strings of rez/<name>.xml still to translate
    for p in sorted(glob.glob(os.path.join(new_dir, '*.pending.json'))):
        name = os.path.basename(p)
        known = {(e['id'], e['en']) for e in load(os.path.join(old_dir, name), [])}
        new = [e for e in load(p) if (e['id'], e['en']) not in known]
        if new:
            out.append((name.replace('.pending.json', '.json') + f' (rez/{name.split(".")[0]}.xml)',
                        [f"id {e['id']}: {e['en']}" for e in new]))

    # {English: translation} tables
    for rel in ['rez_lines.json'] + [os.path.relpath(p, new_dir) for p in
                                     sorted(glob.glob(os.path.join(new_dir, 'briefing', '*.json')))]:
        new_t = load(os.path.join(new_dir, rel))
        if new_t is None:
            continue
        old_t = load(os.path.join(old_dir, rel), {})
        new = [k for k, v in new_t.items() if not v and k not in old_t]
        if new:
            out.append((rel.replace(os.sep, '/'), new))
    return out


def main():
    p = config.parser(__doc__.splitlines()[0])
    p.add_argument('--report')
    a = p.parse_args()
    real = config.tr_dir(a.lang, a.branch)
    with tempfile.TemporaryDirectory() as root:
        tmp = os.path.join(root, 'translations', a.lang, a.branch)
        if os.path.isdir(real):
            shutil.copytree(real, tmp)
        config.ROOT = root                 # extract.py writes through config.tr_dir()
        import extract
        sys.argv = ['extract.py', '--lang', a.lang, '--branch', a.branch]
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            extract.main()
        found = compare(real, tmp)

    n = sum(len(x) for _, x in found)
    lines = []
    for head, items in found:
        lines.append(f'**{head}** ({len(items)})\n')
        for x in items:
            x = x.replace('\n', ' / ')
            lines.append(f'- {x[:300]}')
        lines.append('')
    text = '\n'.join(lines) if found else 'Nothing new to translate.'
    print(f'{n} new strings to translate')
    print(text)
    if a.report:
        with open(a.report, 'w', encoding='utf-8') as f:
            f.write(text + '\n')


if __name__ == '__main__':
    main()
