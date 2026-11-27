#!/usr/bin/env bash
# Start Ray head. Used by GitLab job deploy_ray_head and systemd anc-ray-head.
set -euo pipefail

: "${DEPLOY_DIR:?DEPLOY_DIR is required}"
RAY_GCS_PORT="${RAY_GCS_PORT:-6381}"

if [ -z "${RAY_HEAD_IP:-}" ]; then
  RAY_HEAD_IP="$(hostname -I | awk '{print $1}')"
  echo "RAY_HEAD_IP not set; using ${RAY_HEAD_IP}"
fi

cd "${DEPLOY_DIR}"
# shellcheck source=/dev/null
source "${DEPLOY_DIR}/venv/bin/activate"
# shellcheck source=raise-ulimits.sh
source "$(dirname "$0")/raise-ulimits.sh"

ray stop || true
rm -rf /tmp/ray/*

exec ray start --head \
  --port="${RAY_GCS_PORT}" \
  --node-ip-address="${RAY_HEAD_IP}" \
  --dashboard-host=0.0.0.0 \
  --disable-usage-stats
