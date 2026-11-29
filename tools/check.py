"""Check the formatting of translated map tables.

  python -I check.py translations/es/bw/maps/*.json

Errors (must be fixed):
  - transmission ("   NAME\\n   text" in English) not written as "NAME\\ntext"
    (or with exactly the same leading spaces as the English)
  - control characters (\\u0001-\\u001f except \\n) missing or extra
  - leading spaces / line breaks / control codes of other texts not kept
  - objectives with a different number of lines
Warnings: untranslated entries, translation identical to English, English words left.
Exit code 1 if there are errors.
"""
import json, re, sys

TRANS = re.compile(r'^ {6,}\S[^\n]*\n {6,}')
CTRL = re.compile(r'[\x01-\x09\x0b-\x1f]')
ENGLISH = re.compile(r'\b(the|and|you|your|with|have|will|this|that|Captain|Admiral|Commander|Lieutenant|UED)\b')


def check(path):
    errors, warnings = [], []
    for e in json.load(open(path, encoding='utf-8')):
        en, tr, i = e['en'], e.get('tr', ''), e['id']
        if not tr:
            warnings.append(f'{i}: not translated')
            continue
        if TRANS.match(en) and 'transmission' in e['type']:
            exact = tr.startswith(' ') and re.match(r'^ *', tr).group(0) == re.match(r'^ *', en).group(0)
            if not exact and (tr.startswith(' ') or '\n' not in tr):
                errors.append(f'{i}: transmission must be "NAME\\ntext" without indentation (or with the exact English indentation)')
        else:
            lead_en = re.match(r'^[\s\x00-\x1f]*', en).group(0)
            lead_tr = re.match(r'^[\s\x00-\x1f]*', tr).group(0)
            if lead_en != lead_tr:
                errors.append(f'{i}: start (spaces/breaks/codes) differs: {lead_en!r} vs {lead_tr!r}')
            if 'objectives' in e['type'] and en.count('\n') != tr.count('\n'):
                errors.append(f'{i}: objectives with a different number of lines')
        if sorted(CTRL.findall(en)) != sorted(CTRL.findall(tr)):
            errors.append(f'{i}: control codes differ: {CTRL.findall(en)} vs {CTRL.findall(tr)}')
        if tr == en and len(en) > 12:
            warnings.append(f'{i}: identical to English')
        m = ENGLISH.search(tr)
        if m:
            warnings.append(f'{i}: English word "{m.group(0)}"')
    return errors, warnings


if __name__ == '__main__':
    total = 0
    for p in sys.argv[1:]:
        err, warn = check(p)
        total += len(err)
        print(f'== {p}: {len(err)} errors, {len(warn)} warnings')
        for x in err:
            print('  ERROR', x)
        for x in warn:
            print('  warning', x)
    sys.exit(1 if total else 0)
