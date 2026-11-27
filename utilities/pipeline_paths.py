"""Writable paths for pipeline artifacts (RQ worker / Docker)."""

from __future__ import annotations

import os
import tempfile


def resolve_results_volume() -> str:
    """
    Return a directory where the network construction zip can be built.

    Uses ANC_RESULTS_VOLUME when set and writable (Docker: /app/volumes).
    Falls back to system temp for local RQ workers without /app permissions.
    """
    candidates: list[str] = []
    env_path = os.environ.get("ANC_RESULTS_VOLUME", "").strip()
    if env_path:
        candidates.append(env_path)
    candidates.append(os.path.join(tempfile.gettempdir(), "anc-pipeline-results"))

    project_tmp = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "tmp",
        "anc-pipeline-results",
    )
    candidates.append(project_tmp)

    last_error: OSError | None = None
    for path in candidates:
        try:
            os.makedirs(path, mode=0o755, exist_ok=True)
            test_file = os.path.join(path, ".write_test")
            with open(test_file, "w", encoding="utf-8") as f:
                f.write("")
            os.remove(test_file)
            return path
        except OSError as e:
            last_error = e
            continue

    fallback = tempfile.gettempdir()
    os.makedirs(fallback, exist_ok=True)
    if last_error is not None:
        raise last_error
    return fallback
