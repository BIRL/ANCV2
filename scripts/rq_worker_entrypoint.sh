#!/usr/bin/env bash
# Wait for Redis, clear ghost worker keys, then exec the RQ worker command.
set -euo pipefail

cd /app

echo "Waiting for Redis to accept connections..."
python - <<'PY'
import os
import sys
import time

import redis

url = os.environ.get("REDIS_URL") or os.environ.get("RQ_REDIS_URL") or "redis://redis:6379/0"
deadline = int(os.environ.get("REDIS_WAIT_SECONDS", "120"))
interval = float(os.environ.get("REDIS_WAIT_INTERVAL", "2"))

for elapsed in range(0, deadline, int(interval)):
    try:
        client = redis.from_url(url, socket_connect_timeout=5)
        client.ping()
        print("Redis is ready", flush=True)
        sys.exit(0)
    except redis.exceptions.BusyLoadingError:
        print("Redis is loading dataset into memory, waiting...", flush=True)
    except Exception as exc:
        print(f"Redis not ready: {exc}", flush=True)
    time.sleep(interval)

print(f"ERROR: Redis not ready after {deadline}s", flush=True)
sys.exit(1)
PY

python -m utilities.rq_worker_cleanup --name "${RQ_WORKER_NAME:-network_construction_worker}"
exec "$@"
