# GitLab CI deploy scripts (`gitlab-ci-scripts/`)

Shell scripts, systemd units, and docs used by [`.gitlab-ci.yml`](../.gitlab-ci.yml) to deploy the ANC pipeline on three physical hosts. Each job runs on a **GitLab shell runner** tagged for that machine, syncs the repo to `DEPLOY_DIR`, then runs scripts from this directory.

**Application code** (Ray client helpers, etc.) stays in [`Ray_Cluster/`](../Ray_Cluster/) — only deploy/ops scripts live here.

---

## Directory layout

```
gitlab-ci-scripts/
├── README.md                 ← this file
├── ray/                      ← Ray cluster (head + worker)
│   ├── start-head.sh         ← GitLab deploy_ray_head + systemd
│   ├── start-worker.sh       ← GitLab deploy_ray_worker + systemd
│   ├── raise-ulimits.sh      ← sourced by start-* (nofile, memlock, stack)
│   ├── install-venv.sh       ← one-time Python venv on Ray hosts
│   └── systemd/              ← optional boot auto-start
│       ├── install.sh        ← install anc-ray-{head,worker}.service
│       ├── anc-ray-head.service
│       ├── anc-ray-worker.service
│       ├── head.env.example
│       └── worker.env.example
├── anc-main/
│   └── deploy.sh             ← GitLab deploy_anc_main (Compose + RQ worker checks)
└── runners/                  ← GitLab shell runners (all three hosts)
    ├── RUNNER_SETUP.md       ← register runners (tags, tokens)
    └── enable-runner-on-boot.sh
```

**PanDrugs:** the app calls the public API via `PANDRUGS_API_BASE_URL` in [`.env`](../.env) (default `https://www.pandrugs.org/pandrugs-backend`). No PanDrugs container in `docker-compose.yml`.

---

## Pipeline (automatic on `main`)

| Stage | Job | Runner tag | Host | What runs |
|-------|-----|------------|------|-----------|
| `ray-head` | `deploy_ray_head` | `anc-ray-head` | `10.115.78.115` | `git sync` → `ray/start-head.sh` |
| `ray-worker` | `deploy_ray_worker` | `anc-ray-worker` | `10.115.78.116` | `git sync` → `ray/start-worker.sh` |
| `anc-main` | `deploy_anc_main` | `anc-main` | ANC-Main | `git sync` → `anc-main/deploy.sh` |

Git sync is inline in `.gitlab-ci.yml` (not a script here). Variables (`DEPLOY_DIR`, `RAY_HEAD_IP`, `RAY_GCS_PORT`, etc.) are in the `variables:` block of `.gitlab-ci.yml`.

---

## `ray/` — Ray cluster scripts

### `start-head.sh`

Starts the Ray **head** node. Used by CI job `deploy_ray_head` and optionally systemd `anc-ray-head.service`.

| Env var | Required | Default | Description |
|---------|----------|---------|-------------|
| `DEPLOY_DIR` | yes | — | Repo root (activates `venv/bin/ray`) |
| `RAY_HEAD_IP` | no | first LAN IP | Head node address |
| `RAY_GCS_PORT` | no | `6381` | GCS port (`ray start --port`) |

Actions: sources `raise-ulimits.sh`, `ray stop`, clears `/tmp/ray/*`, `ray start --head` with dashboard on `0.0.0.0`.

### `start-worker.sh`

Joins the cluster as a **worker**. Used by `deploy_ray_worker` and `anc-ray-worker.service`.

| Env var | Required | Default | Description |
|---------|----------|---------|-------------|
| `DEPLOY_DIR` | yes | — | Repo root |
| `RAY_HEAD_IP` | yes | — | Head LAN IP (e.g. `10.115.78.115`) |
| `RAY_GCS_PORT` | no | `6381` | Must match head |
| `RAY_WORKER_IP` | no | first LAN IP | This worker’s address |

Waits up to ~3 minutes for head port (via `nc`), then `ray start --address=HEAD:PORT`.

### `raise-ulimits.sh`

