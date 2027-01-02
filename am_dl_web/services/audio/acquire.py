from am_dl_web.playlists import playready as playready_key, widevine as widevine_key


class AudioAcquirer:
    def __init__(self, client, developer, account, playback, widevine, playready):
        self.client, self.developer, self.account = client, developer, account
        self.playback, self.widevine, self.playready = playback, widevine, playready

    async def acquire(self, track_id):
        token = await self.developer.get()
        user_token = self.account.get()
        url = await self.playback.aac_playlist(track_id, token, user_token)
        playlist_key = await widevine_key.read(self.client, url)
        if self.widevine.device:
            return await self.widevine.key(track_id, playlist_key, token, user_token), url
        return await self.playready.key(track_id, playready_key.from_widevine(playlist_key), token, user_token), url
