from dataclasses import dataclass

from am_dl_web.core.errors import BadRequest
from am_dl_web.core.validation import CATALOG_ID

FIELDS = {'trackId': str}


@dataclass(frozen=True)
class AudioRequest:
    track_id: str

    @classmethod
    def parse(cls, body):
        if not CATALOG_ID.fullmatch(body['trackId']):
            raise BadRequest('trackId is required')
        return cls(body['trackId'])
