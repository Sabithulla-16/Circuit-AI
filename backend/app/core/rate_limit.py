from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, status

_LOCK = threading.Lock()
_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)


def enforce_rate_limit(scope: str, user_id: str, limit: int, window_seconds: int = 60) -> None:
    """
    Lightweight per-user sliding-window rate limiter.
    Raises HTTP 429 with Retry-After when limit is exceeded.
    """
    key = f"{scope}:{user_id}"
    now = time.monotonic()
    cutoff = now - window_seconds
    with _LOCK:
        dq = _BUCKETS[key]
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= limit:
            retry_after = max(1, int(window_seconds - (now - dq[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {scope}. Try again in {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )
        dq.append(now)
