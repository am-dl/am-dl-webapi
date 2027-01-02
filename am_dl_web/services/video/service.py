import asyncio
from dataclasses import replace

from am_dl_web.core.errors import ServiceError
from am_dl_web.core.validation import valid_content_key, valid_url

TIMEOUT = 120


class MusicVideoService:
    def __init__(self, acquirer, jobs):
        self.acquirer, self.jobs = acquirer, jobs

    def supported(self, request):
        if request.key_system in self.acquirer.systems:
            return request
        return replace(request, key_system='widevine', quality='1080p', downgraded=request.quality == '4k')

    async def prepare(self, request):
        return await self.jobs.run(request, lambda: self._fresh(request))

    async def _fresh(self, request):
        async with asyncio.timeout(TIMEOUT):
            found = await self.acquirer.acquire(request)
            if not (all(map(valid_content_key, (found.video_key, found.audio_key))) and
                    all(map(valid_url, (found.video_url, found.audio_url)))):
                raise ServiceError('incomplete music-video result')
            return {'video_url': found.video_url, 'audio_url': found.audio_url,
                    'video_key': found.video_key, 'audio_key': found.audio_key}
