from am_dl_web.net.fetch import fetch_text
from am_dl_web.playlists import hls
from am_dl_web.services.atmos import pssh
from am_dl_web.services.atmos.stream import normalize_master, select_stream


class AtmosAcquirer:
    def __init__(self, client, developer, account, catalog, assets, widevine):
        self.client, self.developer, self.account = client, developer, account
        self.catalog, self.assets, self.widevine = catalog, assets, widevine

    async def acquire(self, request):
        token = await self.developer.get()
        user_token = self.account.get()
        song = await self.catalog.song(request.storefront, request.track_id, token)
        play_params = (song.get('attributes') or {}).get('playParams') or {}
        master_url = normalize_master(await self.assets.master(
            play_params.get('id') or request.track_id, play_params.get('kind') or 'song', token, user_token))
        rows = hls.master(await fetch_text(self.client, master_url))
        stream_url, variant = select_stream(master_url, rows, request.codec)
        playlist_key = await pssh.content_key(self.client, stream_url, hls.session_data(rows), variant)
        key = await self.widevine.key(request.track_id, playlist_key, token, user_token)
        return stream_url, key
