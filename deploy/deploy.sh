#!/usr/bin/env bash
# Deploy a checked-out copy of the repo to the GPU server.
#   GitHub Actions runs:  bash deploy/deploy.sh "$GITHUB_WORKSPACE"
#   By hand:              bash deploy/deploy.sh /path/to/checkout
#   Preview only:         DRY_RUN=1 bash deploy/deploy.sh /path/to/checkout
#
# Order: checks -> stop worker (waits for a running job) -> copy code -> Python deps
#        -> frontend build -> restart services -> smoke test.
set -euo pipefail

SRC="$(cd "${1:?usage: deploy.sh <checkout-dir>}" && pwd)"
# shellcheck source=deploy.conf
source "$SRC/deploy/deploy.conf"
PY="$PY_ENV/bin/python"
STATE="$ANC_DIR/.deploy"

log() { echo "[deploy $(date +%H:%M:%S)] $*"; }
die() { echo "[deploy] ERROR: $*" >&2; exit 1; }
worker_stopped=0
on_exit() {
  local code=$?
  if [[ $code -ne 0 && $worker_stopped == 1 ]]; then
    echo "[deploy] The deploy failed while the RQ worker was stopped. Queued jobs are safe; they wait in Redis." >&2
    echo "[deploy] Fix the problem and rerun the deploy. To resume jobs on the current code: sudo systemctl start anc-rq-worker" >&2
  fi
}
trap on_exit EXIT
svc() { sudo -n systemctl "$1" "$2"; }

# Files the deploy must never overwrite or delete on the server.
RSYNC_EXCLUDES=(
  --exclude=/.git/ --exclude=/.github/
  --exclude=/.env --exclude=/frontend/.env
  --exclude=/frontend/node_modules/ --exclude=/frontend/.output/ --exclude=/frontend/.nuxt/
  --exclude=/volumes/ --exclude=/.deploy/
  --exclude=__pycache__/ --exclude='*.pyc'
)

# ---------------------------------------------------------------- 1. checks
log "Checking the server before changing anything"
[[ -d "$ANC_DIR" ]]        || die "$ANC_DIR does not exist. Do the one-time setup in deploy/README.md."
[[ -f "$ANC_DIR/.env" ]]   || die "$ANC_DIR/.env is missing. Copy your .env there (it is never deployed from git)."
[[ -x "$PY" ]]             || die "Python env not found at $PY_ENV."
[[ -x "$NODE_BIN/node" ]]  || die "Node not found at $NODE_BIN."
command -v rsync >/dev/null || die "rsync is not installed on the server."
sudo -n -l systemctl stop anc-rq-worker >/dev/null 2>&1 \
  || die "No passwordless sudo for the ANC services. Run: sudo bash deploy/install-services.sh"

if [[ "${DRY_RUN:-0}" == 1 ]]; then
  log "Dry run. These files in $ANC_DIR would change (nothing is touched):"
  rsync -a --delete --dry-run --itemize-changes "${RSYNC_EXCLUDES[@]}" "$SRC/" "$ANC_DIR/"
  exit 0
fi

# Frontend settings: only the public values, taken from the server's .env.
# Refuses to continue if the "anon" key is really a secret/service key.
FRONTEND_ENV="$(ALLOW_NON_ANON_FRONTEND_KEY="${ALLOW_NON_ANON_FRONTEND_KEY:-0}" "$PY" - "$ANC_DIR/.env" <<'PY'
import base64, json, os, sys
from dotenv import dotenv_values

env = dotenv_values(sys.argv[1])
url = env.get("SUPABASE_URL") or ""
allow_any_key = os.environ.get("ALLOW_NON_ANON_FRONTEND_KEY") == "1"
anon = env.get("SUPABASE_ANON_KEY") or ""
if not anon and allow_any_key:
    # No separate anon key: fall back to the key the backend uses.
    anon = env.get("SUPABASE_KEY") or ""
api = env.get("NUXT_PUBLIC_API_HOST") or ""
missing = [k for k, v in (("SUPABASE_URL", url), ("SUPABASE_ANON_KEY", anon), ("NUXT_PUBLIC_API_HOST", api)) if not v]
if missing:
    sys.exit("Missing in .env: " + ", ".join(missing))

def key_role(key):
    if key.startswith("sb_secret_"):
        return "secret"
    if key.startswith("sb_publishable_"):
        return "anon"
    try:
        part = key.split(".")[1]
        part += "=" * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part)).get("role", "unknown")
    except Exception:
        return "unknown"

role = key_role(anon)
if role != "anon":
    if not allow_any_key:
        sys.exit(f"SUPABASE_ANON_KEY has role '{role}', not 'anon'. Refusing to build it into the public frontend. "
                 "To accept this risk, set ALLOW_NON_ANON_FRONTEND_KEY=1 in deploy/deploy.conf.")
    print(f"WARNING: building a Supabase key with role '{role}' into the public frontend "
          "(ALLOW_NON_ANON_FRONTEND_KEY=1). Every browser that opens the site can read it.", file=sys.stderr)
