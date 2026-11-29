"""Minimal scenario.chk reader: section list and the string table (STR / STRx)."""
import struct


def sections(chk):
    """[(name, data_offset, size)] in file order. Duplicated sections are kept."""
    p, out = 0, []
    while p + 8 <= len(chk):
        name = chk[p:p + 4]
        size = struct.unpack_from('<i', chk, p + 4)[0]
        out.append((name, p + 8, size))
        p += 8 + size
        if size < 0 and p < 0:
            break
    return out


def strings(chk):
    """(list of raw strings by ID - 1, 'STR ' or 'STRx'). The last section wins, as in game."""
    secs = {}
    for n, o, s in sections(chk):
        secs[n] = (o, s)
    if b'STRx' in secs:
        (o, s), wide = secs[b'STRx'], True
    elif b'STR ' in secs:
        (o, s), wide = secs[b'STR '], False
    else:
        return [], None
    data = chk[o:o + s]
    if wide:
        cnt = struct.unpack_from('<I', data)[0]
        offs = struct.unpack_from('<%dI' % cnt, data, 4)
    else:
        cnt = struct.unpack_from('<H', data)[0]
        offs = struct.unpack_from('<%dH' % cnt, data, 2)
    res = []
    for off in offs:
        if off >= len(data):
            res.append(b'')
            continue
        e = data.find(b'\0', off)
        res.append(data[off:e if e >= 0 else len(data)])
    return res, ('STRx' if wide else 'STR ')
