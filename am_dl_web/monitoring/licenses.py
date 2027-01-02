from dataclasses import dataclass
import logging
import time

log = logging.getLogger(__name__)
WINDOWS = (1, 5, 10, 30, 60, 300)


@dataclass(frozen=True)
class LicenseEvent:
    status: int
    latency_ms: int
    retry_after: str
    rate_headers: str


class LicenseLog:
    def __init__(self, clock=time.monotonic):
        self.clock, self.recent = clock, []

    def record(self, event):
        now = self.clock()
        self.recent = [row for row in self.recent if row[0] >= now - WINDOWS[-1]] + [(now, event.status)]
        if event.status != 200:
            log.warning('[LICENSE] status=%d latency_ms=%d retry_after=%s rate_headers=%s', event.status, event.latency_ms,
                        event.retry_after or 'none', event.rate_headers or 'none')
        if event.status == 429:
            log.warning('[LICENSE 429] recent requests: %s', self.summary(now))

    def summary(self, now):
        parts = []
        for window in WINDOWS:
            statuses = [status for when, status in self.recent if when > now - window]
            parts.append(f'{window}s={len(statuses)} ({sum(status == 200 for status in statuses)} ok)')
        return ' '.join(parts)
