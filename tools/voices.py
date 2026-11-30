"""Find mod sound files that hide the game's localized voice acting.

  python -I voices.py [--lang es] [--branch bw] [--write-remove] [--report voices.json]

The mod ships its own copies of many of Blizzard's original voice lines
(campaign/**/staredit/wav/*.wav, sound/**.wav). A file in the mod takes priority over
the localized one in the game (locales/<locale>/Assets/...), so players hear English.

Each sound of the mod is classified:
  original     byte-identical to Blizzard's English SD file (MD5 = CASC ckey), or same
               name and the same duration (re-encoded copy)
  changed      same name as an original but different audio (kept: the author's choice)
  new          no localized version exists in the game (kept)
--write-remove adds every "original" that has a localized version to remove.json, so
apply.py deletes it and the localized dub plays instead.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import hashlib, io, json, os, struct, subprocess, wave

import config
from casc import CASC
from chk import strings, sections
from visible import trigger_actions


def duration(b):
    if not b or b[:4] != b'RIFF':
        return None
    try:
        w = wave.open(io.BytesIO(b))
        return w.getnframes() / w.getframerate()
    except Exception:
        f = b.find(b'fmt ')
        byterate = struct.unpack_from('<I', b, f + 16)[0]
        d = b.find(b'data')
        return struct.unpack_from('<I', b, d + 4)[0] / byterate if byterate else None


def referenced_wavs(chk):
    """lower-case 'staredit/wav/x.wav' paths used by triggers and briefing."""
    st, _ = strings(chk)
    out = set()
    for name in (b'TRIG', b'MBRF'):
        secs = [x for x in sections(chk) if x[0] == name]
        if secs:
            for _, wav, _ in trigger_actions(chk, secs[-1]):
                if 0 < wav <= len(st):
                    out.add(st[wav - 1].decode('latin-1').replace('\\', '/').lower())
    return out


def main():
    p = config.parser(__doc__.splitlines()[0])
    p.add_argument('--write-remove', action='store_true')
    p.add_argument('--report')
    a = p.parse_args()
    loc = config.locale(a.lang).lower()
    c = CASC(config.game_dir())
    root = c.root()
    low = c.lower_index()
    files = subprocess.run(['git', '-C', config.REPO, 'ls-files'], capture_output=True, text=True, check=True).stdout.splitlines()
    sounds = [f for f in files if f.lower().endswith(('.wav', '.ogg')) and f.lower().startswith(('campaign/', 'sound/'))]
    # campaign sounds: only those referenced by the missions' triggers/briefings
    used = set()
    for rel in files:
        if rel.lower().endswith('/staredit/scenario.chk'):
            mdir = rel.rsplit('/staredit/', 1)[0].lower()
            chk = subprocess.run(['git', '-C', config.REPO, 'show', 'HEAD:' + rel], capture_output=True, check=True).stdout
            used |= {f'{mdir}/{w}' for w in referenced_wavs(chk)}
    result = []
    for rel in sounds:
        k = rel.lower()
        if k.startswith('campaign/') and k not in used:
            continue
        stem = k.rsplit('.', 1)[0]
        localized = next((low[x] for x in (f'locales/{loc}/assets/{k}', f'locales/{loc}/assets/{stem}.ogg') if x in low), None)
        if not localized:
            result.append({'path': rel, 'class': 'new'})
            continue
        # from the commit, not the working tree (apply.py deletes files); --filters runs
        # the Git LFS smudge filter, so we get the audio and not the LFS pointer
        data = subprocess.run(['git', '-C', config.REPO, 'cat-file', '--filters', 'HEAD:' + rel],
                              capture_output=True, check=True).stdout
        md5 = hashlib.md5(data).digest()
        sd = low.get('sd/' + k)
        base = low.get(k)
        same = any(x and root[x] == md5 for x in (sd, base))
        how = 'identical' if same else None
        if not same and sd:
            d0, d1 = duration(data), duration(c.read(sd))
            # re-encoded copies match to the hundredth; short hero lines can match by chance
            # with a looser tolerance
            same = bool(d0 and d1 and abs(d0 - d1) <= 0.02)
            how = 'same duration' if same else None
        e = {'path': rel, 'class': 'original' if same else 'changed', 'localized': localized}
        if how:
            e['match'] = how
        result.append(e)
    counts = {}
    for r in result:
        counts[r['class']] = counts.get(r['class'], 0) + 1
    print(f'{len(result)} sounds checked:', counts)
    if a.report:
        json.dump(result, open(a.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.write_remove:
        rp = os.path.join(config.tr_dir(a.lang, a.branch), 'remove.json')
        rem = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else {}
        before = len(rem)
        for r in result:
            if r['class'] == 'original':
                rem.setdefault(r['path'], f'copy of an original voice line; localized version exists ({r["localized"]})')
        json.dump(rem, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{len(rem) - before} files added to {rp}')


if __name__ == '__main__':
    main()
