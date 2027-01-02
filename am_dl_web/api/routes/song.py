import logging

from am_dl_web.api.body import fields, read_json
from am_dl_web.api.disconnect import ClientGone, while_connected
from am_dl_web.api.replies import json_reply, text_error
from am_dl_web.core.errors import BadRequest, RateLimited
from am_dl_web.core.validation import safe_id
from am_dl_web.monitoring.requests import RequestLog
from am_dl_web.services.audio.request import FIELDS, AudioRequest

log = logging.getLogger(__name__)


def failure_status(error):
    if isinstance(error, BadRequest):
        return 400
    if isinstance(error, RateLimited):
        return 429
    return 504 if isinstance(error, TimeoutError) else 500


async def handle(request, services):
    body = AudioRequest.parse(fields(await read_json(request), FIELDS))
    report, status = RequestLog(body.track_id), 500
    try:
        key, url = await while_connected(request, services.audio.prepare(body))
        status = 200
        return json_reply({'key': key, 'aac_url': url})
    except ClientGone:
        status = 499
        raise
    except Exception as error:
        status = failure_status(error)
        log.warning('Audio preparation failed trackId=%s status=%d cause=%s',
                    safe_id(body.track_id), status, type(error).__name__)
        return text_error('Unable to prepare audio', status)
    finally:
        report.finish(status)
