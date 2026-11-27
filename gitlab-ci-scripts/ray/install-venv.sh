#!/usr/bin/env bash
# One-time venv on Ray hosts. Default: RPY2_CFFI_MODE=ABI (no system R).
# Full R: INSTALL_R=1 bash gitlab-ci-scripts/ray/install-venv.sh
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "${REPO_ROOT}"

if [ "${INSTALL_R:-0}" = "1" ]; then
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends \
    r-base r-base-dev libffi-dev libtirpc-dev build-essential
  python3 -m venv venv
  ./venv/bin/pip install -U pip
  ./venv/bin/pip install -r requirements.txt
else
  python3 -m venv venv
  ./venv/bin/pip install -U pip
  RPY2_CFFI_MODE=ABI ./venv/bin/pip install -r requirements.txt
fi

./venv/bin/ray --version
