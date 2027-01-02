import asyncio
from collections import Counter


class SharedJobs:
    def __init__(self):
        self.jobs, self.waiting = {}, Counter()

    async def run(self, key, work):
        job = self.jobs.get(key)
        if job is None:
            job = self.jobs[key] = asyncio.create_task(work())
            job.add_done_callback(lambda done: self._finished(key, done))
        self.waiting[job] += 1
        try:
            return await asyncio.shield(job)
        finally:
            self._left(key, job)

    def _left(self, key, job):
        self.waiting[job] -= 1
        if self.waiting[job]:
            return
        del self.waiting[job]
        if not job.done():
            self._forget(key, job)
            job.cancel()

    def _forget(self, key, job):
        if self.jobs.get(key) is job:
            del self.jobs[key]

    def _finished(self, key, job):
        self._forget(key, job)
        if not job.cancelled():
            job.exception()

    async def close(self):
        jobs = list(self.jobs.values())
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
