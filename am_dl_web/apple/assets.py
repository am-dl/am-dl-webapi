from am_dl_web.core import urls
from am_dl_web.core.errors import RateLimited, ServiceError
from am_dl_web.net.client import BROWSER_USER_AGENT
from am_dl_web.net.fetch import status_text


class PlayAssets:
    def __init__(self, client):
        self.client = client

    async def master(self, media_id, kind, token, user_token):
        response = await self.client.get(urls.ASSETS, params={
            'id': media_id, 'kind': kind, 'includeLicenseUrls': 'true',
            'hlsEncryption': 'CBC', 'hlsProfile': 'enhancedHls'}, headers={
            'Authorization': 'Bearer ' + token, 'media-user-token': user_token,
            'Origin': urls.SITE, 'User-Agent': BROWSER_USER_AGENT})
        if response.status_code == 429:
            raise RateLimited()
        if response.status_code != 200:
            raise ServiceError(status_text(response))
        try:
            assets = (response.json().get('results') or {}).get('assets') or []
        except (ValueError, AttributeError):
            raise ServiceError('invalid assets response') from None
        for asset in assets:
            if isinstance(asset, dict) and (asset.get('url') or asset.get('URL')):
                return asset.get('url') or asset['URL']
        raise ServiceError('Unavailable')
