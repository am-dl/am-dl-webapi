import asyncio


class ClientGone(Exception):
    pass


async def while_connected(request, work):
    async def gone():
        while (await request.receive())['type'] != 'http.disconnect':
            pass
    job, watcher = asyncio.ensure_future(work), asyncio.create_task(gone())
    try:
        await asyncio.wait((job, watcher), return_when=asyncio.FIRST_COMPLETED)
        if not job.done():
            raise ClientGone()
        return job.result()
    finally:
        job.cancel()
        watcher.cancel()
        await asyncio.gather(job, watcher, return_exceptions=True)
