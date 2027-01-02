import base64
import binascii
import json

from am_dl_web.core.errors import ServiceError
from am_dl_web.playlists import hls
from am_dl_web.playlists.media import media_playlist
from am_dl_web.playlists.widevine import WIDEVINE, WidevineKey

PREFETCH_PAYLOADS = frozenset((
    bytes.fromhex('000000000000000073312f6531202020'),
    base64.b64decode('AAAAOHBzc2gAAAAA7e+LqXnWSs6jyCfc1R0h7QAAABgSEAAAAAAAAAAAczEvZTEgICBI88aJmwY='),
))
PLAYREADY_PREFETCH = 'AAAAAAAAAABzMS9lMSAgIA=='.encode('utf-16-le')

AUDIO_SESSION_KEY_INFO = 'com.apple.hls.AudioSessionKeyInfo'
AUDIO_ASSET_METADATA = 'com.apple.hls.audioAssetMetadata'


def _decode(sessions, data_id):
    value = sessions.get(data_id)
    if not value:
        return None
    try:
        decoded = json.loads(base64.b64decode(value).decode('utf-8'))
    except (ValueError, binascii.Error):
        return None
    return decoded if isinstance(decoded, dict) else None


def key_from_uri(uri):
    prefix, sep, payload = uri.partition(',')
    if not sep or not payload:
        raise ServiceError('unexpected key URI format')
    try:
        base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        raise ServiceError('unexpected key URI format') from None
    return WidevineKey(prefix, payload)


def _is_prefetch(key):
    try:
        payload = base64.b64decode(key.kid)
        return payload in PREFETCH_PAYLOADS or PLAYREADY_PREFETCH in payload
    except (binascii.Error, ValueError):
        return False


def session_uri(sessions, variant, key_format):
    key_info = _decode(sessions, AUDIO_SESSION_KEY_INFO)
    asset_metadata = _decode(sessions, AUDIO_ASSET_METADATA)
    if key_info is None or asset_metadata is None:
        return None
    variant_id = variant.get('STABLE-VARIANT-ID')
    entry = asset_metadata.get(variant_id) if variant_id else None
    if not isinstance(entry, dict):
        return None
    for drm_id in entry.get('AUDIO-SESSION-KEY-IDS') or []:
        if drm_id != '1':
            item = (key_info.get(drm_id) or {}).get(key_format)
            if isinstance(item, dict) and item.get('URI'):
                return item['URI']
    return None


async def _playlist_key(client, stream_url, key_format):
    uris = []
    for row in await media_playlist(client, stream_url):
        if row.startswith(hls.SEGMENT):
            break
        if row.startswith(hls.KEY):
            item = hls.attributes(row[len(hls.KEY):])
            if item.get('KEYFORMAT', '').lower() == key_format and item.get('URI'):
                uris.append(item['URI'])
    if not uris:
        raise ServiceError('no key information found in media playlist')
    for uri in uris:
        key = key_from_uri(uri)
        if not _is_prefetch(key):
            return key
    raise ServiceError('only the prefetch key was found in the media playlist')


async def content_key(client, stream_url, sessions, variant, key_format=WIDEVINE):
    uri = session_uri(sessions, variant, key_format)
    if uri:
        key = key_from_uri(uri)
        if not _is_prefetch(key):
            return key
    return await _playlist_key(client, stream_url, key_format)
