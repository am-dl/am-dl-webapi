from dataclasses import dataclass
from urllib.parse import urlsplit

from am_dl_web.core.errors import ServiceError
from am_dl_web.core.validation import valid_url
from am_dl_web.playlists import hls
from am_dl_web.core.codecs import bitrate, codec

ORDER = {'atmos': ('atmos', 'aac')}


@dataclass(frozen=True)
class AudioChoice:
    url: str
    codec: str
    bitrate: int


def group_codecs(streams):
    groups = {}
    for stream, _ in streams:
        if not stream.get('AUDIO'):
            continue
        found = groups.setdefault(stream['AUDIO'], set())
        for name in stream.get('CODECS', '').lower().split(','):
            name = name.strip()
            if name.startswith('mp4a.40'):
                found.add('aac')
            elif name in ('ec-3', 'ac-3'):
                found.add(name)
    return groups


def rendition_codec(item, groups, path):
    named = codec(item.get('GROUP-ID', ''), path)
    if 'JOC' in item.get('CHANNELS', '').upper():
        return 'atmos'
    known = groups.get(item.get('GROUP-ID', ''), set())
    if 'ec-3' in known:
        return 'atmos' if named == 'atmos' else 'ec3'
    if 'ac-3' in known:
        return 'ac3'
    return 'aac' if known == {'aac'} else named


def audio_only(codecs):
    names = [name.strip() for name in codecs.lower().split(',')]
    return bool(codecs) and all(name.startswith('mp4a.') or name in ('ac-3', 'ec-3') for name in names)


def candidates(url, rows):
    streams = hls.variants(rows)
    groups = group_codecs(streams)
    for item in hls.renditions(rows, 'AUDIO'):
        target = hls.absolute(url, item.get('URI', '')) if item.get('URI') else ''
        if valid_url(target):
            yield AudioChoice(target, rendition_codec(item, groups, urlsplit(target).path), bitrate(target, item.get('GROUP-ID', '')))
    for stream, uri in streams:
        if stream.get('RESOLUTION') or stream.get('VIDEO') or not audio_only(stream.get('CODECS', '')):
            continue
        target, group = hls.absolute(url, uri), stream.get('AUDIO') or stream['CODECS']
        rate = stream.get('AVERAGE-BANDWIDTH') or stream.get('BANDWIDTH') or '0'
        if valid_url(target):
            yield AudioChoice(target, codec(group, urlsplit(target).path),
                              bitrate(target, group) or (int(rate) // 1000 if rate.isdecimal() else 0))


def select(url, text, preference):
    order = ORDER.get(preference, ('aac',))
    rank = lambda item: (order.index(item.codec) if item.codec in order else len(order), -item.bitrate)
    best = {}
    for item in candidates(url, hls.master(text)):
        if item.url not in best or rank(item) < rank(best[item.url]):
            best[item.url] = item
    accepted = [item for item in best.values() if item.codec in order]
    if not accepted:
        raise ServiceError('no suitable audio stream found')
    return min(accepted, key=rank), len(best)
