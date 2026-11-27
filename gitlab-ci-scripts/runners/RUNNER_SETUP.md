# GitLab runners — setup that survives reboot

Each physical machine gets **one** project runner. Registration writes `/etc/gitlab-runner/config.toml` (persists across reboots). **systemd** must be **enabled** so the process starts on boot.

## Per machine

| Machine | Runner name (example) | Tag (required) | GitLab job |
|---------|----------------------|--------------|------------|
| ANC-Ray-Head | `ANC-Ray-Head` | `anc-ray-head` | `deploy_ray_head` |
| ANC-Ray-Worker1 | `ANC-Ray-Worker1` | `anc-ray-worker` | `deploy_ray_worker` |
| ANC-Main | `ANC-Main` | `anc-main` | `deploy_anc_main` |

## 1. Create runner in GitLab (do three times)

**Settings → CI/CD → Runners → Create project runner**

For each machine:

| Setting | Value |
|---------|--------|
| Tags | Exactly one of: `anc-ray-head`, `anc-ray-worker`, `anc-main` |
| Run untagged jobs | **Off** |
| Run on protected branches | **On** (if you deploy from protected `main`) |
| Lock to project | On (recommended) |

Copy the **runner authentication token** (shown once).

## 2. Register on that machine (SSH)

Install if needed:

```bash
# Ubuntu — if gitlab-runner is missing
curl -L "https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh" | sudo bash
sudo apt install -y gitlab-runner
```

Register (replace `TOKEN` and `TAG`):

```bash
sudo gitlab-runner register \
  --non-interactive \
  --url "https://gitlab.cancerlogics.com" \
  --token "TOKEN" \
  --executor "shell" \
  --shell "bash" \
  --description "ANC-Ray-Head" \
  --tag-list "anc-ray-head" \
  --run-untagged="false" \
  --locked="false"
```

Examples:

- Head: `--description "ANC-Ray-Head"` `--tag-list "anc-ray-head"`
- Worker: `--description "ANC-Ray-Worker1"` `--tag-list "anc-ray-worker"`
- Main: `--description "ANC-Main"` `--tag-list "anc-main"`

## 3. Persist across reboot (every machine)

```bash
cd /path/to/anc-pipeline-fastapi
sudo bash gitlab-ci-scripts/runners/enable-runner-on-boot.sh
```

Or manually:

```bash
sudo systemctl enable gitlab-runner
sudo systemctl start gitlab-runner
sudo gitlab-runner list    # must show Executor=shell
sudo gitlab-runner verify  # must say "is alive"
```

## 4. “prepare environment: exit status 1” (shell profile)

If jobs fail before your script runs with:

```text
ERROR: Job failed: prepare environment: exit status 1. Check https://docs.gitlab.com/runner/shells/#shell-profile-loading for more information
```

**Fix (common on Ubuntu):**

```bash
sudo rm -f /home/gitlab-runner/.bash_logout
sudo systemctl restart gitlab-runner
```

**Alternative:** add to `/etc/gitlab-runner/config.toml` under `[[runners]]`:

```toml
  environment = ["GITLAB_RUNNER_DISABLE_SHELL_PROFILE_LOADING=1"]
```

Then `sudo systemctl restart gitlab-runner`.

More detail: [../README.md#troubleshooting](../README.md#troubleshooting).

## 5. ANC-Main only: Docker for deploy_anc_main

```bash
sudo usermod -aG docker gitlab-runner
# re-login not needed for systemctl-run runner; test:
sudo -u gitlab-runner docker ps
```

## 6. Verify in GitLab

All three runners **green (online)**. Retry pipeline on `main`.

## What survives reboot?

| Persists | Does not auto-fix |
|----------|-------------------|
| `/etc/gitlab-runner/config.toml` (token, tags, executor) | Ray cluster (use `gitlab-ci-scripts/ray/systemd/` or CI) |
| `systemctl enable gitlab-runner` | Docker containers on ANC-Main |
| Runner shows **online** after boot (~1 min) | Empty `config.toml` — must re-register |

## Backup config (recommended)

```bash
sudo cp -a /etc/gitlab-runner/config.toml /etc/gitlab-runner/config.toml.bak
```

Do **not** commit tokens to git.

## Quick check after any reboot

```bash
sudo systemctl status gitlab-runner
sudo gitlab-runner list
sudo gitlab-runner verify
```
