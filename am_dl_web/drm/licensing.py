import base64
import binascii
import time

from am_dl_web.core.errors import RateLimited, ServiceError
from am_dl_web.monitoring.licenses import LicenseEvent


def body(challenge, key_system, uri, adam_id):
    return {'challenge': base64.b64encode(challenge).decode('ascii'), 'key-system': key_system, 'uri': uri,
            'adamId': adam_id, 'isLibrary': False, 'user-initiated': True}


def decode(response):
    if response.status_code == 429:
        raise RateLimited()
    try:
        value = response.json()
        error, status, license_text = value.get('errorCode') or 0, value.get('status') or 0, value.get('license') or ''
        if error == 0 and status == 0:
            return base64.b64decode(license_text, validate=True)
    except (ValueError, AttributeError, TypeError, binascii.Error):
        raise ServiceError(f'license http {response.status_code}: invalid response') from None
    raise ServiceError(f'error in license response, code: {error}, status: {status}')


def event(response, started):
    limits = ' | '.join(f'{name}: {value}' for name, value in response.headers.items()
                        if 'ratelimit' in name.lower() or 'rate-limit' in name.lower())
    return LicenseEvent(response.status_code, int((time.monotonic() - started) * 1000),
                        response.headers.get('Retry-After', ''), limits)
