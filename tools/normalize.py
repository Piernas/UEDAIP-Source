"""Apply consistent terminology to every map table of a translation.

  python -I normalize.py [--lang es] [--branch bw]

Rules come from translations/<lang>/normalize.json:
  [{"if_en": "regex or null", "find": "...", "replace": "..."}, ...]
A rule only applies to entries whose English matches "if_en" (always, if null).
Idempotent: can be run any number of times.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import glob, json, os, re

import config


def main():
    a = config.parser(__doc__.splitlines()[0]).parse_args()
    rules_p = os.path.join(config.ROOT, 'translations', a.lang, 'normalize.json')
    rules = json.load(open(rules_p, encoding='utf-8'))
    total = 0
    for p in sorted(glob.glob(os.path.join(config.tr_dir(a.lang, a.branch), 'maps', '*.json'))):
        table = json.load(open(p, encoding='utf-8'))
        n = 0
        for e in table:
            tr = e.get('tr', '')
            if not tr:
                continue
            new = tr
            for r in rules:
                if not r.get('if_en') or re.search(r['if_en'], e['en']):
                    new = new.replace(r['find'], r['replace'])
            if new != tr:
                e['tr'] = new
                n += 1
                print(f'  {os.path.basename(p)[:-5]}:{e["id"]}')
        if n:
            json.dump(table, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        total += n
    print(total, 'entries changed')


if __name__ == '__main__':
    main()
