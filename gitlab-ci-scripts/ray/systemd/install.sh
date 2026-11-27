#!/usr/bin/env bash
# Enable Ray on boot. Run on head: sudo bash gitlab-ci-scripts/ray/systemd/install.sh head
# Run on worker: sudo bash gitlab-ci-scripts/ray/systemd/install.sh worker
set -euo pipefail

ROLE="${1:?Usage: $0 head|worker}"
REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
UNIT_DIR="$(cd "$(dirname "$0")" && pwd)"

chmod +x "${REPO_ROOT}/gitlab-ci-scripts/ray/"*.sh
sudo mkdir -p /etc/anc-ray

install_unit() {
  sed "s|/home/umer_sultan/repos/anc-pipeline-fastapi|${REPO_ROOT}|g" \
    "${UNIT_DIR}/$1" | sudo tee "/etc/systemd/system/$2" >/dev/null
}

case "${ROLE}" in
  head)
    [ -f /etc/anc-ray/head.env ] || sudo cp "${UNIT_DIR}/head.env.example" /etc/anc-ray/head.env
    install_unit anc-ray-head.service anc-ray-head.service
    ;;
  worker)
    [ -f /etc/anc-ray/worker.env ] || sudo cp "${UNIT_DIR}/worker.env.example" /etc/anc-ray/worker.env
    install_unit anc-ray-worker.service anc-ray-worker.service
    ;;
  *) echo "Use head or worker"; exit 1 ;;
esac

sudo systemctl daemon-reload
sudo systemctl enable "anc-ray-${ROLE}.service"
echo "Enabled anc-ray-${ROLE}.service — edit /etc/anc-ray/${ROLE}.env then: sudo systemctl start anc-ray-${ROLE}"
