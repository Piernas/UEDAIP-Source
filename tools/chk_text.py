"""Inject translated strings into a scenario.chk.

Table format (translations/<lang>/<branch>/maps/<mission>.json):
  [{"id": 27, "type": "transmission", "en": "...", "tr": "...", "ref": "..."}, ...]
  en   English text of the mod (line breaks as \\n)
  tr   translation ("" = keep English)
  ref  official Blizzard translation of the same string ID in the original mission, if
       any (reference only; the mod may have changed the line)

Writing "tr":
  - transmissions whose English looks like "      NAME\\n         text": write
    "NAME\\ntext in one line". The text is re-wrapped with the indentation and line
    width of the original. A single \\n is a forced line break, \\n\\n an empty line.
    Starting "tr" with the same spaces as the English keeps it exactly as written.
  - any other text is used as is (\\n -> \\r\\n).

Only entries whose "en" still matches the map are applied, so a line changed by a mod
update is skipped and reported instead of being overwritten.
"""
import json, re, struct

from chk import sections, strings

TRANS_RE = re.compile(r'^( {6,})(\S[^\r\n]*)\r\n( {6,})')


def wrap(text, width):
    out = []
    for par in text.split('\n'):
        if not par.strip():
            out.append('')
            continue
        line = ''
        for w in par.split(' '):
            if not w:
                continue
            if line and len(line) + 1 + len(w) > width:
                out.append(line)
                line = w
            else:
                line = (line + ' ' + w) if line else w
        out.append(line)
    return out


def format_tr(en, tr):
    """en with \\r\\n line breaks; returns the string to store."""
    m = TRANS_RE.match(en)
    if m and '\n' in tr and not tr.startswith(' '):
        ind1, ind2 = m.group(1), m.group(3)
        body = [l[len(ind2):] if l.startswith(ind2) else l.strip() for l in en.split('\r\n')[1:]]
        width = max(60, max(len(l.rstrip()) for l in body))
        speaker, text = tr.split('\n', 1)
        lines = [ind1 + speaker.strip()] + [(ind2 + l) if l else '' for l in wrap(text.strip(), width)]
        return '\r\n'.join(lines)
    return tr.replace('\r\n', '\n').replace('\n', '\r\n')


def build_str(items, wide=False):
    """STR (16-bit count/offsets, max 64 KB) or STRx (32-bit, used by bigger maps)."""
    n = len(items)
    w, fmt = (4, 'I') if wide else (2, 'H')
    base = w + w * n
    data, offs, seen = bytearray(), [], {}
    for s in items:
        if s in seen:
            offs.append(seen[s])
            continue
        offs.append(base + len(data))
        seen[s] = offs[-1]
        data += s + b'\0'
    if not wide and base + len(data) > 0xFFFF:
        raise SystemExit('STR section over 64 KB: would need STRx')
    return struct.pack('<' + fmt, n) + struct.pack('<%d%s' % (n, fmt), *offs) + bytes(data)


def apply(chk_path, table_path, out_path=None):
    """Returns (applied, skipped ids)."""
    chk = open(chk_path, 'rb').read()
    strsecs = [x for x in sections(chk) if x[0] in (b'STR ', b'STRx')]
    if len(strsecs) != 1:
        raise SystemExit(f'{chk_path}: {len(strsecs)} string sections: not supported yet')
    name = strsecs[0][0]
    st, _ = strings(chk)
    items = list(st)
    done, skipped = 0, []
    for e in json.load(open(table_path, encoding='utf-8')):
        if not e.get('tr'):
            continue
        i = e['id'] - 1
        if items[i].decode('utf-8', 'replace').replace('\r\n', '\n') != e['en']:
            skipped.append(e['id'])
            continue
        items[i] = format_tr(e['en'].replace('\n', '\r\n'), e['tr']).encode('utf-8')
        done += 1
    new = build_str(items, wide=(name == b'STRx'))
    _, o, s = strsecs[0]
    out = chk[:o - 8] + name + struct.pack('<I', len(new)) + new + chk[o + s:]
    open(out_path or chk_path, 'wb').write(out)
    return done, skipped
