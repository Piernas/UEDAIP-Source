"""Text replacement for the mod's rez/ files and briefing.ini.

  xml_apply   rez/stat_txt.xml, rez/tips_txt.xml : <value> by <id>
  json_apply  rez/RC3.json and similar           : "Value" by "Key", written RAW
              (the table holds the text exactly as it must appear between the quotes,
              escapes included, e.g. "v\\\\u0004V\\\\u0001olver")
  lines_apply rez/*.txt (establishing shots, epilogues): whole lines,
              briefing.ini: the text after "name = "
All of them keep the file's encoding (UTF-8, BOM if present) and line endings.
"""
import json, re


def _esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def xml_apply(path, table):
    """table: {id: text}. Returns (replaced, ids not found)."""
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    x = raw.decode('utf-8-sig')
    nl = '\r\n' if x.count('\r\n') > x.count('\n') / 2 else '\n'
    done = set()

    def rep(m):
        i = m.group(2)
        if i in table:
            done.add(i)
            return m.group(1) + _esc(table[i]).replace('\r\n', '\n').replace('\n', nl) + m.group(4)
        return m.group(0)

    x = re.sub(r'(<id>([^<]*)</id>\s*<value>)(.*?)(</value>)', rep, x, flags=re.S)
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + x.encode('utf-8'))
    return len(done), sorted(set(table) - done)


def xml_add(path, table):
    """Append {id: text} entries that the file does not have yet (keys that a samase
    plugin looks up, e.g. mtl.dll's ARMOR_TYPE_1). Returns the ids added."""
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    x = raw.decode('utf-8-sig')
    nl = '\r\n' if x.count('\r\n') > x.count('\n') / 2 else '\n'
    have = set(re.findall(r'<id>([^<]*)</id>', x))
    new = [i for i in table if i not in have]
    if not new:
        return []
    block = ''.join(f'\t<string>{nl}        <id>{i}</id>{nl}        <value>{_esc(table[i])}</value>{nl}    </string>{nl}'
                    for i in new)
    end = x.rindex('</strings>')
    x = x[:end] + block + x[end:]
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + x.encode('utf-8'))
    return new


def json_apply(path, table):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    x = raw.decode('utf-8-sig')
    done = set()

    def rep(m):
        k = m.group(2)
        if k in table:
            done.add(k)
            return m.group(1) + table[k] + m.group(4)
        return m.group(0)

    x = re.sub(r'("Key":\s*"([^"]*)",\s*"Value":\s*")((?:[^"\\]|\\.)*)(")', rep, x)
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + x.encode('utf-8'))
    return len(done), sorted(set(table) - done)


def terms_apply(path, key, pairs):
    """Replace substrings (pairs: [[English, translation], ...], in order) only in the
    values of '<key> = ...' lines of an .ini (e.g. tooltips of samase/mtl.ini). Comments
    and other keys are untouched. Returns number of lines changed."""
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    lines = raw.decode('utf-8-sig').split('\n')
    pat = re.compile(r'^(\s*' + re.escape(key) + r'\s*=\s*)(.*?)(\r?)$')
    n = 0
    for i, l in enumerate(lines):
        m = pat.match(l)
        if not m:
            continue
        v = m.group(2)
        for a, b in pairs:
            v = v.replace(a, b)
        if v != m.group(2):
            lines[i] = m.group(1) + v + m.group(3)
            n += 1
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + '\n'.join(lines).encode('utf-8'))
    return n


def lines_apply(path, table):
    """table: {English line: translated line}. Returns number of lines replaced."""
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    lines = raw.decode('utf-8-sig').split('\n')
    n = 0
    for i, l in enumerate(lines):
        cr = l.endswith('\r')
        body = l[:-1] if cr else l
        if body.startswith('name = ') and body[7:] in table:
            body = 'name = ' + table[body[7:]]
        elif body in table:
            body = table[body]
        else:
            continue
        lines[i] = body + ('\r' if cr else '')
        n += 1
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + '\n'.join(lines).encode('utf-8'))
    return n
