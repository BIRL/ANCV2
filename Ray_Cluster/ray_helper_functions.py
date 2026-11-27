import os
from pathlib import Path
from typing import Any, Dict, Optional

import ray


_REPO_ROOT = Path(__file__).resolve().parent.parent
# Default host clone path on Ray nodes (see DEPLOY_DIR in .gitlab-ci.yml).
#_DEFAULT_RAY_WORKER_ROOT = "/home/umer_sultan/repos/anc-pipeline-fastapi"
_DEFAULT_RAY_WORKER_ROOT = os.environ.get("RAY_WORKER_ROOT") or str(Path(__file__).resolve().parents[1])


def _pythonpath_root(*, use_local: bool) -> str:
    """
    Repo root added to PYTHONPATH for Ray task workers.

    The driver may run in Docker (/app) while workers run on Ray hosts at
    DEPLOY_DIR (see .gitlab-ci.yml). Set RAY_WORKER_PYTHONPATH to that host path
    when RAY_LOCAL_MODE=false so workers can import packages like ``database``.
    """
    if not use_local:
        worker_root = (
            os.environ.get("RAY_WORKER_PYTHONPATH", "").strip()
            or _DEFAULT_RAY_WORKER_ROOT
        )
        return worker_root
    return str(_REPO_ROOT)


# Propagated to Ray workers when connecting to a remote cluster (driver may run in Docker).
_RAY_WORKER_ENV_KEYS = (
    "SUPABASE_URL",
    "SUPABASE_KEY",
    "SUPABASE_DB_URL",
)


def _ray_worker_env_vars(*, use_local: bool) -> Dict[str, str]:
    """Env vars workers need beyond PYTHONPATH (credentials are not on Ray nodes by default)."""
    if use_local:
        return {}
    env: Dict[str, str] = {}
    for key in _RAY_WORKER_ENV_KEYS:
        value = os.environ.get(key, "").strip()
        if value:
            env[key] = value
    return env


def _default_runtime_env(*, use_local: bool) -> Dict[str, Any]:
    existing = os.environ.get("PYTHONPATH", "").strip()
    root = _pythonpath_root(use_local=use_local)
    merged = root if not existing else f"{root}{os.pathsep}{existing}"
    env_vars: Dict[str, str] = {"PYTHONPATH": merged, **_ray_worker_env_vars(use_local=use_local)}
    return {"env_vars": env_vars}


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    value = raw.strip().lower()
    if value in ("true", "1", "yes", "on"):
        return True
    if value in ("false", "0", "no", "off"):
        return False
    raise ValueError(f"Invalid boolean for {name}: {raw!r}")


def _resolve_ray_init_config(
    cluster_address: Optional[str],
    local_mode: Optional[bool],
) -> tuple[bool, Optional[str]]:
    use_local = (
        local_mode if local_mode is not None else _env_bool("RAY_LOCAL_MODE", default=True)
    )
    address = (
        cluster_address
        if cluster_address is not None
        else (os.environ.get("RAY_CLUSTER_ADDRESS") or "").strip() or None
    )
    if not use_local and not address:
        raise ValueError(
            "RAY_CLUSTER_ADDRESS must be set when RAY_LOCAL_MODE is false "
            "(e.g. ray://192.168.1.10:10001). Use the Ray head LAN IP reachable from this process."
        )
    return use_local, address


