"""AES-256-CBC encryption in plain Python, so trip pages can be locked on any computer (Windows has no openssl).
Checked against the FIPS-197 and NIST SP 800-38A vectors in tests/. Encrypt only: the client's browser decrypts."""


def _tables():
    p = q = 1
    s = [0] * 256
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= q << 1; q ^= q << 2; q ^= q << 4; q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        r = lambda x, n: ((x << n) | (x >> (8 - n))) & 0xFF
        s[p] = q ^ r(q, 1) ^ r(q, 2) ^ r(q, 3) ^ r(q, 4) ^ 0x63
        if p == 1:
            break
    s[0] = 0x63
    return s


S = _tables()
X2 = [((b << 1) ^ (0x1B if b & 0x80 else 0)) & 0xFF for b in range(256)]
SHIFT = [0, 5, 10, 15, 4, 9, 14, 3, 8, 13, 2, 7, 12, 1, 6, 11]


def _expand(key):
    w = [list(key[i:i + 4]) for i in range(0, 32, 4)]
    rc = 1
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [S[b] for b in t[1:] + t[:1]]
            t[0] ^= rc
            rc = X2[rc]
        elif i % 8 == 4:
            t = [S[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - 8], t)])
    return [sum(w[i:i + 4], []) for i in range(0, 60, 4)]


def _block(b, ks):
    s = [a ^ k for a, k in zip(b, ks[0])]
    for k in ks[1:14]:
        s = [S[s[i]] for i in SHIFT]
        out = []
        for c in range(0, 16, 4):
            a0, a1, a2, a3 = s[c:c + 4]
            t = a0 ^ a1 ^ a2 ^ a3
            out += [a0 ^ t ^ X2[a0 ^ a1], a1 ^ t ^ X2[a1 ^ a2], a2 ^ t ^ X2[a2 ^ a3], a3 ^ t ^ X2[a3 ^ a0]]
        s = [a ^ x for a, x in zip(out, k)]
    return bytes(S[s[i]] ^ ks[14][n] for n, i in enumerate(SHIFT))


def encrypt_cbc(data, key, iv):
    assert len(key) == 32 and len(iv) == 16
    n = 16 - len(data) % 16
    data, ks, out, prev = data + bytes([n]) * n, _expand(key), bytearray(), iv
    for i in range(0, len(data), 16):
        prev = _block(bytes(a ^ b for a, b in zip(data[i:i + 16], prev)), ks)
        out += prev
    return bytes(out)
