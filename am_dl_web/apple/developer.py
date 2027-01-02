import asyncio
import base64
import json
import re
import time

import httpx2

from am_dl_web.core import urls
from am_dl_web.core.errors import ServiceError

USER_AGENT = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/108.0.0.0 Safari/537.36')
PAGES = (urls.SITE + '/us/browse', urls.SITE + '/us/home')
JWT = re.compile(r'eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+')
SCRIPTS = tuple(re.compile(r'''(?:src|href|data-src)=["'](/assets/''' + name + r'''\.js)["']''', re.I)
                for name in ('index~[a-z0-9]+', 'index-legacy~[a-z0-9]+', r'[A-Za-z0-9/_.\-]+'))
MAX_SCRIPTS = 12
TIMEOUT, MARGIN = 60, 60
MAX_AGE = 3600


def script_rank(url):
    name = url.lower()
    if 'index-legacy~' in name:
        return 0
    if 'index~' in name:
        return 1
    return 2 if any(part in name for part in ('app~', 'main~', 'bootstrap~')) else 3


def script_urls(html):
    found = dict.fromkeys(urls.SITE + path for pattern in SCRIPTS for path in pattern.findall(html))
    return sorted(found, key=script_rank)


async def _read(client, url, **headers):
    try:
        response = await client.get(url, headers={'User-Agent': USER_AGENT, **headers})
    except httpx2.HTTPError:
        return ''
    return response.content.decode('utf-8', 'replace') if response.status_code == 200 else ''


def expiry(token):
    try:
        claims = token.split('.')[1]
        return float(json.loads(base64.urlsafe_b64decode(claims + '=' * (-len(claims) % 4)))['exp'])
    except (ValueError, KeyError, TypeError):
        return 0


class DeveloperToken:
    def __init__(self, client, jobs, clock=time.time):
        self.client, self.jobs, self.clock = client, jobs, clock
        self.token, self.until = '', 0

    async def get(self):
        if self.clock() < self.until:
            return self.token
        return await self.jobs.run('developer token', self._refresh)

    async def _refresh(self):
        async with asyncio.timeout(TIMEOUT):
            self.token = await find_token(self.client)
        self.until = min(self.clock() + MAX_AGE, expiry(self.token) - MARGIN)
        return self.token


async def find_token(client):
    html = ''
    for page in PAGES:
        html = await _read(client, page, **{'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                                            'Accept-Language': 'en-US,en;q=0.9', 'Cache-Control': 'no-cache'})
        if html:
            break
    if match := JWT.search(html):
        return match[0]
    for url in script_urls(html)[:MAX_SCRIPTS]:
        if match := JWT.search(await _read(client, url)):
            return match[0]
    raise ServiceError('Apple token unavailable')
