"""Find the strings of a scenario.chk that the player actually sees.

String IDs are collected from:
  TRIG actions  7 transmission, 9 display text, 12 mission objectives,
                17-21 and 33-37 leaderboards (label)
                (41 Set Next Scenario also has a string, but it is a FILE NAME: skipped)
  MBRF actions  3 text message, 4 mission objectives, 8 transmission
  SPRP          scenario name and description
  FORC          force names
  UNIx / UNIS   custom unit names (only units not using the default)
Locations, switches, comments, wav paths... are not visible and are left alone.
"""
import struct

from chk import sections, strings

TRIG_TEXT = {7: 'transmission', 9: 'text', 12: 'objectives',
             17: 'leaderboard', 18: 'leaderboard', 19: 'leaderboard', 20: 'leaderboard', 21: 'leaderboard',
             33: 'leaderboard', 34: 'leaderboard', 35: 'leaderboard', 36: 'leaderboard', 37: 'leaderboard'}
BRIEF_TEXT = {3: 'briefing', 4: 'briefing_objectives', 8: 'briefing_transmission'}


def _last(secs, name):
    r = [x for x in secs if x[0] == name]
    return r[-1] if r else None


def trigger_actions(chk, sec):
    """Yield (string_id, wav_string_id, action) for every action of a TRIG/MBRF section."""
    _, o, s = sec
    for t in range(s // 2400):
        base = o + t * 2400 + 320           # 16 conditions x 20 bytes
        for a in range(64):
            p = base + a * 32
            act = chk[p + 26]
            if act == 0:
                break
            yield struct.unpack_from('<I', chk, p + 4)[0], struct.unpack_from('<I', chk, p + 8)[0], act


def analyse(chk):
    """(all strings, 'STR '/'STRx', [(id, [kinds], raw string)] for the visible ones)."""
    secs = sections(chk)
    st, kind = strings(chk)
    refs = {}
    for name, table in ((b'TRIG', TRIG_TEXT), (b'MBRF', BRIEF_TEXT)):
        s = _last(secs, name)
        if s:
            for sid, _, act in trigger_actions(chk, s):
                if act in table and sid:
                    refs.setdefault(sid, set()).add(table[act])
    s = _last(secs, b'SPRP')
    if s:
        for i in struct.unpack_from('<HH', chk, s[1]):
            if i:
                refs.setdefault(i, set()).add('map_name')
    s = _last(secs, b'FORC')
    if s:
        for i in struct.unpack_from('<4H', chk, s[1] + 8):
            if i:
                refs.setdefault(i, set()).add('force')
    s = _last(secs, b'UNIx') or _last(secs, b'UNIS')
    if s:
        o = s[1]
        uses_default = chk[o:o + 228]
        names = o + 228 + 912 + 456 + 228 + 456 + 456 + 456   # after hp, shields, armor, time, costs
        for u in range(228):
            sid = struct.unpack_from('<H', chk, names + 2 * u)[0]
            if uses_default[u] == 0 and sid:
                refs.setdefault(sid, set()).add('unit_name')
    vis = [(sid, sorted(k), st[sid - 1]) for sid, k in sorted(refs.items()) if 0 < sid <= len(st) and st[sid - 1]]
    return st, kind, vis


def decode(b):
    """Map strings are UTF-8 in SC:R; very old maps may be Windows-1252."""
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return b.decode('cp1252')
