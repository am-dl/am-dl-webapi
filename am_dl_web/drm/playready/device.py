from dataclasses import dataclass, field
from functools import cache
import struct

from cryptography.hazmat.primitives.asymmetric import ec

from am_dl_web.drm.devices import read_device
from am_dl_web.drm.playready import curve

KEY_SIZE = 96


@dataclass(frozen=True)
class Device:
    certificate: bytes = field(repr=False)
    encryption_key: int = field(repr=False)
    signing_key: int = field(repr=False)
    encryption_public: bytes = field(repr=False)
    signing_public: bytes = field(repr=False)


def public_bytes(private):
    numbers = ec.derive_private_key(private, ec.SECP256R1()).public_key().public_numbers()
    return curve.to_bytes((numbers.x, numbers.y))


def parse(data):
    if data[:3] != b'PRD':
        raise ValueError('not a .prd file')
    def certificate(position):
        length = struct.unpack_from('>I', data, position)[0]
        return data[position + 4:position + 4 + length], position + 4 + length
    if data[3] == 3:
        first = 4 + KEY_SIZE
        chain, _ = certificate(first + 2 * KEY_SIZE)
    elif data[3] == 2:
        chain, first = certificate(4)
    else:
        raise ValueError('unsupported .prd version')
    scalars = [int.from_bytes(data[first + i * KEY_SIZE:first + i * KEY_SIZE + 32], 'big') for i in range(2)]
    if chain[:4] != b'CHAI' or not all(0 < value < curve.N for value in scalars):
        raise ValueError('damaged .prd file')
    return Device(chain, *scalars, *map(public_bytes, scalars))


@cache
def default_device():
    data = read_device('.prd')
    return parse(data) if data is not None else None
