import asyncio
import base64
import binascii
import time

from am_dl_web.core import urls
from am_dl_web.core.errors import ServiceError
from am_dl_web.drm import licensing
from am_dl_web.drm.widevine import challenge, license as widevine_license
from am_dl_web.drm.widevine.device import default_device

KEY_SYSTEM = 'com.widevine.alpha'


class WidevineClient:
    def __init__(self, client, license_log, device=None):
        self.client, self.license_log, self.device = client, license_log, device or default_device()

    async def key(self, adam_id, playlist_key, token, user_token):
        if not self.device:
            raise ServiceError('no .wvd file in devices')
        try:
            kid = challenge.key_id(base64.b64decode(playlist_key.kid, validate=True))
        except (binascii.Error, ValueError):
            raise ServiceError('invalid widevine key ID') from None
        request, inner = await asyncio.to_thread(challenge.build, self.device, kid)
        headers = {'Authorization': 'Bearer ' + token, 'x-apple-music-user-token': user_token}
        started = time.monotonic()
        response = await self.client.post(urls.LICENSE, headers=headers, json=licensing.body(
            request, KEY_SYSTEM, playlist_key.uri_prefix + ',' + playlist_key.kid, adam_id))
        self.license_log.record(licensing.event(response, started))
        return await asyncio.to_thread(widevine_license.content_key, self.device, inner, licensing.decode(response))