Not run directly — **sourced** by `start-head.sh` / `start-worker.sh`. Raises soft `nofile`, `memlock`, and `stack` ulimits to each host’s hard maximum. If limits stay low (e.g. 1024), edit `/etc/security/limits.conf` for the Ray user and reboot.

### `install-venv.sh`

**One-time** on each Ray host: creates `venv/` and installs `requirements.txt`.

```bash
cd /path/to/anc-pipeline-fastapi
bash gitlab-ci-scripts/ray/install-venv.sh
```

- Default: `RPY2_CFFI_MODE=ABI` (no system R).
- Full R: `INSTALL_R=1 bash gitlab-ci-scripts/ray/install-venv.sh`

CI requires `${DEPLOY_DIR}/venv/bin/ray` before deploy jobs succeed.

### `ray/systemd/` — optional boot auto-start

Templates to run the same start scripts on boot (independent of GitLab CI).

| File | Purpose |
|------|---------|
| `install.sh` | Copy unit + env into `/etc/systemd/system` and `/etc/anc-ray/` |
| `anc-ray-head.service` | Runs `start-head.sh` as your user |
| `anc-ray-worker.service` | Runs `start-worker.sh` |
| `head.env.example` / `worker.env.example` | Sample env for `/etc/anc-ray/` |

```bash
# On head machine
sudo bash gitlab-ci-scripts/ray/systemd/install.sh head
sudo nano /etc/anc-ray/head.env
sudo systemctl start anc-ray-head

# On worker machine
sudo bash gitlab-ci-scripts/ray/systemd/install.sh worker
sudo nano /etc/anc-ray/worker.env
sudo systemctl start anc-ray-worker
```

`install.sh` rewrites paths in the unit files to match your clone location.

**ANC-Main app** (connects to this cluster):

```env
RAY_LOCAL_MODE=false
RAY_CLUSTER_ADDRESS=ray://10.115.78.115:10001
```

---

## `runners/` — GitLab shell runners

Every deploy host needs a project runner with the correct **tag**. Full registration steps: [runners/RUNNER_SETUP.md](runners/RUNNER_SETUP.md).

| Machine | Tag | Job |
|---------|-----|-----|
| Ray head | `anc-ray-head` | `deploy_ray_head` |
| Ray worker | `anc-ray-worker` | `deploy_ray_worker` |
| ANC-Main | `anc-main` | `deploy_anc_main` |

### `enable-runner-on-boot.sh`

Run **once per host** after `gitlab-runner register` (requires `sudo`):

```bash
sudo bash gitlab-ci-scripts/runners/enable-runner-on-boot.sh
```

Backs up `config.toml`, enables and restarts `gitlab-runner`, runs `gitlab-runner verify`.

**ANC-Main only:** add `gitlab-runner` to the `docker` group so `deploy_anc_main` can run Compose (see RUNNER_SETUP.md §5).

---

## One-time setup checklist

| Step | Ray head | Ray worker | ANC-Main |
|------|----------|------------|----------|
| Clone repo to `DEPLOY_DIR` | ✓ | ✓ | ✓ |
| Register runner ([RUNNER_SETUP.md](runners/RUNNER_SETUP.md)) | `anc-ray-head` | `anc-ray-worker` | `anc-main` |
| `enable-runner-on-boot.sh` | ✓ | ✓ | ✓ |
| `ray/install-venv.sh` | ✓ | ✓ | — |
| `usermod -aG docker gitlab-runner` | — | — | ✓ |
| Optional: `ray/systemd/install.sh` | head | worker | — |

---

## Troubleshooting

### Network job OOM / high CPU on ANC-Main

**Which container is hot (during or right after an incident):**

```bash
docker stats --no-stream
docker top ANC-RQ-Worker -eo pid,pcpu,pmem,cmd --sort=-%mem
```

**Pipeline step trail (time + memory per step):**

```bash
cd /path/to/anc-pipeline-fastapi
docker compose logs rq-worker 2>&1 | grep '\[PIPELINE\]'
```

Each line includes `job=<rq-job-id>`, `step=...`, `event=START|CHECKPOINT|END|RUN_START|RUN_END`, and `rss_mb` / `rss_delta_mb` for the RQ worker process. Long steps (edge connectivity, truth tables) emit `CHECKPOINT` every 25 Ray tasks. Compare the last `CHECKPOINT` or `END` before a freeze to see which step grew memory.

