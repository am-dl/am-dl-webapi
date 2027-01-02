from dataclasses import dataclass, field
import os


@dataclass(frozen=True)
class Settings:
    user_token: str = field(default='', repr=False)
    api_token: str = field(default='', repr=False)
    default_mv_audio: str = 'aac'
    host: str = '127.0.0.1'
    port: int = 8000

    @classmethod
    def environment(cls, environ=None):
        environ = os.environ if environ is None else environ
        return cls(
            user_token=environ.get('MEDIA_USER_TOKEN', '').strip(),
            api_token=environ.get('API_TOKEN', '').strip(),
            default_mv_audio='atmos' if environ.get('MV_AUDIO_TYPE', '').strip().lower() == 'atmos' else 'aac',
            host=environ.get('HOST') or '127.0.0.1',
            port=int(environ.get('PORT') or 8000))
