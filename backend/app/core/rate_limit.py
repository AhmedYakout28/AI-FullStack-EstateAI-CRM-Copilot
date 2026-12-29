from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock


class FixedWindowLimiter:
    """Dependency-free limiter for auth endpoints.

    A shared Redis limiter can replace this for horizontally scaled deployments. This
    local limiter is still useful in development and as a last-resort per-process guard.
    """

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(now)
            if len(self._events) > 10_000:
                for stale_key, stale_events in list(self._events.items())[:1_000]:
                    if not stale_events or stale_events[-1] <= cutoff:
                        self._events.pop(stale_key, None)
            return True


login_limiter = FixedWindowLimiter(limit=20, window_seconds=60)
ai_limiter = FixedWindowLimiter(limit=30, window_seconds=60)

register_limiter = FixedWindowLimiter(limit=5, window_seconds=3600)
