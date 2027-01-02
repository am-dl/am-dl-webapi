import asyncio

from am_dl_web.core.errors import ServiceError
from am_dl_web.core.validation import valid_content_key, valid_url

TIMEOUT = 60


class AtmosService:
    def __init__(self, acquirer, jobs):
        self.acquirer, self.jobs = acquirer, jobs

    async def prepare(self, request):
        return await self.jobs.run(request, lambda: self._fresh(request))

    async def _fresh(self, request):
        async with asyncio.timeout(TIMEOUT):
            stream_url, key = await self.acquirer.acquire(request)
            if not (valid_content_key(key) and valid_url(stream_url)):
                raise ServiceError('invalid atmos key result')
            return stream_url, key
