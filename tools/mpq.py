"""Minimal MPQ v1 reader (scx/scm maps) + PKWARE DCL explode (port of zlib blast.c),
and replace_files() to put new contents into an existing map."""
import struct, zlib, bz2

# ---------------- crypt ----------------
_ct = [0] * 0x500
def _init():
    seed = 0x00100001
    for i in range(0x100):
        idx = i
        for _ in range(5):
            seed = (seed * 125 + 3) % 0x2AAAAB
            t1 = (seed & 0xFFFF) << 16
            seed = (seed * 125 + 3) % 0x2AAAAB
            t2 = seed & 0xFFFF
            _ct[idx] = t1 | t2
            idx += 0x100
_init()

def hs(s, t):
    s1, s2 = 0x7FED7FED, 0xEEEEEEEE
    for ch in s.upper().encode('latin-1'):
        s1 = (_ct[(t << 8) + ch] ^ (s1 + s2)) & 0xFFFFFFFF
        s2 = (ch + s1 + s2 + (s2 << 5) + 3) & 0xFFFFFFFF
    return s1

def decrypt(data, key):
    n = len(data) // 4
    vals = list(struct.unpack('<%dI' % n, data[:n * 4]))
    s2 = 0xEEEEEEEE
    for i in range(n):
        s2 = (s2 + _ct[0x400 + (key & 0xFF)]) & 0xFFFFFFFF
        v = (vals[i] ^ (key + s2)) & 0xFFFFFFFF
        key = ((((~key) << 0x15) + 0x11111111) | (key >> 0x0B)) & 0xFFFFFFFF
        s2 = (v + s2 + (s2 << 5) + 3) & 0xFFFFFFFF
        vals[i] = v
    return struct.pack('<%dI' % n, *vals) + data[n * 4:]

def encrypt(data, key):
    n = len(data) // 4
    vals = list(struct.unpack('<%dI' % n, data[:n * 4]))
    s2 = 0xEEEEEEEE
    for i in range(n):
        s2 = (s2 + _ct[0x400 + (key & 0xFF)]) & 0xFFFFFFFF
        v = vals[i]
        vals[i] = (v ^ (key + s2)) & 0xFFFFFFFF
        key = ((((~key) << 0x15) + 0x11111111) | (key >> 0x0B)) & 0xFFFFFFFF
        s2 = (v + s2 + (s2 << 5) + 3) & 0xFFFFFFFF
    return struct.pack('<%dI' % n, *vals) + data[n * 4:]


def replace_files(data, files):
    """Return a copy of the MPQ archive `data` (an .scx/.scm map, MPQ format 0 at offset 0)
    where each existing file in {name: new bytes} has the new content.

    The new contents are stored unencrypted and compressed sector by sector with zlib
    (compression mask 0x02, as the maps' own briefing.ini / rez txt already are; a sector
    that does not shrink is stored as is). The other files, the hash table and the
    (listfile) are left byte for byte as they were. The new data and a new block table
    are written where the old block table was (or appended at the end), and the header
    is updated. The old copies stay in the archive as unused space (removing them would
    mean moving and re-encrypting other files). Files must already exist in the archive."""
    m = MPQ(data=data)
    assert m.base == 0, 'MPQ not at offset 0'
    hsize, asize, ver, shift, hpos, bpos, hcnt, bcnt = struct.unpack_from('<IIHHIIII', data, 4)
    assert ver == 0, f'MPQ format {ver} not supported'
    block = [list(b) for b in m.block]
    end = bpos if bpos + bcnt * 16 == len(data) and bpos > hpos else len(data)
    out = bytearray(data[:end])
    for name, content in files.items():
        bi = m.find(name)
        if bi is None:
            raise KeyError(f'{name} not in archive')
        while len(out) % 4:
            out += b'\0'
        stored = _compress_sectors(content, m.sector)
        if stored is None:
            block[bi] = [len(out), len(content), len(content), 0x80000000]
            out += content
        else:
            block[bi] = [len(out), len(stored), len(content), 0x80000200]
            out += stored
    while len(out) % 4:
        out += b'\0'
    new_bpos = len(out)
    bt = b''.join(struct.pack('<IIII', *b) for b in block)
    out += encrypt(bt, hs('(block table)', 3))
    struct.pack_into('<IIHHIIII', out, 4, hsize, len(out), ver, shift, hpos, new_bpos, hcnt, len(block))
    return bytes(out)


def _compress_sectors(content, sector):
    """Sector table + sectors, each zlib-compressed with a 0x02 mask byte, or raw when
    compressing does not make it smaller. None if the whole thing would not shrink."""
    if not content:
        return None
    secs = []
    for i in range(0, len(content), sector):
        raw = content[i:i + sector]
        z = b'\x02' + zlib.compress(raw, 9)
        secs.append(z if len(z) < len(raw) else raw)
    pos = (len(secs) + 1) * 4
    offs = [pos]
    for s in secs:
        pos += len(s)
        offs.append(pos)
    stored = struct.pack('<%dI' % len(offs), *offs) + b''.join(secs)
    return stored if len(stored) < len(content) else None

# ---------------- explode (blast.c) ----------------
_LIT = [11,124,8,7,28,7,188,13,76,4,10,8,12,10,12,10,8,23,8,9,7,6,7,8,7,6,55,8,23,24,12,11,7,9,11,12,6,7,22,5,
        7,24,6,11,9,6,7,22,7,11,38,7,9,8,25,11,8,11,9,12,8,12,5,38,5,38,5,11,7,5,6,21,6,10,53,8,7,24,10,27,
        44,253,253,253,252,252,252,13,12,45,12,45,12,61,12,45,44,173]
