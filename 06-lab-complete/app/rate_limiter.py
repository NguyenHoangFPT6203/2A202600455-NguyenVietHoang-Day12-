import time
from collections import defaultdict, deque
from typing import Optional

import redis
from fastapi import HTTPException

from app.config import settings

_fallback_windows: dict[str, deque] = defaultdict(deque)


def _redis() -> redis.Redis:
    return redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


def check_rate_limit(user_id: str, *, limit_per_minute: Optional[int] = None) -> None:
    """
    Fixed-window counter with 60s TTL in Redis.
    Enough for this lab and works correctly across multiple instances.
    """
    limit = int(limit_per_minute or settings.rate_limit_per_minute)
    now = int(time.time())
    window = now // 60
    key = f"rl:{user_id}:{window}"

    r = _redis()
    try:
        pipe = r.pipeline()
        pipe.incr(key, 1)
        pipe.expire(key, 70)
        count, _ = pipe.execute()
    except redis.RedisError:
        # Fallback for environments where Redis is temporarily unavailable.
        win = _fallback_windows[user_id]
        while win and win[0] < now - 60:
            win.popleft()
        win.append(now)
        count = len(win)

    if int(count) > limit:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {limit} req/min",
            headers={"Retry-After": "60"},
        )

