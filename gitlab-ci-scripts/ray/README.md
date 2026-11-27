# Ray deploy scripts

See the full guide: **[../README.md#ray--ray-cluster-scripts](../README.md#ray--ray-cluster-scripts)**.

Quick commands:

```bash
bash gitlab-ci-scripts/ray/install-venv.sh
bash gitlab-ci-scripts/ray/start-head.sh    # export DEPLOY_DIR, RAY_HEAD_IP
bash gitlab-ci-scripts/ray/start-worker.sh # export DEPLOY_DIR, RAY_HEAD_IP, RAY_WORKER_IP
sudo bash gitlab-ci-scripts/ray/systemd/install.sh head   # or worker
```
