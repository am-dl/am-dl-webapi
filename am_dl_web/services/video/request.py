from dataclasses import dataclass


@dataclass(frozen=True)
class VideoRequest:
    id: str
    storefront: str
    quality: str
    key_system: str
    audio_codec: str
    downgraded: bool = False
