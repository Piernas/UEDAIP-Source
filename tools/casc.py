"""Minimal read-only reader for the local CASC storage of StarCraft Remastered.

No CascLib needed:
  .build.info                     -> active Build Key
  Data/config/xx/yy/<build key>   -> "encoding = <ckey> <ekey>", "root = <ckey>"
  Data/data/*.idx (v7)            -> ekey (first 9 bytes) -> data.### archive, offset, size
  Data/data/data.###              -> 30-byte header + BLTE blob (N raw / Z zlib chunks)
  encoding file                   -> ckey (MD5 of the decoded file) -> ekey
  root file                       -> plain text, one "path|ckey" per line (SC:R)

Only files installed locally can be read (other locales are listed but not present).

  python -I casc.py find <text>          paths containing <text>
  python -I casc.py get <path> <dest>    extract one file
(game folder from STARCRAFT_DIR or the registry, see config.py)
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works with python -I
import os, re, struct, sys, zlib


class CASC:
    def __init__(self, game):
        self.data = os.path.join(game, 'Data', 'data')
        info = open(os.path.join(game, '.build.info'), encoding='utf-8').read().splitlines()
        cols = [c.split('!')[0] for c in info[0].split('|')]
        row = next(dict(zip(cols, l.split('|'))) for l in info[1:] if l.strip() and l.split('|')[1] == '1')
        bk = row['Build Key']
        cfg = open(os.path.join(game, 'Data', 'config', bk[:2], bk[2:4], bk), encoding='utf-8').read()
        conf = dict(l.split(' = ', 1) for l in cfg.splitlines() if ' = ' in l)
        self.idx = {}
        self._load_indices()
        self.files = {}
        self.enc = {}
        self._load_encoding(self.read_ekey(bytes.fromhex(conf['encoding'].split()[1])))
        self.root_raw = self.read_ckey(bytes.fromhex(conf['root']))

    def _load_indices(self):
        best = {}                                   # newest .idx per bucket
        for n in os.listdir(self.data):
            if n.endswith('.idx') and len(n) == 14:
                b, v = int(n[:2], 16), int(n[2:10], 16)
                if b not in best or v > best[b][0]:
                    best[b] = (v, n)
        for b, (v, n) in best.items():
            f = open(os.path.join(self.data, n), 'rb').read()
            hsize = struct.unpack_from('<I', f, 0)[0]
            # header: u16 version, u8 bucket, u8 extra, u8 size bytes, u8 offset bytes, u8 key bytes, u8 segment bits
            ver, bucket, extra, sb, ob, kb, segbits = struct.unpack_from('<HBBBBBB', f, 8)
            p = (8 + hsize + 0x0F) & ~0x0F
            esize = struct.unpack_from('<I', f, p)[0]
            p += 8
            rec = kb + ob + sb
            for i in range(esize // rec):
                q = p + i * rec
                key = f[q:q + kb]
                off = int.from_bytes(f[q + kb:q + kb + ob], 'big')
                size = int.from_bytes(f[q + kb + ob:q + rec], 'little')
                if key not in self.idx:
                    self.idx[key] = (off >> segbits, off & ((1 << segbits) - 1), size)

    def read_ekey(self, ekey):
        e = self.idx.get(ekey[:9])
        if e is None:
            return None
        arch, off, size = e
        with open(os.path.join(self.data, 'data.%03d' % arch), 'rb') as fh:
            fh.seek(off)
            raw = fh.read(size)
        return blte(raw[30:])

    def read_ckey(self, ckey):
        ek = self.enc.get(ckey)
        return self.read_ekey(ek) if ek else None

    def _load_encoding(self, d):
        assert d[:2] == b'EN'
        ckl, ekl = d[3], d[4]
        cps = struct.unpack_from('>H', d, 5)[0] * 1024
        cpc = struct.unpack_from('>I', d, 9)[0]
        espec = struct.unpack_from('>I', d, 18)[0]
        p = 22 + espec + cpc * (ckl + 16)
        for i in range(cpc):
            q, end = p + i * cps, p + (i + 1) * cps
            while q < end:
                n = d[q]
                if n == 0:
                    break
                self.enc[d[q + 6:q + 6 + ckl]] = d[q + 6 + ckl:q + 6 + ckl + ekl]
                q += 6 + ckl + n * ekl

    def root(self):
        """{path: ckey}"""
        if not self.files:
            for l in self.root_raw.decode('utf-8', 'replace').splitlines():
                parts = l.split('|')
                if len(parts) >= 2 and re.fullmatch(r'[0-9a-fA-F]{32}', parts[1]):
                    self.files[parts[0]] = bytes.fromhex(parts[1])
        return self.files

    def lower_index(self):
        """{lower-case path: real path} (paths differ in case between locales)."""
        out = {}
        for p in self.root():
            out.setdefault(p.lower(), p)
        return out

    def read(self, path):
        ck = self.root().get(path)
        return self.read_ckey(ck) if ck else None


def blte(d):
    assert d[:4] == b'BLTE', d[:4]
    hs = struct.unpack_from('>I', d, 4)[0]
    if hs == 0:
        return _chunk(d[8:])
    n = int.from_bytes(d[9:12], 'big')     # byte 8 = flags, 9-11 = chunk count
    out = bytearray()
    p = hs
    for i in range(n):
        csz = struct.unpack_from('>I', d, 12 + i * 24)[0]
        out += _chunk(d[p:p + csz])
        p += csz
    return bytes(out)


def _chunk(c):
    m = c[:1]
    if m == b'N':
        return c[1:]
    if m == b'Z':
        return zlib.decompress(c[1:])
    if m == b'F':
        return blte(c[1:])
    if m == b'E':
        return b''                          # encrypted: not used by SC:R
    raise ValueError('BLTE mode %r' % m)


if __name__ == '__main__':
    import config
    c = CASC(config.game_dir())
    if sys.argv[1] == 'find':
        for p in sorted(c.root()):
            if sys.argv[2].lower() in p.lower():
                print(p)
    elif sys.argv[1] == 'get':
        d = c.read(sys.argv[2])
        if d is None:
            raise SystemExit('not found (or not installed locally)')
        os.makedirs(os.path.dirname(os.path.abspath(sys.argv[3])), exist_ok=True)
        open(sys.argv[3], 'wb').write(d)
        print(len(d), 'bytes ->', sys.argv[3])
