import json

from starlette.responses import Response


def json_reply(value, status=200):
    return Response(json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n', status,
                    {'Cache-Control': 'no-store'}, 'application/json')


def text_error(message, status):
    return Response(message + '\n', status, {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'},
                    'text/plain; charset=utf-8')
