from urllib.parse import quote

from am_dl_web.core import urls
from am_dl_web.core.errors import ServiceError
from am_dl_web.net.client import BROWSER_USER_AGENT
from am_dl_web.net.fetch import status_text


class Catalog:
    def __init__(self, client):
        self.client = client

    async def _json(self, path, token, params):
        headers = {'Authorization': 'Bearer ' + token, 'User-Agent': BROWSER_USER_AGENT, 'Origin': urls.SITE}
        response = await self.client.get(urls.CATALOG + path, params=params, headers=headers)
        if response.status_code != 200:
            raise ServiceError(status_text(response))
        try:
            value = response.json()
        except ValueError:
            value = None
        if not isinstance(value, dict):
            raise ServiceError('invalid catalog response')
        return value

    async def _rows(self, path, token, params):
        rows = (await self._json(path, token, params)).get('data') or []
        return [row for row in rows if isinstance(row, dict)]

    async def music_video(self, storefront, video_id, token):
        return await self._rows(f'catalog/{quote(storefront, safe="")}/music-videos/{quote(video_id, safe="")}', token, {'l': 'en-US'})

    async def song(self, storefront, song_id, token):
        rows = await self._rows(f'catalog/{quote(storefront, safe="")}/songs/{quote(song_id, safe="")}', token, {'l': 'en-US'})
        if not rows:
            raise ServiceError('Unavailable')
        return rows[0]
