from dataclasses import dataclass, field
from functools import cache
import struct

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.serialization import load_der_private_key

from am_dl_web.drm.devices import read_device

HEADER_SIZE = 7


@dataclass(frozen=True)
class Device:
    private_key: object = field(repr=False)
    client_id: bytes = field(repr=False)


def parse(data):
    if data[:3] != b'WVD':
        raise ValueError('not a .wvd file')
    if data[3:4] != b'\x02':
        raise ValueError('unsupported .wvd version')
    parts, position = [], HEADER_SIZE
    try:
        for _ in range(2):
            length = struct.unpack_from('>H', data, position)[0]
            parts.append(data[position + 2:position + 2 + length])
            position += 2 + length
        key = load_der_private_key(parts[0], None)
    except (struct.error, ValueError):
        raise ValueError('damaged .wvd file') from None
    if position != len(data) or not parts[1] or not isinstance(key, RSAPrivateKey):
        raise ValueError('damaged .wvd file')
    return Device(key, parts[1])


@cache
def default_device():
    data = read_device('.wvd')
    return parse(data) if data is not None else None
