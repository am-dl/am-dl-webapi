import hmac

from am_dl_web.api.replies import text_error

LOCAL = ('127.0.0.1', 'localhost', '::1')


def allowed(request, token):
    if not token:
        return True
    scheme, _, sent = request.headers.get('authorization', '').partition(' ')
    return scheme.lower() == 'bearer' and hmac.compare_digest(sent.strip().encode('latin-1'), token.encode('utf-8'))


def unauthorized():
    reply = text_error('Unauthorized', 401)
    reply.headers['WWW-Authenticate'] = 'Bearer'
    return reply


def open_to_others(settings):
    return not settings.api_token and settings.host not in LOCAL
