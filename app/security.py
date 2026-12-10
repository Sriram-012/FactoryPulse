import hmac
import time
from collections import defaultdict, deque

from fastapi import Depends, Header, HTTPException, Request

from app import config


def require_admin(x_api_key: str = Header(default="", description="Admin API key")):
    if not config.ADMIN_API_KEY or not hmac.compare_digest(x_api_key, config.ADMIN_API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class RateLimiter:
    """Allow `limit` calls per `window` seconds per client IP (in memory)."""

    def __init__(self):
        self.hits = defaultdict(deque)

    def check(self, key: str, limit: int, window: int, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        q = self.hits[key]
        while q and q[0] <= now - window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


limiter = RateLimiter()


def demo_rate_limit(request: Request):
    ip = request.client.host if request.client else "unknown"
    if not limiter.check(ip, config.DEMO_RATE_LIMIT, config.DEMO_RATE_WINDOW):
        raise HTTPException(status_code=429, detail="Too many demo actions, try again shortly")
