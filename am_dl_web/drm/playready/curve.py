import secrets

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
INFINITY = (1, 1, 0)


def _double(p):
    x, y, z = p
    if not y or not z:
        return INFINITY
    zz, yy = z * z % P, y * y % P
    s, m = 4 * x * yy % P, 3 * (x - zz) * (x + zz) % P
    x3 = (m * m - 2 * s) % P
    return x3, (m * (s - x3) - 8 * yy * yy) % P, 2 * y * z % P


def _add(p, q):
    if not p[2] or not q[2]:
        return p if p[2] else q
    (x1, y1, z1), (x2, y2, z2) = p, q
    zz1, zz2 = z1 * z1 % P, z2 * z2 % P
    u, s = x1 * zz2 % P, y1 * z2 * zz2 % P
    h, r = (x2 * zz1 - u) % P, (y2 * z1 * zz1 - s) % P
    if not h:
        return INFINITY if r else _double(p)
    hh = h * h % P
    hhh, v = h * hh % P, u * hh % P
    x3 = (r * r - hhh - 2 * v) % P
    return x3, (r * (v - x3) - s * hhh) % P, h * z1 * z2 % P


def _projective(p):
    return INFINITY if p is None else (*p, 1)


def _affine(p):
    if not p[2]:
        return None
    inverse = pow(p[2], -1, P)
    square = inverse * inverse % P
    return p[0] * square % P, p[1] * square * inverse % P


def add(p, q):
    return _affine(_add(_projective(p), _projective(q)))


def multiply(k, p):
    table = [INFINITY, _projective(p)]
    while len(table) < 16:
        table.append(_add(table[-1], table[1]))
    result = INFINITY
    for digit in f'{k % N:x}':
        for _ in range(4):
            result = _double(result)
        result = _add(result, table[int(digit, 16)])
    return _affine(result)


def to_bytes(p):
    return p[0].to_bytes(32, 'big') + p[1].to_bytes(32, 'big')


def from_bytes(data):
    return int.from_bytes(data[:32], 'big'), int.from_bytes(data[32:64], 'big')


def encrypt(public, message):
    k = secrets.randbelow(N - 1) + 1
    return to_bytes(multiply(k, G)) + to_bytes(add(message, multiply(k, public)))


def decrypt(private, data):
    if len(data) != 128:
        raise ValueError('ciphertext must be 128 bytes')
    x, y = multiply(private, from_bytes(data[:64]))
    point = add(from_bytes(data[64:]), (x, -y % P))
    if point is None:
        raise ValueError('decrypted to infinity')
    return point[0].to_bytes(32, 'big')
