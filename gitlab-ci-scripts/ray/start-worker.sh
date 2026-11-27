#!/usr/bin/env bash
# Join Ray cluster as worker. Used by GitLab job deploy_ray_worker and systemd anc-ray-worker.
set -euo pipefail

: "${DEPLOY_DIR:?DEPLOY_DIR is required}"
: "${RAY_HEAD_IP:?RAY_HEAD_IP is required (head LAN IP, e.g. 10.115.78.115)}"

RAY_GCS_PORT="${RAY_GCS_PORT:-6381}"
RAY_WORKER_IP="${RAY_WORKER_IP:-$(hostname -I | awk '{print $1}')}"

cd "${DEPLOY_DIR}"
# shellcheck source=/dev/null
source "${DEPLOY_DIR}/venv/bin/activate"
# shellcheck source=raise-ulimits.sh
source "$(dirname "$0")/raise-ulimits.sh"

if command -v nc >/dev/null 2>&1; then
  echo "Waiting for head ${RAY_HEAD_IP}:${RAY_GCS_PORT}..."
  for _ in $(seq 1 90); do
    nc -z "${RAY_HEAD_IP}" "${RAY_GCS_PORT}" 2>/dev/null && break
    sleep 2
  done
  nc -z "${RAY_HEAD_IP}" "${RAY_GCS_PORT}" || {
    echo "ERROR: head not reachable at ${RAY_HEAD_IP}:${RAY_GCS_PORT}"
    exit 1
  }
fi

ray stop || true
rm -rf /tmp/ray/*

exec ray start \
  --address="${RAY_HEAD_IP}:${RAY_GCS_PORT}" \
  --node-ip-address="${RAY_WORKER_IP}" \
  --disable-usage-stats
