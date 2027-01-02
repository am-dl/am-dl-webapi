import asyncio

from am_dl_web.core.errors import ServiceError
from am_dl_web.core.validation import valid_content_key, valid_url

TIMEOUT = 60


class AudioService:
    def __init__(self, acquirer, jobs):
        self.acquirer, self.jobs = acquirer, jobs

    async def prepare(self, request):
        return await self.jobs.run(request, lambda: self._fresh(request))

    async def _fresh(self, request):
        async with asyncio.timeout(TIMEOUT):
            key, url = await self.acquirer.acquire(request.track_id)
            if not (valid_content_key(key) and valid_url(url)):
                raise ServiceError('invalid audio key result')
            return key, url
