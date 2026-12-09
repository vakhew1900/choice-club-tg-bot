from collections import defaultdict, deque
from collections.abc import Callable
import time
from uuid import UUID

from app.constants import (
    DEFAULT_RATE_LIMIT_PER_MINUTE,
    DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
    ErrorCode,
)
from app.errors import AppError


class SlidingWindowRateLimiter:
    """In-memory sliding-window per-user rate limiter."""

    def __init__(
        self,
        max_requests: int = DEFAULT_RATE_LIMIT_PER_MINUTE,
        window_seconds: int = DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock or time.monotonic
        self._buckets: dict[UUID, deque[float]] = defaultdict(deque)

    def check(self, user_id: UUID) -> None:
        now = self._clock()
        cutoff = now - self._window_seconds
        bucket = self._buckets[user_id]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self._max_requests:
            raise AppError(
                429,
                ErrorCode.RATE_LIMIT_EXCEEDED,
                "Too many requests. Please wait a minute and try again.",
            )
        bucket.append(now)

    def reset(self) -> None:
        self._buckets.clear()
