"""Token bucket rate limiter for API calls."""

import asyncio
import time


class RateLimiter:
    """Async token bucket rate limiter."""

    def __init__(self, requests_per_minute: int = 50):
        self.requests_per_minute = requests_per_minute
        self.tokens = requests_per_minute
        self.max_tokens = requests_per_minute
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Acquire a token, waiting if necessary."""
        async with self._lock:
            await self._refill()

            while self.tokens < 1:
                # Calculate wait time for next token
                wait_time = 60.0 / self.requests_per_minute
                await asyncio.sleep(wait_time)
                await self._refill()

            self.tokens -= 1

    async def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_refill

        # Calculate tokens to add based on elapsed time
        tokens_to_add = elapsed * (self.requests_per_minute / 60.0)
        self.tokens = min(self.max_tokens, self.tokens + tokens_to_add)
        self.last_refill = now

    def reset(self) -> None:
        """Reset the rate limiter."""
        self.tokens = self.max_tokens
        self.last_refill = time.monotonic()
