import asyncio
from contextlib import contextmanager
from dataclasses import dataclass
import logging

import httpx2

from am_dl_web.core.errors import ServiceError
from am_dl_web.net.fetch import fetch_text
from am_dl_web.playlists import audio, video
from am_dl_web.playlists import playready as playready_key, widevine as widevine_key

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class AcquiredVideo:
    video_url: str
    audio_url: str
    video_key: str
    audio_key: str


@contextmanager
def step(name):
    try:
        yield
    except (ServiceError, httpx2.HTTPError) as error:
        raise ServiceError(f'{name}: {error or type(error).__name__}') from None


class VideoAcquirer:
    def __init__(self, client, developer, account, playback, widevine, playready):
        self.client, self.developer, self.account, self.playback = client, developer, account, playback
        self.systems = {'widevine': (widevine_key, widevine)}
        if playready:
            self.systems['playready'] = (playready_key, playready)

    async def acquire(self, request):
        token = await self.developer.get()
        user_token = self.account.get()
        with step('failed to get master m3u8'):
            master_url = await self.playback.hls_master(request.id, token, user_token)
            master = await fetch_text(self.client, master_url)
        with step('failed to extract video stream'):
            video_url = video.select(master_url, master, request.quality)
            best = video.size(video.select(master_url, master, '4k'))
        if request.downgraded and best[1] > 1080:
            log.warning('[MV] id=%s is available in %dx%d but was downgraded to 1080p. Provide a .prd file in devices to fetch 4K streams.',
                        request.id, *best)
        with step('failed to extract audio stream'):
            track, count = audio.select(master_url, master, request.audio_codec)
        log.info('[MV audio] codec=%s bitrate_kbps=%d candidates=%d', track.codec, track.bitrate, count)
        keys = await self._keys(request, {'video': video_url, 'audio': track.url}, token, user_token)
        return AcquiredVideo(video_url, track.url, *keys)

    async def _keys(self, request, playlists, token, user_token):
        jobs = [asyncio.create_task(self._key(request, kind, url, token, user_token)) for kind, url in playlists.items()]
        try:
            return await asyncio.gather(*jobs)
        finally:
            for job in jobs:
                job.cancel()

    async def _key(self, request, kind, url, token, user_token):
        reader, client = self.systems[request.key_system]
        with step(f'failed to get {kind} key'):
            return await client.key(request.id, await reader.read(self.client, url), token, user_token)
