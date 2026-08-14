"""
Sliding Window rate limiting, keyed per API key (client).

Requirement covered: "Implement one rate limiting algorithm: Sliding Window."

Algorithm:
    For each client, keep a deque of the timestamps of their recent requests.
    On a new request, drop all timestamps older than `window_seconds` from the
    left of the deque, then check whether the remaining count is already at
    the limit. This gives a smooth, continuously-sliding window (as opposed
    to Fixed Window, which resets abruptly at fixed boundaries).
"""

import time
import threading
from collections import deque, defaultdict
from typing import Deque, Dict

from gateway.config import RATE_LIMIT_MAX_REQUESTS, RATE_LIMIT_WINDOW_SECONDS


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = RATE_LIMIT_MAX_REQUESTS, window_seconds: int = RATE_LIMIT_WINDOW_SECONDS):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def is_allowed(self, client_key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            window = self._requests[client_key]

            # Evict timestamps that have fallen outside the sliding window
            while window and now - window[0] > self.window_seconds:
                window.popleft()

            if len(window) >= self.max_requests:
                return False

            window.append(now)
            return True

    def remaining(self, client_key: str) -> int:
        now = time.monotonic()
        with self._lock:
            window = self._requests[client_key]
            while window and now - window[0] > self.window_seconds:
                window.popleft()
            return max(0, self.max_requests - len(window))


# Single shared instance used by the gateway
rate_limiter = SlidingWindowRateLimiter()
