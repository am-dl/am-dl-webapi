from am_dl_web.core.errors import RateLimited, ServiceError


def status_text(response):
    return f'{response.status_code} {response.reason_phrase}'.strip()


async def fetch_text(client, url):
    response = await client.get(url)
    if response.status_code == 429:
        raise RateLimited()
    if response.status_code != 200:
        raise ServiceError('bad status: ' + status_text(response))
    return response.content.decode('utf-8', 'replace')
