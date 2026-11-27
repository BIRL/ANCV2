#!/usr/bin/env bash
# Deploy ANC-Main stack (FastAPI, Redis, RQ worker, Nuxt).
# Used by GitLab job deploy_anc_main.
set -euo pipefail

DEPLOY_DIR="${DEPLOY_DIR:?DEPLOY_DIR must be set}"
RQ_WORKER_NAME="${RQ_WORKER_NAME:-network_construction_worker}"
RQ_WORKER_STOP_TIMEOUT="${RQ_WORKER_STOP_TIMEOUT:-90}"
HEALTH_RETRIES="${HEALTH_RETRIES:-10}"
HEALTH_SLEEP="${HEALTH_SLEEP:-6}"
RQ_WORKER_WAIT_RETRIES="${RQ_WORKER_WAIT_RETRIES:-15}"
RQ_WORKER_WAIT_SLEEP="${RQ_WORKER_WAIT_SLEEP:-4}"

cd "${DEPLOY_DIR}"

echo "Stopping RQ worker gracefully (${RQ_WORKER_STOP_TIMEOUT}s)..."
docker compose stop -t "${RQ_WORKER_STOP_TIMEOUT}" rq-worker 2>/dev/null || true

echo "Clearing ghost RQ worker registration (if any)..."
docker compose run --rm --no-deps --entrypoint python rq-worker \
  -m utilities.rq_worker_cleanup \
  --name "${RQ_WORKER_NAME}" \
  || true

echo "Building and starting stack..."
docker compose up -d --build --remove-orphans

echo "Service status:"
docker compose ps

echo "Waiting for RQ worker container..."
for i in $(seq 1 "${RQ_WORKER_WAIT_RETRIES}"); do
  status="$(docker inspect -f '{{.State.Status}}' ANC-RQ-Worker 2>/dev/null || echo missing)"
  restarting="$(docker inspect -f '{{.State.Restarting}}' ANC-RQ-Worker 2>/dev/null || echo true)"
  if [ "${status}" = "running" ] && [ "${restarting}" = "false" ]; then
    echo "RQ worker container is running"
    break
  fi
  if [ "${i}" -eq "${RQ_WORKER_WAIT_RETRIES}" ]; then
    echo "ERROR: RQ worker failed to reach a stable running state (status=${status}, restarting=${restarting})"
    docker compose logs --tail=120 rq-worker || true
    exit 1
  fi
  sleep "${RQ_WORKER_WAIT_SLEEP}"
done

restart_count="$(docker inspect -f '{{.RestartCount}}' ANC-RQ-Worker 2>/dev/null || echo 0)"
if [ "${restart_count}" -gt 0 ]; then
  echo "WARNING: ANC-RQ-Worker RestartCount=${restart_count} — check logs if jobs stall"
fi

echo "Waiting for API health..."
for i in $(seq 1 "${HEALTH_RETRIES}"); do
  if curl -fsS http://localhost:8000/health >/dev/null; then
    echo "API OK"
    exit 0
  fi
  if [ "${i}" -eq "${HEALTH_RETRIES}" ]; then
    echo "ERROR: API health check failed after ${HEALTH_RETRIES} attempts"
    docker compose logs --tail=120 app || true
    docker compose logs --tail=120 rq-worker || true
    exit 1
  fi
  sleep "${HEALTH_SLEEP}"
done
