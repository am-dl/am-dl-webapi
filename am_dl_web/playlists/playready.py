import base64
import binascii
from dataclasses import dataclass
import struct
from uuid import UUID

from am_dl_web.core.errors import ServiceError
from am_dl_web.playlists import hls
from am_dl_web.playlists.media import media_playlist

KEYFORMAT = 'com.microsoft.playready'
WRM_HEADER = 1


@dataclass(frozen=True)
class PlayReadyKey:
    uri: str
    wrm_header: str


def wrm_header(uri):
    try:
        payload = base64.b64decode(uri.partition(',')[2], validate=True)
    except (binascii.Error, ValueError):
        raise ServiceError('invalid playready payload') from None
    if len(payload) < 8:
        raise ServiceError('playready payload too short')
    count, position = struct.unpack_from('<H', payload, 4)[0], 6
    for _ in range(count):
        if position + 4 > len(payload):
            break
        kind, length = struct.unpack_from('<HH', payload, position)
        position += 4
        record = payload[position:position + length]
        if len(record) != length:
            raise ServiceError('playready record truncated')
        if kind == WRM_HEADER:
            if length % 2:
                raise ServiceError('playready header has an odd length')
            return record.decode('utf-16-le', 'replace')
        position += length
    raise ServiceError('no WRM header record in playready object')


def from_uri(uri):
    return PlayReadyKey(uri, wrm_header(uri))


def from_widevine(key):
    try:
        kid = base64.b64encode(UUID(bytes=base64.b64decode(key.kid, validate=True)).bytes_le).decode('ascii')
    except ValueError:
        raise ServiceError('invalid playready key ID') from None
    return PlayReadyKey(f'{key.uri_prefix},{key.kid}', (
        '<WRMHEADER xmlns="http://schemas.microsoft.com/DRM/2007/03/PlayReadyHeader" version="4.3.0.0"><DATA><PROTECTINFO><KIDS>'
        f'<KID ALGID="AESCBC" VALUE="{kid}"></KID></KIDS></PROTECTINFO></DATA></WRMHEADER>'))


def parse(rows):
    for row in rows:
        if row.startswith(hls.KEY):
            key = hls.attributes(row[len(hls.KEY):])
            if key.get('KEYFORMAT') == KEYFORMAT:
                return from_uri(key.get('URI', ''))
    raise ServiceError('no playready key in playlist')


async def read(client, url):
    return parse(await media_playlist(client, url))
