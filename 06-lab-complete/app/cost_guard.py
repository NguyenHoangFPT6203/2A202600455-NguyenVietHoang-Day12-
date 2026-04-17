from __future__ import annotations

from datetime import datetime, timezone

import redis
from fastapi import HTTPException

from app.config import settings

_fallback_monthly_spend: dict[str, float] = {}


def _redis() -> redis.Redis:
    return redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


def month_key(now: datetime | None = None) -> str:
    dt = now or datetime.now(timezone.utc)
    return dt.strftime("%Y-%m")


def check_and_record_budget(user_id: str, estimated_cost_usd: float) -> None:
    """
    Enforce per-user monthly budget stored in Redis.
    Raises 402 when budget exceeded.
    """
    if estimated_cost_usd <= 0:
        return

    key = f"budget:{user_id}:{month_key()}"
    r = _redis()
    try:
        current_raw = r.get(key)
        current = float(current_raw) if current_raw is not None else 0.0
        if current + estimated_cost_usd > float(settings.monthly_budget_usd):
            raise HTTPException(
                status_code=402,
                detail=f"Monthly budget exceeded (${settings.monthly_budget_usd}/month).",
            )
        r.incrbyfloat(key, float(estimated_cost_usd))
        r.expire(key, 40 * 24 * 3600)  # keep across month boundary comfortably
    except redis.RedisError:
        # Fallback for temporary Redis outages.
        current = float(_fallback_monthly_spend.get(key, 0.0))
        if current + estimated_cost_usd > float(settings.monthly_budget_usd):
            raise HTTPException(
                status_code=402,
                detail=f"Monthly budget exceeded (${settings.monthly_budget_usd}/month).",
            )
        _fallback_monthly_spend[key] = current + float(estimated_cost_usd)

