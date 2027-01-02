from dataclasses import dataclass

from am_dl_web.core.errors import BadRequest
from am_dl_web.core.validation import CATALOG_ID, STOREFRONT

FIELDS = {'id': str, 'codec': str, 'storefront': str}
CODECS = ('atmos', 'binaural', 'downmix')


@dataclass(frozen=True)
class AtmosRequest:
    track_id: str
    storefront: str
    codec: str

    @classmethod
    def parse(cls, body):
        if not CATALOG_ID.fullmatch(body['id']):
            raise BadRequest('id is required')
        if body['codec'] not in CODECS:
            raise BadRequest('Invalid codec')
        storefront = body['storefront'].strip().lower()
        if not STOREFRONT.fullmatch(storefront):
            raise BadRequest('storefront is required')
        return cls(body['id'], storefront, body['codec'])
