"""Redis reachability check before the app serves traffic."""

import asyncio
import os
from urllib.parse import urlparse, urlunparse

from redis import Redis
from redis.exceptions import RedisError


def resolve_redis_url() -> str:
    """Broker URL aligned with `rq worker`: RQ_REDIS_URL (--url), else REDIS_URL, else host/port/db."""
    for key in ("RQ_REDIS_URL", "REDIS_URL"):
        raw = os.getenv(key)
        if raw is not None and raw.strip() != "":
            return raw.strip().strip('"').strip("'")

    host = os.getenv("REDIS_HOST", "localhost")
    port = os.getenv("REDIS_PORT", "6379")
    db = os.getenv("REDIS_DB", "0")
    return f"redis://{host}:{port}/{db}"


def _redacted_redis_url(url: str) -> str:
    try:
        p = urlparse(url)
        if not p.password:
            return url
        userinfo = f"{p.username}:***" if p.username else "***"
        host = p.hostname or ""
        port = f":{p.port}" if p.port else ""
        netloc = f"{userinfo}@{host}{port}"
        return urlunparse((p.scheme, netloc, p.path, p.params, p.query, p.fragment))
    except Exception:
        return "<redis url>"


def _ping_redis(url: str, connect_timeout: float = 2.0) -> tuple[bool, str]:
    try:
        client = Redis.from_url(
            url,
            socket_connect_timeout=connect_timeout,
            socket_timeout=connect_timeout,
        )
        client.ping()
        return True, ""
    except (RedisError, OSError) as e:
        return False, str(e)


def _redis_startup_error(url: str, reason: str) -> RuntimeError:
    display = _redacted_redis_url(url)
    msg = "\n".join(
        [
            "Redis connection check failed.",
            f"  URL tested (credentials redacted): {display}",
            f"  ({reason})",
            "",
            "  Set REDIS_URL or RQ_REDIS_URL in .env to match your RQ broker.",
            "  Start Redis (e.g. Docker) on that host:port, or change the URL.",
            "  Example: RQ_REDIS_URL=redis://localhost:6379/0",
        ]
    )
    return RuntimeError(msg)


async def check_redis_connection() -> None:
    """Resolve Redis URL from env, ping in a thread; raise if unreachable."""
    url = resolve_redis_url()
    ok, err = await asyncio.to_thread(_ping_redis, url)
    if not ok:
        raise _redis_startup_error(url, err or "connection failed")
