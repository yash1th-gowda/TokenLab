"""Thread-safe in-memory sliding-window rate limiter for demonstrations."""

import math
import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    """Allow a bounded number of requests per client within a time window."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if isinstance(max_requests, bool) or not isinstance(max_requests, int):
            raise TypeError("max_requests must be an integer")
        if max_requests < 1:
            raise ValueError("max_requests must be positive")
        if isinstance(window_seconds, bool) or not isinstance(
            window_seconds, (int, float)
        ):
            raise TypeError("window_seconds must be a number")
        try:
            finite_window = math.isfinite(window_seconds)
        except OverflowError as error:
            raise ValueError("window_seconds must be finite") from error
        if not finite_window:
            raise ValueError("window_seconds must be finite")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._requests: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, client_id: str) -> bool:
        """Record a request and report whether it is within the configured limit."""
        if not client_id:
            raise ValueError("client_id must not be empty")
        with self._lock:
            now = self._clock()
            cutoff = now - self._window_seconds
            requests = self._requests.setdefault(client_id, deque())
            while requests and requests[0] <= cutoff:
                requests.popleft()
            if len(requests) >= self._max_requests:
                return False
            requests.append(now)
            return True
