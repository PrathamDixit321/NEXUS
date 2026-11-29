"""Small, dependency-free per-process sliding-window request limiter."""

from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


class SlidingWindowRateLimiter:
    """Track recent request timestamps safely for one API process."""

    def __init__(self) -> None:
        self._entries: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def consume(self, key: str, limit: int, window_seconds: int = 60) -> int | None:
        """Record a request, returning retry seconds when the window is full."""
        now = monotonic()
        with self._lock:
            entries = self._entries[key]
            while entries and now - entries[0] >= window_seconds:
                entries.popleft()
            if len(entries) >= limit:
                return max(1, int(window_seconds - (now - entries[0])) + 1)
            entries.append(now)
            return None

    def reset(self) -> None:
        """Clear rate-limit state; used by focused tests."""
        with self._lock:
            self._entries.clear()


rate_limiter = SlidingWindowRateLimiter()


def rate_limit(scope: str):
    """Build a FastAPI dependency for a configured sensitive endpoint scope."""
    async def enforce(request: Request) -> None:
        settings = get_settings()
        if not settings.rate_limit_enabled:
            return
        limit = {
            "login": settings.rate_limit_login_per_minute,
            "upload": settings.rate_limit_upload_per_minute,
            "chat": settings.rate_limit_chat_per_minute,
        }[scope]
        client_address = request.client.host if request.client else "unknown"
        retry_after = rate_limiter.consume(f"{scope}:{client_address}", limit)
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    return enforce
