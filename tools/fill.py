"""Merge {id: translation} drafts into a mission table without touching the English.

  python -I fill.py <maps/mission.json> <draft.json>

null or "" leaves the entry untranslated. Unknown ids are reported.
Useful when a translator (or a model) produces only the translations.
"""
import json, sys


def main(table_path, draft_path):
    table = json.load(open(table_path, encoding='utf-8'))
    draft = json.load(open(draft_path, encoding='utf-8'))
    ids = {str(e['id']) for e in table}
    n = 0
    for e in table:
        v = draft.get(str(e['id']))
        if v is not None:
            e['tr'] = v
            n += 1
    json.dump(table, open(table_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    unknown = sorted(set(draft) - ids)
    print(f'{n} entries merged into {table_path}' + (f'; unknown ids: {unknown}' if unknown else ''))


if __name__ == '__main__':
    main(*sys.argv[1:3])