Ray cluster CPU during edge/boolean work is expected on Ray head/worker hosts when `RAY_LOCAL_MODE=false`.

### `prepare environment: exit status 1`

Shell runner fails loading `~/.bash_logout` for `gitlab-runner`:

```bash
sudo rm -f /home/gitlab-runner/.bash_logout
sudo systemctl restart gitlab-runner
```

Or set `GITLAB_RUNNER_DISABLE_SHELL_PROFILE_LOADING=1` in `config.toml` — see [runners/RUNNER_SETUP.md §4](runners/RUNNER_SETUP.md).

### Runner offline after reboot

```bash
sudo bash gitlab-ci-scripts/runners/enable-runner-on-boot.sh
```

### Missing `venv/bin/ray`

```bash
bash gitlab-ci-scripts/ray/install-venv.sh
```

### Docker permission denied (ANC-Main)

```bash
sudo usermod -aG docker gitlab-runner
sudo systemctl restart gitlab-runner
sudo -u gitlab-runner docker ps
```

### `DEPLOY_DIR` is not a git clone

Clone the repo on that host to the path in `.gitlab-ci.yml` before the first pipeline run.

### `ANC-RQ-Worker` crash loop (`active worker named ... already`)

When the worker is killed without a clean shutdown (Docker restart, OOM, debugger stop), Redis keeps `rq:worker:network_construction_worker` without a `death` field. The next start fails and Docker restarts forever.

**Fix (in repo):** `scripts/rq_worker_entrypoint.sh` clears stale registration on every worker start; `anc-main/deploy.sh` stops the worker gracefully and runs cleanup before `docker compose up`.

**Manual recovery on ANC-Main:**

```bash
cd /home/umer_sultan/repos/anc-pipeline-fastapi
docker compose stop -t 90 rq-worker
docker compose run --rm --no-deps --entrypoint python rq-worker \
  -m utilities.rq_worker_cleanup --name network_construction_worker
docker compose up -d rq-worker
docker compose logs --tail=50 rq-worker
```

### Redis `BusyLoadingError` on worker start

After a hard VM reboot, Redis may still be replaying AOF when the RQ worker entrypoint runs cleanup. The worker now retries `PING` for up to ~60s (`utilities/rq_worker_cleanup.py`). If startup still fails, wait for Redis health then `docker compose restart rq-worker`.

### ANC-Main OOM during network jobs (edge connectivity)

**Symptom:** `ANC-RQ-Worker` pegs RAM/CPU for ~60+ minutes at `[Serching for edges in parallel]`, VM becomes unresponsive.

**Cause (fixed in app):** Legacy connectivity materialized every missing directed pair (~N² rows) on the RQ driver. Ray offloads CPU but the driver still held ~100GB+ of “not found” dicts at ~18k nodes.

**Current behavior:** Subgraph filter on `all_mapped_edges` (~56k rows), count-only stats, no Ray for connectivity. Monitor with:

```bash
docker stats ANC-RQ-Worker
docker compose logs -f rq-worker | grep -E 'Edge search complete|10b_edge'
```

See [tests/README_connectivity_validation.md](../tests/README_connectivity_validation.md) for post-deploy checks. `rq-worker` has `mem_limit: 96g` in `docker-compose.yml` so a runaway job kills the container before the whole VM freezes.

**Ray roles:** `RAY_LOCAL_MODE=false` on ANC-Main — connectivity and gene mapping orchestration run on the RQ worker; boolean modeling and sample-matrix file reads dispatch `@ray.remote` tasks to the cluster at `RAY_CLUSTER_ADDRESS`. The RQ process is always the driver; do not accumulate huge result lists via `ray.get()` on anc-main.

---

## Quick reference after reboot

```bash
sudo systemctl is-active gitlab-runner
sudo gitlab-runner verify
```

GitLab → **Settings → CI/CD → Runners** — all three should be **online**. Ray and app stacks are restarted by the next pipeline on `main`, or via systemd / manual start scripts above.
