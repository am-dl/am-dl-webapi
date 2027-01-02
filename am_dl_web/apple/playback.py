from am_dl_web.core import urls
from am_dl_web.core.errors import RateLimited, ServiceError
from am_dl_web.net.client import BROWSER_USER_AGENT

AAC_256 = '28:ctrp256'


class WebPlayback:
    def __init__(self, client):
        self.client = client

    async def _song(self, adam_id, token, user_token):
        response = await self.client.post(urls.PLAYBACK, json={'salableAdamId': adam_id}, headers={
            'Origin': urls.SITE, 'Referer': urls.SITE + '/', 'User-Agent': BROWSER_USER_AGENT,
            'Authorization': 'Bearer ' + token, 'x-apple-music-user-token': user_token})
        if response.status_code == 429:
            raise RateLimited()
        try:
            songs = response.json().get('songList') or []
        except (ValueError, AttributeError):
            raise ServiceError('invalid playback response') from None
        if not songs:
            raise ServiceError('Unavailable')
        return songs[0]

    async def aac_playlist(self, song_id, token, user_token):
        for asset in (await self._song(song_id, token, user_token)).get('assets') or []:
            if asset.get('flavor') == AAC_256 and asset.get('URL'):
                return asset['URL']
        raise ServiceError('Unavailable')

    async def hls_master(self, media_id, token, user_token):
        url = (await self._song(media_id, token, user_token)).get('hls-playlist-url')
        if not url:
            raise ServiceError('Unavailable')
        return url
