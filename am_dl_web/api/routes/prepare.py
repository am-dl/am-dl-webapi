import asyncio
import logging
import re

from am_dl_web.api.body import fields, read_json
from am_dl_web.api.disconnect import ClientGone, while_connected
from am_dl_web.api.failures import category, video_error
from am_dl_web.api.replies import json_reply
from am_dl_web.core.errors import BadRequest
from am_dl_web.services.video.metadata import video_metadata
from am_dl_web.services.video.request import VideoRequest

log = logging.getLogger(__name__)
LINK = re.compile(r'https://(?:beta\.|classical\.)?music\.apple\.com/([a-z]{2})/music-video/(?:[^/?#]+/)?(?:id)?([0-9]{1,20})/?(?:[?#].*)?')


def parse(body, codec):
    link, quality = LINK.fullmatch(body['url']), body['quality'] or '4k'
    if not link or quality not in ('4k', '1080p'):
        raise BadRequest('Invalid url or quality')
    return VideoRequest(link[2], link[1], quality, 'playready', codec)


def failure_status(error):
    if category(str(error))[0] == 'rate_limited':
        return 429
    return 504 if isinstance(error, TimeoutError) else 502


async def details(services, video):
    try:
        found = await video_metadata(services.developer, services.catalog, video.storefront, video.id)
    except Exception as error:
        log.warning('[MV metadata] lookup failed (%s)', type(error).__name__)
        return {}
    return {name: value for name, value in (found or {}).items() if value}


async def handle(request, services):
    video = parse(fields(await read_json(request), {'url': str, 'quality': str}), services.settings.default_mv_audio)
    video = services.videos.supported(video)
    lookup = asyncio.create_task(details(services, video))
    try:
        found = await while_connected(request, services.videos.prepare(video))
        return json_reply({
            'version': 1, 'kind': 'mv-browser', 'mvId': video.id, 'quality': video.quality, 'storefront': video.storefront,
            'metadata': await lookup,
            'video': {'url': found['video_url'], 'key': found['video_key']},
            'audio': {'url': found['audio_url'], 'key': found['audio_key']}})
    except ClientGone:
        raise
    except Exception as error:
        return video_error(error, failure_status(error), services.secrets)
    finally:
        lookup.cancel()
