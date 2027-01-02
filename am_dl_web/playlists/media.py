from am_dl_web.core.errors import ServiceError
from am_dl_web.net.fetch import fetch_text
from am_dl_web.playlists import hls

MAX_DEPTH = 4


async def media_playlist(client, url):
    for _ in range(MAX_DEPTH + 1):
        rows = hls.lines(await fetch_text(client, url))
        if not any(row.startswith(hls.STREAM) for row in rows):
            return rows
        streams = hls.variants(rows)
        if not streams:
            raise ServiceError('master playlist has no variants')
        url = hls.absolute(url, streams[0][1])
    raise ServiceError('playlist nesting limit exceeded')
