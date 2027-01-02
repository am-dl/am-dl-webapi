import re

from am_dl_web.core.errors import FormatUnavailable
from am_dl_web.playlists import hls

PATTERNS = {
    'atmos': re.compile(r'audio-atmos-.*'),
    'binaural': re.compile(r'audio-stereo-\d+-binaural'),
    'downmix': re.compile(r'audio-stereo-\d+-downmix'),
}


def normalize_master(url):
    return re.sub(r'(P\d+)_[^/]+(\.m3u8)', r'\1_default\2', url)


def bandwidth(info):
    value = info.get('AVERAGE-BANDWIDTH') or info.get('BANDWIDTH') or '0'
    return int(value) if value.isdigit() else 0


def select_stream(master_url, rows, codec):
    pattern = PATTERNS[codec]
    matches = [(info, uri) for info, uri in hls.variants(rows)
               if pattern.fullmatch(info.get('AUDIO', ''))]
    if not matches:
        raise FormatUnavailable(codec)
    if codec == 'atmos':
        ec3 = [item for item in matches if 'ec-3' in (item[0].get('CODECS') or '').lower()]
        if ec3:
            matches = ec3
    info, uri = max(matches, key=lambda item: bandwidth(item[0]))
    return hls.absolute(master_url, uri), info
