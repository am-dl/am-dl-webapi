import asyncio
import itertools
import logging
import time

from am_dl_web.core.validation import safe_id

log = logging.getLogger(__name__)
_sequence = itertools.count(1)


class RequestLog:
    def __init__(self, track_id, interval=10):
        self.number, self.track, self.started = next(_sequence), safe_id(track_id), time.monotonic()
        self.interval = interval
        self._emit('accepted')
        self.waiting = asyncio.create_task(self._wait())

    def _elapsed(self):
        return int((time.monotonic() - self.started) * 1000)

    def _emit(self, status):
        log.info('[request] request=%d id=%s status=%s elapsed_ms=%d', self.number, self.track, status, self._elapsed())

    async def _wait(self):
        while True:
            await asyncio.sleep(self.interval)
            self._emit('waiting')

    def finish(self, status_code):
        self.waiting.cancel()
        outcome = 'cancelled' if status_code == 499 else 'success' if 200 <= status_code < 300 else 'failed'
        log.info('[request] request=%d id=%s status=%s http_status=%d elapsed_ms=%d',
                 self.number, self.track, outcome, status_code, self._elapsed())
