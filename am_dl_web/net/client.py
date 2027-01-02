from http.cookiejar import CookieJar, DefaultCookiePolicy
import logging
import time

import httpx2

from am_dl_web.core.errors import RateLimited

log = logging.getLogger(__name__)
COOLDOWN = 30
ACCOUNT_HEADERS = ('media-user-token', 'x-apple-music-user-token')

BROWSER_USER_AGENT = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                      'Chrome/91.0.4472.124 Safari/537.36')


class AppleClient(httpx2.AsyncClient):
    clock = staticmethod(time.monotonic)

    def __init__(self, **options):
        super().__init__(**options)
        self.paused = {}

    async def send(self, request, **options):
        target = 'account' if 'x-apple-music-user-token' in request.headers else request.url.host
        if self.clock() < self.paused.get(target, 0):
            raise RateLimited()
        if any(name in request.headers for name in ACCOUNT_HEADERS):
            options['follow_redirects'] = False
        response = await super().send(request, **options)
        if response.status_code == 429:
            self.paused[target] = self.clock() + COOLDOWN
            log.warning('Apple sent 429, pausing for %ds', COOLDOWN)
        return response


def apple_client(transport=None):
    return AppleClient(
        transport=transport, http2=transport is None, trust_env=False, follow_redirects=True, max_redirects=10,
        timeout=httpx2.Timeout(60, connect=15, pool=None),
        limits=httpx2.Limits(max_connections=None, max_keepalive_connections=20),
        cookies=CookieJar(DefaultCookiePolicy(allowed_domains=[])),
        headers={'Accept-Encoding': 'gzip'})
