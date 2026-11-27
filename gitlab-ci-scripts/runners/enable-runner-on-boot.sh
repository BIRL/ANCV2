#!/usr/bin/env bash
# Run once per machine after gitlab-runner register (root).
# Ensures the runner survives reboot and backs up config.toml.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Run with sudo: sudo bash $0"
  exit 1
fi

if ! command -v gitlab-runner >/dev/null 2>&1; then
  echo "ERROR: gitlab-runner not installed"
  exit 1
fi

if ! gitlab-runner list 2>&1 | grep -q 'Executor='; then
  echo "ERROR: No [[runners]] in /etc/gitlab-runner/config.toml"
  echo "Register first — see gitlab-ci-scripts/runners/RUNNER_SETUP.md"
  exit 1
fi

cp -a /etc/gitlab-runner/config.toml "/etc/gitlab-runner/config.toml.bak.$(date +%Y%m%d)"
systemctl enable gitlab-runner
systemctl restart gitlab-runner
sleep 2
systemctl is-active gitlab-runner
gitlab-runner verify
echo "OK — runner enabled on boot. Refresh GitLab → Settings → CI/CD → Runners."
