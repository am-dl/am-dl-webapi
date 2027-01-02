import logging
import re

from am_dl_web.api.replies import json_reply

log = logging.getLogger(__name__)
RATE_LIMIT = re.compile(r'(?:license http|bad status:)\s*429')
CATEGORIES = (
    ('authentication', 'Authentication is unavailable. Please try again later.', ('media_user_token', 'authentication is unavailable')),
    ('license', 'Unable to authorize playback. Please try again later.', ('license', 'failed to get video key', 'failed to get audio key')),
    ('playback', 'Unable to start playback. Please try again later.', ('failed to get master m3u8', 'unavailable')),
)
PRIVATE = [re.compile(pattern) for pattern in (
    r'''(?i)https?://[^\s"'<>]+''', r'''(?i)Bearer\s+[^\s"',;]+''',
    r'\b0\.Ao[A-Za-z0-9+/=]+|\beyJ[A-Za-z0-9_.-]+', r'\b[0-9a-fA-F]{32,}\b',
    r'''(?i)["']?(?:\w*(?:token|password|secret|key)|authorization|cookie|license|challenge|pssh|signature)["']?\s*[:=]\s*["'][^"']*["']''')]


def category(detail):
    text = detail.lower()
    if RATE_LIMIT.search(text):
        return 'rate_limited', 'Too many requests. Please try again later.'
    return next(((name, message) for name, message, parts in CATEGORIES if any(part in text for part in parts)),
                ('service', 'The service is temporarily unavailable. Please try again later.'))


def redact(detail, secrets):
    for secret in secrets:
        if len(secret) >= 8:
            detail = detail.replace(secret, '[REDACTED]')
    for pattern in PRIVATE:
        detail = pattern.sub('[REDACTED]', detail)
    return detail[:16384]


def video_error(error, status, secrets):
    detail = str(error) or type(error).__name__
    code, message = category(detail)
    log.warning('MV request failed: category=%s http_status=%d detail=%s', code, status, redact(detail, secrets))
    return json_reply({'error_code': code, 'detail': message}, status)
