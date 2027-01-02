import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import logging

from am_dl_web.api.access import open_to_others
from am_dl_web.apple.assets import PlayAssets
from am_dl_web.apple.catalog import Catalog
from am_dl_web.apple.developer import DeveloperToken
from am_dl_web.apple.accounts import UserToken
from am_dl_web.apple.playback import WebPlayback
from am_dl_web.config import Settings
from am_dl_web.drm.playready.client import PlayReadyClient
from am_dl_web.drm.playready.device import default_device as playready_device
from am_dl_web.drm.widevine.client import WidevineClient
from am_dl_web.monitoring.licenses import LicenseLog
from am_dl_web.net.client import apple_client
from am_dl_web.services.atmos.acquire import AtmosAcquirer
from am_dl_web.services.atmos.service import AtmosService
from am_dl_web.services.audio.acquire import AudioAcquirer
from am_dl_web.services.audio.service import AudioService
from am_dl_web.services.video.acquire import VideoAcquirer
from am_dl_web.services.video.service import MusicVideoService
from am_dl_web.tasks.jobs import SharedJobs

log = logging.getLogger(__name__)


@dataclass
class Services:
    settings: Settings
    developer: DeveloperToken
    catalog: Catalog
    audio: AudioService
    atmos: AtmosService
    videos: MusicVideoService
    secrets: tuple = field(repr=False)


def build_services(settings, client, jobs):
    account, playback, catalog = UserToken(settings.user_token), WebPlayback(client), Catalog(client)
    assets = PlayAssets(client)
    developer = DeveloperToken(client, jobs)
    widevine, device = WidevineClient(client, LicenseLog()), playready_device()
    playready = PlayReadyClient(client, device) if device else None
    if not widevine.device and not playready:
        raise ValueError('devices/ is empty. Put a .wvd or .prd file there.')
    if not widevine.device:
        log.warning('No .wvd file in devices. Using PlayReady for everything.')
    elif not playready:
        log.warning('No .prd file in devices. Music videos are limited to 1080p.')
    return Services(
        settings, developer, catalog,
        AudioService(AudioAcquirer(client, developer, account, playback, widevine, playready), jobs),
        AtmosService(AtmosAcquirer(client, developer, account, catalog, assets, widevine, playready), jobs),
        MusicVideoService(VideoAcquirer(client, developer, account, playback, widevine, playready), jobs),
        (settings.api_token, settings.user_token))


async def warm_up(developer):
    try:
        await developer.get()
    except Exception as error:
        log.warning('Could not get the Apple developer token at startup (%s). Trying again on the first request.', type(error).__name__)


@asynccontextmanager
async def running(settings, transport=None):
    if open_to_others(settings):
        log.warning('API_TOKEN is empty and HOST is %s. Anyone who can reach this address can use your API.', settings.host)
    jobs = SharedJobs()
    async with apple_client(transport) as client:
        services = build_services(settings, client, jobs)
        warming = asyncio.create_task(warm_up(services.developer))
        try:
            yield services
        finally:
            warming.cancel()
            await jobs.close()
