"""In-process sliding-window rate limiter (login per IP, assistant per user).

The prototype runs one API process (Blueprint 12), so process memory is the shared state.
A multi-process deployment would need a shared store; that is out of the prototype's scope.
"""

from __future__ import annotations

import threading
import time
from collections import deque

from app.core.http_contract import problem


class RateLimiter:
    def __init__(self, limit: int, window_s: float, detail: str = "Too many requests.") -> None:
        self.limit, self.window_s, self.detail = limit, window_s, detail
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> None:
        """Count one hit for `key`; raise 429 RATE_LIMITED when the window is full."""
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window_s:
                hits.popleft()
            if len(hits) >= self.limit:
                retry_after = max(1, int(self.window_s - (now - hits[0])) + 1)
                raise problem(
                    429, "RATE_LIMITED", self.detail, headers={"Retry-After": str(retry_after)}
                )
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
