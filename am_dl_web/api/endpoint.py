import logging

from am_dl_web.api.access import allowed, unauthorized
from am_dl_web.api.disconnect import ClientGone
from am_dl_web.api.replies import text_error
from am_dl_web.core.errors import BadRequest

log = logging.getLogger(__name__)


def endpoint(name, handler):
    async def run(request):
        services = request.app.state.services
        try:
            if allowed(request, services.settings.api_token):
                return await handler(request, services)
            return unauthorized()
        except ClientGone:
            return text_error('request cancelled', 499)
        except BadRequest as error:
            return text_error(str(error), 400)
        except Exception as error:
            log.error('[api] %s failed (%s)', name, type(error).__name__)
            return text_error('Internal Server Error', 500)
    return run
