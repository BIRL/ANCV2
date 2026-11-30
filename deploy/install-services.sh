#!/usr/bin/env bash
# Install (or update) the ANC systemd services on the GPU server.
# Run once on the server, and again after you edit deploy.conf or a file in deploy/systemd/:
#   cd <ANC_DIR> && sudo bash deploy/install-services.sh
# It enables the services for boot but does not start them.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ $EUID -eq 0 ]] || { echo "Run this with sudo."; exit 1; }
# shellcheck source=deploy.conf
source "$HERE/deploy.conf"

SERVICES=(anc-ray-head anc-rq-worker anc-api anc-frontend anc-rq-dash)
SYSTEMCTL="$(command -v systemctl)"

# Replace every @KEY@ in a unit file with KEY's value from deploy.conf.
render() {
  local file="$1" out key value
  out="$(cat "$file")"
  while IFS='=' read -r key value; do
    [[ -z "$key" || "$key" == \#* ]] && continue
    out="${out//@${key}@/${value}}"
  done < "$HERE/deploy.conf"
  if grep -q '@[A-Z_]*@' <<<"$out"; then
    echo "Unfilled placeholder in $file:" >&2
    grep -o '@[A-Z_]*@' <<<"$out" | sort -u >&2
    exit 1
  fi
  printf '%s\n' "$out"
}

for s in "${SERVICES[@]}"; do
  render "$HERE/systemd/$s.service" > "/etc/systemd/system/$s.service"
  echo "Installed /etc/systemd/system/$s.service"
done

# Let the deploy, which runs as $SERVICE_USER without a password prompt,
# start, stop and restart these five services and nothing else.
tmp="$(mktemp)"
{
  echo "# Written by deploy/install-services.sh."
  echo "# Lets $SERVICE_USER manage the ANC services without a password, for the GitHub deploy."
  for s in "${SERVICES[@]}"; do
    for action in start stop restart; do
      echo "$SERVICE_USER ALL=(root) NOPASSWD: $SYSTEMCTL $action $s"
    done
  done
} > "$tmp"
visudo -cf "$tmp" >/dev/null
install -m 0440 "$tmp" /etc/sudoers.d/anc-deploy
rm -f "$tmp"
echo "Installed /etc/sudoers.d/anc-deploy"

systemctl daemon-reload
for s in "${SERVICES[@]}"; do systemctl enable "$s.service" >/dev/null; done
echo "Enabled for boot: ${SERVICES[*]}"
echo "Nothing was started. The first deploy (or 'sudo systemctl start <name>') starts them."
