import asyncio
import logging

import httpx2

from am_dl_web.core import urls
from am_dl_web.core.errors import ServiceError
from am_dl_web.drm import licensing
from am_dl_web.drm.playready import challenge, license as playready_license

log = logging.getLogger(__name__)
KEY_SYSTEMS = ('com.microsoft.playready', 'com.microsoft.playready.recommendation')
USER_AGENT = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/108.0.0.0 Safari/537.36')


class PlayReadyClient:
    def __init__(self, client, device):
        self.client, self.device = client, device

    async def key(self, adam_id, playlist_key, token, user_token):
        for number, key_system in enumerate(KEY_SYSTEMS, 1):
            try:
                return await self._try(key_system, adam_id, playlist_key, token, user_token)
            except (ServiceError, httpx2.HTTPError) as error:
                log.warning('[license] playready attempt=%d failed (%s)', number, type(error).__name__)
                if number == len(KEY_SYSTEMS):
                    raise

    async def _try(self, key_system, adam_id, playlist_key, token, user_token):
        request = await asyncio.to_thread(challenge.build, self.device, playlist_key.wrm_header)
        response = await self.client.post(urls.LICENSE, json=licensing.body(request, key_system, playlist_key.uri, adam_id),
            headers={'Origin': urls.SITE, 'Referer': urls.SITE + '/', 'User-Agent': USER_AGENT,
                     'Authorization': 'Bearer ' + token, 'x-apple-music-user-token': user_token})
        if response.status_code != 200:
            raise ServiceError(f'license http {response.status_code}')
        return await asyncio.to_thread(playready_license.content_key, self.device, licensing.decode(response))
