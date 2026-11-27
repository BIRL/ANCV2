"""Clear ghost RQ worker registrations left after unclean shutdown."""

from __future__ import annotations

import argparse
import logging
import os
import socket
import sys
import time

from redis import Redis
from redis.exceptions import BusyLoadingError
from rq import Worker

from utilities.redis_startup_check import resolve_redis_url
from utilities.task_queue_service import _redis_connection_kwargs

logger = logging.getLogger(__name__)


def _as_text(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # Process exists but belongs to another user.
        return True
    return True


def _wait_for_redis_ready(connection: Redis, *, max_retries: int = 30, delay_seconds: float = 2.0) -> None:
    """Wait until Redis finishes loading its dataset (e.g. after host reboot)."""
    for attempt in range(max_retries):
        try:
            connection.ping()
            return
        except BusyLoadingError:
            if attempt == max_retries - 1:
                raise
            logger.info(
                "Redis is loading dataset; retry %s/%s in %ss",
                attempt + 1,
                max_retries,
                delay_seconds,
            )
            time.sleep(delay_seconds)


def clear_stale_worker_registration(
    worker_name: str,
    *,
    redis_url: str | None = None,
) -> bool:
    """
    Remove a ghost worker key when the registered process is no longer alive.

    RQ refuses to start if ``rq:worker:<name>`` exists without a ``death`` field
    (``ValueError: There exists an active worker named ... already``). That
    happens when Docker or the debugger kills the worker without ``register_death()``.
    """
    url = redis_url or resolve_redis_url()
    connection = Redis.from_url(url, **_redis_connection_kwargs())
    _wait_for_redis_ready(connection)
    key = f"{Worker.redis_worker_namespace_prefix}{worker_name}"

    if not connection.exists(key):
        return False
    if connection.hexists(key, "death"):
        return False

    registered_hostname = _as_text(connection.hget(key, "hostname"))
    registered_pid = _as_text(connection.hget(key, "pid"))
    current_hostname = socket.gethostname()

    stale = False
    if registered_hostname and registered_hostname != current_hostname:
        stale = True
        reason = f"hostname mismatch ({registered_hostname!r} != {current_hostname!r})"
    elif registered_pid:
        try:
            pid = int(registered_pid)
        except ValueError:
            stale = True
            reason = f"invalid pid {registered_pid!r}"
        else:
            if not _pid_is_alive(pid):
                stale = True
                reason = f"pid {pid} is not running"
    else:
        stale = True
        reason = "missing pid in worker registration"

    if not stale:
        logger.info(
            "Keeping active RQ worker registration for %r (pid=%s, hostname=%s)",
            worker_name,
            registered_pid,
            registered_hostname,
        )
        return False

    logger.warning(
        "Removing stale RQ worker registration for %r (%s)",
        worker_name,
        reason,
    )
    worker = Worker.find_by_key(key, connection=connection)
    if worker is not None:
        worker.register_death()
    else:
        connection.delete(key)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Remove ghost RQ worker registration before starting a worker.",
    )
    parser.add_argument(
        "--name",
        default=os.getenv("RQ_WORKER_NAME", "network_construction_worker"),
        help="RQ worker name (default: RQ_WORKER_NAME or network_construction_worker)",
    )
    parser.add_argument(
        "--url",
        default=None,
        help="Redis URL (default: resolve_redis_url())",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    cleared = clear_stale_worker_registration(args.name, redis_url=args.url)
    if cleared:
        logger.info("Stale registration cleared for %r", args.name)
    else:
        logger.info("No stale registration to clear for %r", args.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
