from am_dl_web.playlists import widevine as widevine_key


class AudioAcquirer:
    def __init__(self, client, developer, account, playback, widevine):
        self.client, self.developer, self.account = client, developer, account
        self.playback, self.widevine = playback, widevine

    async def acquire(self, track_id):
        token = await self.developer.get()
        user_token = self.account.get()
        url = await self.playback.aac_playlist(track_id, token, user_token)
        playlist_key = await widevine_key.read(self.client, url)
        return await self.widevine.key(track_id, playlist_key, token, user_token), url
