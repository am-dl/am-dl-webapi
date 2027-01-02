import re

from am_dl_web.core.errors import ServiceError
from am_dl_web.playlists import hls

SIZE = re.compile(r'_(\d+)x(\d+)')
MAX_HEIGHT = {'4k': 2160}


def bandwidth(stream):
    value = stream[0].get('AVERAGE-BANDWIDTH', '')
    return int(value) if value.isdecimal() else 0


def size(url):
    found = SIZE.search(url)
    return (int(found[1]), int(found[2])) if found else (0, 0)


def select(url, text, quality):
    streams = sorted(hls.variants(hls.master(text)), key=bandwidth, reverse=True)
    if not streams:
        raise ServiceError('no suitable video stream found')
    limit = MAX_HEIGHT.get(quality, 1080)
    for _, uri in streams:
        if 0 < size(uri)[1] <= limit:
            return hls.absolute(url, uri)
    return hls.absolute(url, streams[0][1])
