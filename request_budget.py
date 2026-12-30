"""Shared monotonic request budget and cooperative cancellation."""
from __future__ import annotations

import math
import time
from contextlib import contextmanager
from typing import Callable


class RequestCancelled(Exception):
    """The owner requested cooperative cancellation."""


class RequestDeadlineExceeded(TimeoutError):
    """The shared request time budget has expired."""


class RequestBudget:
    """Track one request deadline without depending on Qt or Playwright."""

    def __init__(self, seconds: float, interrupted: Callable[[], bool], *, clock: Callable[[], float] = time.monotonic):
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("Request budget must be positive and finite")
        self._clock = clock
        self._interrupted = interrupted
        self._deadline = clock() + seconds
        # Manual verification may suspend the ordinary budget once.
        self._manual_verification_used = False

    def checkpoint(self) -> None:
        """Stop before further work when cancelled or out of time."""
        if self._interrupted():
            raise RequestCancelled("Request cancelled")
        if self._clock() >= self._deadline:
            raise RequestDeadlineExceeded("Request deadline exceeded")

    @contextmanager
    def manual_verification(self):
        """Provide one bounded manual verification window.

        Suspend only the ordinary deadline during this explicit phase.
        Share the cancellation callback and monotonic clock.
        Restore the remaining ordinary budget even on failure.
        """
        remaining = self.remaining_seconds()

        if self._manual_verification_used:
            raise RuntimeError("Manual verification already used")

        self._manual_verification_used = True

        # Switch the deadline on the shared object so existing browser
        # callbacks observe the same bounded manual verification window.
        self._deadline = self._clock() + 300

        try:
            yield self
            self.checkpoint()
        finally:
            # Time spent on manual verification must not consume
            # or replenish the remaining ordinary request budget.
            self._deadline = self._clock() + remaining

    def remaining_seconds(self) -> float:
        """Return the remaining positive time or raise a terminal exception."""
        self.checkpoint()
        remaining = self._deadline - self._clock()
        if remaining <= 0:
            raise RequestDeadlineExceeded("Request deadline exceeded")
        return remaining

    def timeout_ms(self, maximum_ms: int) -> int:
        """Cap an operation timeout without ever returning zero."""
        if isinstance(maximum_ms, bool) or not isinstance(maximum_ms, int) or maximum_ms <= 0:
            raise ValueError("Operation timeout must be a positive integer")
        remaining_ms = math.floor(self.remaining_seconds() * 1000)
        if remaining_ms < 1:
            raise RequestDeadlineExceeded("Insufficient remaining request time")
        return min(maximum_ms, remaining_ms)

    def wait_ms(self, duration_ms: int, waiter: Callable[[int], None], *, quantum_ms: int = 100) -> None:
        """Wait cooperatively while preserving the original request deadline."""
        if isinstance(duration_ms, bool) or not isinstance(duration_ms, int) or duration_ms < 0:
            raise ValueError("Wait duration must be a non-negative integer")
        if isinstance(quantum_ms, bool) or not isinstance(quantum_ms, int) or quantum_ms <= 0:
            raise ValueError("Wait quantum must be a positive integer")
        self.checkpoint()
        remaining = duration_ms
        while remaining > 0:
            step = self.timeout_ms(min(remaining, quantum_ms))
            waiter(step)
            self.checkpoint()
            remaining -= step
