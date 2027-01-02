from dataclasses import dataclass

from am_dl_web.core.errors import ServiceError
from am_dl_web.playlists import hls
from am_dl_web.playlists.media import media_playlist

WIDEVINE = 'urn:uuid:edef8ba9-79d6-4ace-a3c8-27dcd51d21ed'


@dataclass(frozen=True)
class WidevineKey:
    uri_prefix: str
    kid: str


def parse(rows):
    keys = []
    for row in rows:
        if row.startswith(hls.SEGMENT):
            break
        if row.startswith(hls.KEY):
            keys.append(hls.attributes(row[len(hls.KEY):]))
    if not keys:
        raise ServiceError('no key information found in media playlist')
    if not any(row.startswith(hls.MAP) for row in rows):
        raise ServiceError('media playlist map URI is missing')
    key = next((item for item in reversed(keys) if item.get('KEYFORMAT', '').lower() == WIDEVINE), keys[-1])
    parts = key.get('URI', '').split(',')
    if len(parts) < 2:
        raise ServiceError('unexpected key URI format')
    return WidevineKey(parts[0], parts[1])


async def read(client, url):
    return parse(await media_playlist(client, url))
