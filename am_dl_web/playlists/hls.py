from urllib.parse import urljoin

from am_dl_web.core.errors import ServiceError

STREAM, MEDIA, KEY, MAP, SEGMENT = ('#EXT-X-STREAM-INF:', '#EXT-X-MEDIA:', '#EXT-X-KEY:', '#EXT-X-MAP:', '#EXTINF:')
SESSION = '#EXT-X-SESSION-DATA:'


def lines(text):
    rows = [row.strip() for row in text.lstrip('\ufeff').split('\n')]
    rows = [row for row in rows if row]
    if not rows or not rows[0].startswith('#EXTM3U'):
        raise ServiceError('not an m3u8 playlist')
    return rows


def attributes(text):
    result = {}
    text = text.strip()
    while text:
        name, separator, text = text.partition('=')
        name = name.strip()
        if not separator or not name:
            raise ServiceError('invalid HLS attributes')
        if text.startswith('"'):
            value, closed, text = text[1:].partition('"')
            if not closed:
                raise ServiceError('invalid HLS quoted attribute')
        else:
            value, comma, rest = text.partition(',')
            value, text = value.strip(), comma + rest
        if name in result:
            raise ServiceError('duplicate HLS attribute')
        result[name] = value
        text = text.strip()
        if text:
            if text[0] != ',' or len(text) == 1:
                raise ServiceError('invalid HLS attribute separator')
            text = text[1:].strip()
    return result


def variants(rows):
    result, pending = [], None
    for row in rows:
        if row.startswith(STREAM):
            pending = attributes(row[len(STREAM):])
        elif pending is not None and not row.startswith('#'):
            result.append((pending, row))
            pending = None
    return result


def renditions(rows, kind):
    found = (attributes(row[len(MEDIA):]) for row in rows if row.startswith(MEDIA))
    return [item for item in found if item.get('TYPE') == kind]


def session_data(rows):
    result = {}
    for row in rows:
        if row.startswith(SESSION):
            item = attributes(row[len(SESSION):])
            data_id, value = item.get('DATA-ID'), item.get('VALUE')
            if data_id and value:
                result[data_id] = value
    return result


def master(text):
    rows = lines(text)
    if not any(row.startswith(STREAM) for row in rows):
        raise ServiceError('m3u8 is not a master playlist')
    return rows


def absolute(base, uri):
    return urljoin(base, uri)