def init_ray_cluster(
    cluster_address: Optional[str] = None,
    local_mode: Optional[bool] = None,
    runtime_env: Optional[Dict] = None,
    **kwargs: Any,
) -> bool:
    """
    Initialize Ray using function args or environment variables.

    Precedence: explicit ``local_mode`` / ``cluster_address`` args, then
    ``RAY_LOCAL_MODE`` and ``RAY_CLUSTER_ADDRESS`` from the environment (.env via Compose).

    - ``RAY_LOCAL_MODE=true`` (default): in-process local mode for development.
    - ``RAY_LOCAL_MODE=false``: connect to an existing cluster at ``RAY_CLUSTER_ADDRESS``.
    """
    try:
        if ray.is_initialized():
            print("Ray is already initialized")
            return True

        use_local, address = _resolve_ray_init_config(cluster_address, local_mode)

        if runtime_env is None:
            runtime_env = _default_runtime_env(use_local=use_local)

        init_kwargs: Dict[str, Any] = {
            "runtime_env": runtime_env,
            "ignore_reinit_error": True,
        }
        if use_local:
            init_kwargs["local_mode"] = True
        else:
            init_kwargs["address"] = address

        init_kwargs.update(kwargs)
        ray.init(**init_kwargs)

        if use_local:
            print("Ray initialized (local mode)")
        else:
            print(f"Ray initialized (cluster address={address})")
        try:
            print(f"Available resources: {ray.available_resources()}")
        except Exception as e:
            print(f"Could not retrieve resource information: {e}")
        return True

    except Exception as e:
        msg = f"Failed to initialize Ray: {e}"
        print(msg)
        raise Exception(msg) from e


def close_ray_cluster(force: bool = False) -> bool:
    """
    Close Ray cluster and clean up resources.

    Args:
        force: If True, force shutdown even if there are pending tasks

    Returns:
        bool: True if shutdown successful, False otherwise

    Raises:
        Exception: If Ray shutdown fails
    """
    try:
        if not ray.is_initialized():
            print("Ray is not initialized - nothing to close")
            return True

        try:
            cluster_resources = ray.cluster_resources()
            print(f"Cluster resources before shutdown: {cluster_resources}")
        except Exception as e:
            print(f"Could not retrieve cluster resources: {e}")

        ray.shutdown()
        print("Ray cluster closed successfully")
        return True

    except Exception as e:
        error_msg = f"Failed to close Ray cluster: {str(e)}"
        print(error_msg)
        if force:
            print("Attempting forced shutdown...")
            try:
                ray.shutdown()
                print("Ray cluster force closed")
                return True
            except Exception as force_e:
                print(f"Force shutdown also failed: {force_e}")
                raise Exception(f"Force shutdown failed: {force_e}") from force_e
        raise Exception(error_msg) from e


def get_ray_status() -> Dict[str, Any]:
    """
    Get current Ray cluster status and information.

    Returns:
        Dict containing Ray status information
    """
    status: Dict[str, Any] = {
        "initialized": False,
        "cluster_resources": None,
        "available_resources": None,
        "nodes": None,
        "error": None,
    }

    try:
        if ray.is_initialized():
            status["initialized"] = True

            try:
                status["cluster_resources"] = ray.cluster_resources()
            except Exception as e:
                status["error"] = f"Could not get cluster resources: {e}"

            try:
                status["available_resources"] = ray.available_resources()
            except Exception as e:
                if status["error"]:
                    status["error"] += f"; Could not get available resources: {e}"
                else:
                    status["error"] = f"Could not get available resources: {e}"

            try:
                status["nodes"] = ray.nodes()
            except Exception as e:
                if status["error"]:
                    status["error"] += f"; Could not get nodes: {e}"
                else:
                    status["error"] = f"Could not get nodes: {e}"
        else:
            status["error"] = "Ray is not initialized"

    except Exception as e:
        status["error"] = f"Error checking Ray status: {e}"

    return status


def print_ray_status() -> None:
    """Print current Ray cluster status in a readable format."""
    status = get_ray_status()

    print("=== Ray Cluster Status ===")
    print(f"Initialized: {status['initialized']}")

    if status["initialized"]:
        if status["cluster_resources"]:
            print(f"Cluster Resources: {status['cluster_resources']}")
        if status["available_resources"]:
            print(f"Available Resources: {status['available_resources']}")
        if status["nodes"]:
            print(f"Number of Nodes: {len(status['nodes'])}")

    if status["error"]:
        print(f"Error: {status['error']}")

    print("=========================")
