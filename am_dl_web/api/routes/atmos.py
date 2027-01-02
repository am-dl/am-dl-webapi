import json
import logging

from am_dl_web.api.body import fields
from am_dl_web.api.disconnect import ClientGone, while_connected
from am_dl_web.api.replies import json_reply, text_error
from am_dl_web.core.errors import BadRequest, FormatUnavailable, RateLimited
from am_dl_web.core.validation import safe_id
from am_dl_web.monitoring.requests import RequestLog
from am_dl_web.services.atmos.request import FIELDS, AtmosRequest

log = logging.getLogger(__name__)

PREFETCH_KEY = '32b8ade1769e26b1ffb8986352793fc6'


def read_query(request):
    raw = request.query_params.get('q')
    if not raw:
        raise BadRequest('q is required')
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise BadRequest('Invalid request') from None
    return fields(data, FIELDS)


def failure_status(error):
    if isinstance(error, BadRequest):
        return 400
    if isinstance(error, RateLimited):
        return 429
    return 504 if isinstance(error, TimeoutError) else 502


async def handle(request, services):
    body = AtmosRequest.parse(read_query(request))
    report, status = RequestLog(body.track_id), 500
    try:
        stream_url, key = await while_connected(request, services.atmos.prepare(body))
        status = 200
        return json_reply({'stream_url': stream_url, 'key0': PREFETCH_KEY, 'key1': key})
    except ClientGone:
        status = 499
        raise
    except FormatUnavailable as error:
        status = 404
        code = 'ATMOS_UNAVAILABLE' if error.codec == 'atmos' else 'FORMAT_UNAVAILABLE'
        return json_reply({'code': code, 'codec': error.codec, 'region': body.storefront}, status)
    except Exception as error:
        status = failure_status(error)
        log.warning('Atmos preparation failed trackId=%s storefront=%s status=%d cause=%s',
                    safe_id(body.track_id), body.storefront, status, type(error).__name__)
        return text_error('Unable to prepare atmos audio', status)
    finally:
        report.finish(status)
