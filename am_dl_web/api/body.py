import json

from am_dl_web.core.errors import BadRequest
from am_dl_web.core.text import clean

INVALID = 'Invalid request body'


async def read_json(request, limit=64 * 1024):
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > limit:
            raise BadRequest(INVALID)
    try:
        return json.loads(data.decode('utf-8', 'replace'))
    except (ValueError, RecursionError):
        raise BadRequest(INVALID) from None


def fields(value, types):
    if not isinstance(value, dict):
        raise BadRequest(INVALID)
    folded = {name.lower(): item for name, item in value.items() if name not in types}
    result = {}
    for name, kind in types.items():
        item = value.get(name, folded.get(name.lower()))
        if item is None:
            item = kind()
        if type(item) is not kind:
            raise BadRequest(INVALID)
        result[name] = clean(item) if kind is str else item
    return result