_LEN = [2,35,36,53,38,23]
_DIST = [2,20,53,230,247,151,248]
_BASE = [3,2,4,5,6,7,8,9,10,12,16,24,40,72,136,264]
_EXTRA = [0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,8]

def _build(rep, n):
    lengths = []
    for b in rep:
        lengths += [b & 15] * ((b >> 4) + 1)
    lengths = lengths[:n]
    count = [0] * 14
    for l in lengths:
        count[l] += 1
    offs = [0] * 15
    for l in range(1, 13):
        offs[l + 1] = offs[l] + count[l]
    sym = [0] * n
    for s, l in enumerate(lengths):
        if l:
            sym[offs[l]] = s
            offs[l] += 1
    return count, sym

_LITC = _build(_LIT, 256)
_LENC = _build(_LEN, 16)
_DISTC = _build(_DIST, 64)

def explode(data):
    pos = 0
    bitbuf = 0
    bitcnt = 0
    def bits(need):
        nonlocal pos, bitbuf, bitcnt
        while bitcnt < need:
            bitbuf |= data[pos] << bitcnt
            pos += 1
            bitcnt += 8
        v = bitbuf & ((1 << need) - 1)
        bitbuf >>= need
        bitcnt -= need
        return v
    def decode(h):
        count, sym = h
        code = first = index = 0
        for l in range(1, 14):
            code |= bits(1) ^ 1
            c = count[l]
            if code < first + c:
                return sym[index + code - first]
            index += c
            first += c
            first <<= 1
            code <<= 1
        raise ValueError('bad code')
    lit = bits(8)
    dic = bits(8)
    out = bytearray()
    try:
        while True:
            if bits(1):
                s = decode(_LENC)
                ln = _BASE[s] + bits(_EXTRA[s])
                if ln == 519:
                    break
                sh = 2 if ln == 2 else dic
                dist = (decode(_DISTC) << sh) + bits(sh) + 1
                for _ in range(ln):
                    out.append(out[-dist])
            else:
                out.append(decode(_LITC) if lit else bits(8))
    except IndexError:
        pass
    return bytes(out)

# ---------------- MPQ ----------------
class MPQ:
    def __init__(self, path=None, data=None, base=0):
        self.f = data if data is not None else open(path, 'rb').read()
        self.base = base
        f = self.f
        assert f[base:base + 4] == b'MPQ\x1a'
        (hsize, asize, ver, shift, hpos, bpos, hcnt, bcnt) = struct.unpack_from('<IIHHIIII', f, base + 4)
        self.archive_size = asize
        self.sector = 512 << shift
        ht = decrypt(f[base + hpos: base + hpos + hcnt * 16].ljust(hcnt * 16, b'\0'), hs('(hash table)', 3))
        bt = decrypt(f[base + bpos: base + bpos + bcnt * 16].ljust(bcnt * 16, b'\0'), hs('(block table)', 3))
        self.hash = [struct.unpack_from('<IIHHI', ht, i * 16) for i in range(hcnt)]
        self.block = [struct.unpack_from('<IIII', bt, i * 16) for i in range(bcnt)]

    def find(self, name):
        n = len(self.hash)
        a, b, i0 = hs(name, 1), hs(name, 2), hs(name, 0) % n
        for k in range(n):
            e = self.hash[(i0 + k) % n]
            if e[4] == 0xFFFFFFFF:
                return None
            if e[0] == a and e[1] == b and e[4] != 0xFFFFFFFE and e[4] < len(self.block):
                return e[4]
        return None

    def read(self, name):
        bi = self.find(name)
        if bi is None:
            return None
        return self.read_block(bi, name)

    def read_block(self, bi, name=''):
        off, csize, fsize, flags = self.block[bi]
        off &= 0xFFFFFFFF
        start = self.base + off
        f = self.f
        key = None
        if flags & 0x10000:
            key = hs(name.replace('/', '\\').split('\\')[-1], 3)
            if flags & 0x20000:
                key = ((key + off) ^ fsize) & 0xFFFFFFFF
        if flags & 0x1000000 or not (flags & 0x300):
            raw = f[start:start + csize]
            if key is not None:
                raw = decrypt(raw, key)
            if flags & 0x300 and csize < fsize:
                return self._dec(raw, flags, fsize)
            return raw[:fsize]
        nsec = (fsize + self.sector - 1) // self.sector
        tab = f[start:start + (nsec + 1) * 4]
        if key is not None:
            tab = decrypt(tab, (key - 1) & 0xFFFFFFFF)
        offs = struct.unpack('<%dI' % (nsec + 1), tab)
        out = bytearray()
        for i in range(nsec):
            s = f[start + offs[i]: start + offs[i + 1]]
            if key is not None:
                s = decrypt(s, (key + i) & 0xFFFFFFFF)
            want = min(self.sector, fsize - i * self.sector)
            out += self._dec(s, flags, want) if len(s) < want else s[:want]
        return bytes(out[:fsize])

    def _dec(self, s, flags, want):
        if flags & 0x100:
            return explode(s)
        m = s[0]
        d = s[1:]
        if m & 0x10:
            d = bz2.decompress(d)
        if m & 0x08:
            d = explode(d)
        if m & 0x02:
            d = zlib.decompress(d)
        if m & 0xC1:
            raise NotImplementedError('huffman/adpcm %02x' % m)
        return d
