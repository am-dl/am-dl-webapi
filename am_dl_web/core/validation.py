import re
from urllib.parse import urlsplit

CATALOG_ID = re.compile(r'[0-9]{1,20}')
STOREFRONT = re.compile(r'[a-z]{2}')
CONTENT_KEY = re.compile(r'[0-9a-fA-F]{32}')
BAD_URL = re.compile(r'[\x00-\x20\x7f]')
BAD_ESCAPE = re.compile(r'%(?![0-9A-Fa-f]{2})')


def valid_content_key(value):
    return isinstance(value, str) and CONTENT_KEY.fullmatch(value) is not None


def valid_url(value):
    if not isinstance(value, str) or not value or BAD_URL.search(value):
        return False
    try:
        url = urlsplit(value)
        url.port
    except ValueError:
        return False
    return url.scheme == 'https' and bool(url.hostname) and '@' not in url.netloc and BAD_ESCAPE.search(url.path) is None


def safe_id(value):
    return value if isinstance(value, str) and CATALOG_ID.fullmatch(value) else 'unknown'
