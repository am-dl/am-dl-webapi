from dataclasses import dataclass, field
import struct

CONTENT_KEY, SIGNATURE, DEVICE_KEY, AUXILIARY_KEYS = 0x0A, 0x0B, 0x2A, 0x51
HEADER = 8
CONTAINERS = (2, 3)


@dataclass
class XmrObject:
    kind: int
    start: int
    data: bytes = field(repr=False)
    children: list = field(default_factory=list, repr=False)


def _level(raw, start, end, inclusive, strict=True):
    objects, position = [], start
    while position + HEADER <= end:
        flags, kind, length = struct.unpack_from('>HHI', raw, position)
        stop = position + length + (0 if inclusive else HEADER)
        if stop > end or stop < position + HEADER or strict and flags > 3:
            return None if strict else objects
        item = XmrObject(kind, position, raw[position + HEADER:stop])
        if flags in CONTAINERS:
            children = _level(raw, position + HEADER, stop, False) if strict else _level(raw, position + HEADER, stop, inclusive, False)
            if children is None:
                children = _level(raw, position + HEADER, stop, True)
            if children is None:
                return None
            item.children = children
        objects.append(item)
        position = stop
    return objects if position == end or not strict else None


class XmrLicense:
    def __init__(self, raw):
        if len(raw) < 24 or raw[:4] != b'XMR\x00':
            raise ValueError('not an XMR license')
        self.raw = raw
        objects = _level(raw, 24, len(raw), False)
        if objects is None:
            objects = _level(raw, 24, len(raw), True)
        if objects is None:
            objects = _level(raw, 24, len(raw), False, strict=False)
        self.leaves = list(self._walk(objects))

    def _walk(self, objects):
        for item in objects:
            if item.children:
                yield from self._walk(item.children)
            else:
                yield item

    def find(self, kind):
        return next((item for item in self.leaves if item.kind == kind), None)

    def require(self, kind):
        item = self.find(kind)
        if item is None:
            raise ValueError(f'license has no object 0x{kind:02x}')
        return item


def sized(data):
    if len(data) < 4 or struct.unpack_from('>H', data, 2)[0] != len(data) - 4:
        raise ValueError('object length mismatch')
    return data[4:]
