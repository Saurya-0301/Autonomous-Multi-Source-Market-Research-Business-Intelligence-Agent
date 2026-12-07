"""Execution budgets and rate-limiting primitives to prevent runaway loops."""

import time
from collections import defaultdict, deque
from threading import Lock

from pydantic import BaseModel, Field


class ResearchBudget(BaseModel):
    """Hard bounds enforced across every autonomous research session."""

    max_iterations: int = Field(default=4, ge=1, le=20)
    max_tasks: int = Field(default=15, ge=1, le=100)
    max_retries_per_task: int = Field(default=2, ge=1, le=10)
    max_duration_seconds: int = Field(default=300, ge=10, le=3600)
    max_tokens: int = Field(default=100_000, ge=1_000, le=5_000_000)

    def has_remaining_capacity(self, *, iterations_used: int, tasks_created: int, elapsed_seconds: float, tokens_used: int) -> bool:
        """Return True only when all budget dimensions remain within limits."""
        return (
            iterations_used < self.max_iterations
            and tasks_created < self.max_tasks
            and elapsed_seconds < self.max_duration_seconds
            and tokens_used < self.max_tokens
        )


class RateLimitPolicy(BaseModel):
    """Configurable request throttling policy."""

    requests_per_minute: int = Field(default=120, ge=1, le=10_000)
    window_seconds: int = Field(default=60, ge=1, le=3600)


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter for local/MVP use."""

    def __init__(self, policy: RateLimitPolicy | None = None) -> None:
        self.policy = policy or RateLimitPolicy()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, client_key: str, now: float | None = None) -> bool:
        """Record a request timestamp if under limit; return False when throttled."""
        current = now if now is not None else time.monotonic()
        cutoff = current - self.policy.window_seconds
        with self._lock:
            bucket = self._buckets[client_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.policy.requests_per_minute:
                return False
            bucket.append(current)
            return True