if "localhost" in api or "127.0.0.1" in api:
    print(f"WARNING: NUXT_PUBLIC_API_HOST={api} only works for a browser on the server itself.", file=sys.stderr)

out = {"SUPABASE_URL": url, "SUPABASE_KEY": anon,
       "NUXT_PUBLIC_SUPABASE_URL": url, "NUXT_PUBLIC_SUPABASE_KEY": anon,
       "NUXT_PUBLIC_API_HOST": api}
# Every other NUXT_PUBLIC_* setting in .env (feature flags and the like) goes to the frontend too.
# These are public by design: Nuxt builds them into the browser code.
for k, v in env.items():
    if k.startswith("NUXT_PUBLIC_") and k not in out and v is not None:
        out[k] = v
for k, v in out.items():
    print(f"{k}={v}")
PY
)" || die "Frontend settings in .env are not valid (see message above)."

# ---------------------------------------------------------------- 2. what changed
mkdir -p "$STATE"
deps_changed=0
cmp -s "$SRC/requirements-gpu.txt" "$ANC_DIR/requirements-gpu.txt" || deps_changed=1

if fe_tree="$(git -C "$SRC" rev-parse HEAD:frontend 2>/dev/null)"; then :; else
  fe_tree="$(cd "$SRC/frontend" && find . \( -path ./node_modules -o -path ./.output -o -path ./.nuxt \) -prune \
             -o -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)"
fi
fe_hash="$(printf '%s\n%s\n' "$fe_tree" "$FRONTEND_ENV" | sha256sum | cut -d' ' -f1)"
frontend_changed=1
if [[ -f "$STATE/frontend.hash" && -d "$ANC_DIR/frontend/.output" && "$(cat "$STATE/frontend.hash")" == "$fe_hash" ]]; then
  frontend_changed=0
fi
log "Python requirements changed: $([[ $deps_changed == 1 ]] && echo yes || echo no)"
log "Frontend changed:            $([[ $frontend_changed == 1 ]] && echo yes || echo no)"

# ---------------------------------------------------------------- 3. stop the worker
log "Stopping the RQ worker. If a job is running, this waits for it to finish (up to $WORKER_STOP_TIMEOUT)."
worker_stopped=1
svc stop anc-rq-worker
log "RQ worker stopped. New jobs from the UI now wait in the queue."

# ---------------------------------------------------------------- 4. copy the code
log "Copying code to $ANC_DIR"
rsync -a --delete "${RSYNC_EXCLUDES[@]}" "$SRC/" "$ANC_DIR/"

# ---------------------------------------------------------------- 5. Python packages
if [[ $deps_changed == 1 ]]; then
  log "Installing changed Python requirements (torch is not touched)"
  RPY2_CFFI_MODE=ABI "$PY" -m pip install --no-deps -r "$ANC_DIR/requirements-gpu.txt"
fi
"$PY" -c "import sys, torch; v = torch.__version__; sys.exit(0 if v.endswith('+cu126') else f'torch is {v}, the V100 needs the +cu126 build')"
pip_out="$("$PY" -m pip check 2>&1 || true)"
unexpected="$(grep -viE '^pysb |^No broken requirements' <<<"$pip_out" || true)"
[[ -z "$unexpected" ]] || die "Unexpected dependency problems:
$unexpected"

# ---------------------------------------------------------------- 6. frontend
umask 077
printf '%s\n' "$FRONTEND_ENV" > "$ANC_DIR/frontend/.env"
umask 022
if [[ $frontend_changed == 1 ]]; then
  log "Building the frontend (a few minutes)"
  (
    export PATH="$NODE_BIN:$PATH"
    cd "$ANC_DIR/frontend"
    set -a; source ./.env; set +a
    npm ci --no-audit --no-fund
    npm run build
  )
  echo "$fe_hash" > "$STATE/frontend.hash"
fi

# ---------------------------------------------------------------- 7. restart in order
log "Restarting Ray"
svc restart anc-ray-head
for _ in $(seq 40); do
  "$PY_ENV/bin/ray" status >/dev/null 2>&1 && break
  sleep 3
done
"$PY_ENV/bin/ray" status >/dev/null 2>&1 || die "Ray did not come up. Check: journalctl -u anc-ray-head -n 50"

log "Restarting API, frontend and RQ dashboard"
svc restart anc-api
svc restart anc-frontend
svc restart anc-rq-dash

log "Starting the RQ worker"
svc start anc-rq-worker
worker_stopped=0

# ---------------------------------------------------------------- 8. smoke test
log "Running smoke test"
bash "$ANC_DIR/deploy/smoke-test.sh"
git -C "$SRC" rev-parse HEAD > "$STATE/deployed-commit" 2>/dev/null || true
log "Deploy finished."
