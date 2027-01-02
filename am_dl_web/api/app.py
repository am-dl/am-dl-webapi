from contextlib import asynccontextmanager

from starlette.applications import Starlette
from starlette.routing import Route

from am_dl_web.api.endpoint import endpoint
from am_dl_web.api.replies import text_error
from am_dl_web.api.routes import atmos, prepare, song, status
from am_dl_web.api.startup import running

METHODS = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']
API = (
    ('/api/get-key', 'audio_preparation', song.handle),
    ('/api/atmos/keys', 'atmos_preparation', atmos.handle),
    ('/api/mv/prepare', 'mv_preparation', prepare.handle),
)


async def not_found(request, error):
    return text_error('Not found', 404)


def create_app(settings=None, services=None):
    @asynccontextmanager
    async def lifespan(app):
        if services is not None:
            yield
            return
        async with running(settings) as app.state.services:
            yield

    app = Starlette(lifespan=lifespan, exception_handlers={404: not_found}, routes=[
        Route('/', status.handler('ok'), methods=METHODS), Route('/health', status.handler('healthy'), methods=METHODS),
        *(Route(path, endpoint(name, handler), methods=METHODS) for path, name, handler in API)])
    app.state.services = services
    return app
