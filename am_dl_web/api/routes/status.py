from am_dl_web.api.replies import json_reply


def handler(text):
    async def handle(request):
        return json_reply({'status': text})
    return handle
