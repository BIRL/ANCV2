"""
Human-readable pipeline logging for network construction jobs.

Brackets contain the **current process** name (step or substep), not a fixed prefix.

Line types:
  - Start:     [Mapping Genes] Started
  - Complete:  [Mapping Genes] Completed in 45230ms | memory usage at 2048.3 MB | extras
  - Progress:  [Searching Edge Connectivity] 50/120 Ray tasks | 4200 edges found
  - Skipped:   [Mutational Frequency] Skipped (disabled)
  - Failed:    [Mapping Genes] Failed after 1200ms | ValueError: ... | memory usage at X MB
  - Run:       [Network generation] Started for Liver (job abc)

Optional: PIPELINE_LOG_DEBUG=1 appends (step=10a_node_mapping job=abc).
Optional: PIPELINE_CHECKPOINT_INTERVAL=N throttles log_progress (default 25).

Example grep: grep '\\[Mapping Genes\\]' worker.log
"""

from __future__ import annotations

import contextvars
import os
import socket
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional, Union
import json

import psutil

RUN_LABEL = "Network generation"

STEP_LABELS: Dict[str, str] = {
    "02_gene_expression": "Gene Expression (DEGs)",
    "03_mutational_frequency": "Mutational Frequency",
    "04_fda_therapies": "FDA Approved Therapies",
    "05_clinical_trials": "Clinical Trials",
    "06_exp_therapies": "Experimental Therapies",
    "07_repair_pathways": "Repair Pathways",
    "08a_signature_genes": "Signature Genes",
    "08b_panels": "Cancer Panels",
    "09_node_enrichment": "Node Enrichment",
    "09b_combine_nodes": "Combining Node Lists",
    "10a_node_mapping": "Mapping Genes",
    "10b_edge_connectivity": "Searching Edge Connectivity",
    "10c_network_metrics": "Network Metrics",
    "11_boolean_modeling": "Boolean Modeling",
    "11_boolean_truth_table": "Boolean Modeling (Truth Table)",
    "11_boolean_em": "Boolean Modeling (EM)",
    "12_upload_results": "Uploading Results",
}

SUBSTEP_LABELS: Dict[str, str] = {
    "load_project_data": "Loading GDC project data",
    "run_degs": "Running DEG analysis",
    "write_degs_artifacts": "Writing DEG results",
    "fetch_mutations": "Fetching mutation data",
    "summarize_mutations": "Summarizing mutated nodes",
    "load_therapeutics": "Loading therapeutics data",
    "extract_therapeutic_nodes": "Extracting target nodes",
    "filter_z_score": "Filtering by z-score",
    "extract_cell_line_nodes": "Extracting cell line nodes",
    "load_pathways": "Loading pathways",
    "extract_pathway_nodes": "Extracting pathway nodes",
    "load_signature_files": "Loading signature files",
    "extract_signature_genes": "Extracting signature genes",
    "resolve_panels": "Resolving panel genes",
    "dedupe_nodes": "Deduplicating node list",
    "write_artifacts": "Writing step artifacts",
    "thread_pool_search": "Searching gene database",
    "build_mapping_tables": "Building mapping tables",
    "validate_input": "Validating input",
    "load_db_edges": "Loading edges from database",
    "build_edge_lookup": "Building edge lookup",
    "ray_dispatch": "Dispatching parallel edge search",
    "ray_collect": "Collecting edge search results",
    "load_library": "Loading enrichment library",
    "hypergeom": "Running hypergeometric tests",
    "filter_enrichment": "Filtering enrichment results",
    "sample_matrix_files": "Loading sample matrix files",
    "sample_matrix": "Building sample matrix",
    "normalize_sample_data": "Normalizing expression data",
    "ray_rules": "Generating rules in parallel",
    "attach_rules": "Attaching rules to network",
    "build_graph": "Building graph",
    "compute_metrics": "Computing metrics",
    "zip_upload": "Uploading ZIP",
    "json_upload": "Uploading network JSON",
    "notify_user": "Sending notification email",
    "convert_network_nodes": "Converting nodes to network model",
    "convert_network_edges": "Converting edges to network model",
}

_pipeline_ctx: contextvars.ContextVar[Optional["PipelineContext"]] = contextvars.ContextVar(
    "pipeline_ctx", default=None
)
_substep_depth: contextvars.ContextVar[int] = contextvars.ContextVar("substep_depth", default=0)
_active_step_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "active_step_id", default=None
)
_active_process_label: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "active_process_label", default=None
)
_timer_start_time: contextvars.ContextVar[Optional[float]] = contextvars.ContextVar(
    "timer_start_time", default=None
)
_step_peak_rss_mb: contextvars.ContextVar[Optional[float]] = contextvars.ContextVar(
    "step_peak_rss_mb", default=None
)
_step_end_extra: contextvars.ContextVar[Dict[str, Any]] = contextvars.ContextVar(
    "step_end_extra", default={}
)
_tqdm_active: contextvars.ContextVar[bool] = contextvars.ContextVar("tqdm_active", default=False)


def set_tqdm_active(active: bool) -> None:
    _tqdm_active.set(active)


def pipeline_active() -> bool:
    return PipelineContext.get() is not None


def resolve_label(
    step_or_substep_id: Optional[str] = None,
    *,
    label: Optional[str] = None,
    substep_id: Optional[str] = None,
) -> str:
    if label:
        return label
    if substep_id and substep_id in SUBSTEP_LABELS:
        return SUBSTEP_LABELS[substep_id]
    if step_or_substep_id:
        if step_or_substep_id in SUBSTEP_LABELS:
            return SUBSTEP_LABELS[step_or_substep_id]
        if step_or_substep_id in STEP_LABELS:
            return STEP_LABELS[step_or_substep_id]
        return step_or_substep_id.replace("_", " ").title()
    return "Pipeline step"


def set_step_end_kwargs(**kwargs: Any) -> None:
    """Attach metrics merged into the next process/step completion line."""
    current = dict(_step_end_extra.get())
    current.update(kwargs)
    _step_end_extra.set(current)


def _format_extras(**kwargs: Any) -> str:
    parts: List[str] = []
    for key, value in kwargs.items():
        if value is None:
            continue
        if key in ("step_id", "substep_id"):
            continue
        readable_key = key.replace("_", " ")
        if isinstance(value, bool):
            parts.append(f"{readable_key}={'on' if value else 'off'}")
        elif isinstance(value, float):
            parts.append(f"{readable_key}={value:.1f}")
        else:
            parts.append(f"{readable_key}={value}")
    return " | ".join(parts)


def _debug_suffix(step_id: Optional[str] = None) -> str:
    if os.getenv("PIPELINE_LOG_DEBUG", "").lower() not in ("1", "true", "yes"):
        return ""
    ctx = PipelineContext.get()
    job = ctx.job_id if ctx else "no_job"
    sid = step_id or _active_step_id.get() or ""
    if sid:
        return f" (step={sid} job={job})"
    return f" (job={job})"


def _emit(process_label: str, message: str = "", *, step_id: Optional[str] = None) -> None:
    """Emit one line: [Process Name] message"""
    if message:
        line = f"[{process_label}] {message}{_debug_suffix(step_id)}"
    else:
        line = f"[{process_label}]{_debug_suffix(step_id)}"
    if _tqdm_active.get():
        try:
            from tqdm import tqdm

            tqdm.write(line)
        except Exception:
            print(line, flush=True)
    else:
        print(line, flush=True)


def _track_peak_memory() -> float:
    stats = get_process_stats()
    rss = stats["rss_mb"]
    ctx = PipelineContext.get()
    if ctx:
        ctx.update_run_peak(rss)
    peak = _step_peak_rss_mb.get()
    if peak is None or rss > peak:
        _step_peak_rss_mb.set(rss)
    return rss


@dataclass
class PipelineContext:
    job_id: str
    run_id: str
    run_started_at: float = field(default_factory=time.time)
    run_peak_rss_mb: float = 0.0
    cancer: Optional[str] = None

    @classmethod
    def set(cls, job_id: str, **meta: Any) -> "PipelineContext":
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ctx = cls(job_id=job_id, run_id=run_id)
        if "cancer" in meta:
            ctx.cancer = meta["cancer"]
        _pipeline_ctx.set(ctx)
        return ctx

    @classmethod
    def get(cls) -> Optional["PipelineContext"]:
        return _pipeline_ctx.get()

    def update_run_peak(self, rss_mb: float) -> None:
        if rss_mb > self.run_peak_rss_mb:
            self.run_peak_rss_mb = rss_mb


def get_process_stats() -> Dict[str, Any]:
    proc = psutil.Process()
    mem = proc.memory_info()
    rss_mb = mem.rss / (1024 * 1024)
    try:
        cpu_pct = proc.cpu_percent(interval=0.0)
    except Exception:
        cpu_pct = 0.0
    return {
        "rss_mb": round(rss_mb, 1),
        "cpu_pct": round(cpu_pct, 1),
        "pid": proc.pid,
        "hostname": socket.gethostname(),
    }


def _emit_start(label: str, *, step_id: Optional[str] = None) -> float:
    _active_process_label.set(label)
    _track_peak_memory()
    started = time.time()
    _timer_start_time.set(started)
    _emit(label, "Started", step_id=step_id)
    return started

def record_step(step, elapsed_ms, **extra):
    """Append one timing row. Never let logging break the pipeline."""
    try:
        LOG_PATH = os.environ.get("STEP_TIMINGS_PATH",
                          os.path.expanduser("~/anc/logs/step_timings.jsonl"))
        row = {"ts": datetime.now(timezone.utc).isoformat(),
               "step": step, "ms": round(elapsed_ms)}
        try:
            from rq import get_current_job
            job = get_current_job()
            if job:
                row["job_id"] = job.id
                job.meta.setdefault("steps", {})[step] = row["ms"]
                job.meta["current_step"] = step
                job.save_meta()
        except Exception:
            pass
        row.update(extra)  # e.g. project_id="TCGA-BRCA", nodes=6182
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "a") as f:
            f.write(json.dumps(row) + "\n")
    except Exception as e:
        print(f"[step_timings] not recorded: {e}")

def _emit_complete(label: str, *, step_id: Optional[str] = None, started: Optional[float] = None, **extras: Any) -> None:
    rss = _track_peak_memory()
    start = started if started is not None else _timer_start_time.get()
    elapsed_ms = round((time.time() - start) * 1000) if start else 0
    tail = _format_extras(**extras)
    msg = f"Completed in {elapsed_ms}ms | memory usage at {rss} MB"
    if tail:
        msg = f"{msg} | {tail}"
    _emit(label, msg, step_id=step_id)
    try:
        record_step(label, elapsed_ms, rss_mb=rss, step_id=step_id, **extras)
    except Exception as e:
        print(f"[step_timings] not recorded: {e}")

def _emit_fail(label: str, exc: BaseException, *, step_id: Optional[str] = None,
               started: Optional[float] = None) -> None:
    rss = _track_peak_memory()
    start = started if started is not None else _timer_start_time.get()
    elapsed_ms = round((time.time() - start) * 1000) if start else 0
    short = str(exc)[:200]
    _emit(
        label,
        f"Failed after {elapsed_ms}ms | {type(exc).__name__}: {short} | memory usage at {rss} MB",
        step_id=step_id,
    )
    try:
        record_step(label, elapsed_ms, rss_mb=rss, step_id=step_id,
                    status="failed", error=type(exc).__name__)
    except Exception as e:
        print(f"[step_timings] not recorded: {e}")

def log_job_queued(
    cancer: str,
    job_id: str,
    *,
    edge_connectivity: bool = False,
    boolean: str = "off",
) -> None:
    flags = []
    if edge_connectivity:
        flags.append("edge connectivity on")
    if boolean and boolean != "off":
        flags.append(f"boolean {boolean}")
    flag_text = ", ".join(flags) if flags else "minimal pipeline"
    _emit(
        RUN_LABEL,
        f"Job queued for {cancer} network ({flag_text}) (job {job_id})",
    )


def log_progress(
    label: Union[str, None] = None,
    detail: str = "",
    *,
    step_id: Optional[str] = None,
    label_override: Optional[str] = None,
    **checkpoint_kwargs: Any,
) -> None:
    """Emit a progress line; also used by log_checkpoint wrapper."""
    if not pipeline_active():
        return
    resolved = label_override or resolve_label(step_id, label=label)
    if checkpoint_kwargs:
        detail_parts = [detail] if detail else []
        detail_parts.append(_format_extras(**checkpoint_kwargs))
        detail = " | ".join(p for p in detail_parts if p)
    if detail:
        _emit(resolved, detail, step_id=step_id)
    _track_peak_memory()


_last_progress: Dict[str, int] = {}


def log_progress_throttled(
    key: str,
    label: str,
    detail: str,
    current: int,
    total: int,
    *,
    step_id: Optional[str] = None,
) -> None:
    interval = int(os.getenv("PIPELINE_CHECKPOINT_INTERVAL", "25"))
    should_log = current == 1 or current >= total or current % interval == 0
    if should_log:
        log_progress(label, detail, step_id=step_id)
        _last_progress[key] = current


def log_skip(step_id: str, reason: str = "disabled", *, label: Optional[str] = None) -> None:
    if not pipeline_active():
        return
    resolved = resolve_label(step_id, label=label)
    _emit(resolved, f"Skipped ({reason})", step_id=step_id)


@contextmanager
def substep_timer(
    substep_id: Optional[str] = None,
    *,
    label: Optional[str] = None,
) -> Iterator[None]:
    if not pipeline_active():
        yield
        return

    resolved = resolve_label(substep_id, label=label)
    depth = _substep_depth.get()
    parent_label = _active_process_label.get()
    parent_start = _timer_start_time.get()
    _substep_depth.set(depth + 1)
    try:
        started = _emit_start(resolved, step_id=substep_id)
        try:
            yield
        except Exception as exc:
            _emit_fail(resolved, exc, step_id=substep_id, started=started)
            raise
        else:
            _emit_complete(resolved, step_id=substep_id, started=started)
    finally:
        _substep_depth.set(depth)
        _active_process_label.set(parent_label)
        _timer_start_time.set(parent_start)

@contextmanager
def process_timer(
    step_id: Optional[str] = None,
    *,
    label: Optional[str] = None,
) -> Iterator[None]:
    """Top-level pipeline step: start + complete with set_step_end_kwargs extras."""
    if not pipeline_active():
        yield
        return

    resolved = resolve_label(step_id, label=label)
    prev_start = _timer_start_time.get()                       # changed
    _step_end_extra.set({})
    _step_peak_rss_mb.set(None)
    if step_id:
        _active_step_id.set(step_id)
    _active_process_label.set(resolved)
    started = _emit_start(resolved, step_id=step_id)           # changed
    try:
        yield
    except Exception as exc:
        _emit_fail(resolved, exc, step_id=step_id, started=started)
        raise
    else:
        extras = dict(_step_end_extra.get())
        _emit_complete(resolved, step_id=step_id, started=started, **extras)
    finally:
        _active_step_id.set(None)
        _active_process_label.set(None)
        _timer_start_time.set(prev_start)                      # changed
        _step_peak_rss_mb.set(None)
        _step_end_extra.set({})


# Backward-compatible aliases
step_timer = process_timer


def log_checkpoint(step: str, **extra: Any) -> None:
    """Progress during long steps (maps step id to display label)."""
    label = resolve_label(step)
    detail = _format_extras(**extra)
    log_progress(label, detail, step_id=step)


@contextmanager
def run_timer(**run_start_kwargs: Any) -> Iterator[None]:
    ctx = PipelineContext.get()
    cancer = run_start_kwargs.get("cancer", ctx.cancer if ctx else "unknown")
    if ctx:
        ctx.cancer = str(cancer)
    job_id = ctx.job_id if ctx else "no_job"
    _active_process_label.set(RUN_LABEL)
    _emit(RUN_LABEL, f"Started for {cancer} (job {job_id})")
    started = ctx.run_started_at if ctx else time.time()
    status = "success"
    run_error: Optional[BaseException] = None
    try:
        yield
    except BaseException as exc:
        status = "failed"
        run_error = exc
        raise
    finally:
        elapsed_ms = round((time.time() - started) * 1000)
        peak = ctx.run_peak_rss_mb if ctx else get_process_stats()["rss_mb"]
        _track_peak_memory()
        msg = f"Completed in {elapsed_ms}ms | peak memory usage at {round(peak, 1)} MB"
        if status == "failed" and run_error is not None:
            short = str(run_error)[:200]
            msg = f"{msg} | failed | {type(run_error).__name__}: {short}"
        _emit(RUN_LABEL, msg)
        record_step(RUN_LABEL, elapsed_ms, peak_mb=round(peak, 1),
                    status=status, cancer=str(cancer), job_id=job_id)
        _active_process_label.set(None)


def init_pipeline_context_from_rq() -> PipelineContext:
    job_id = "no_job"
    try:
        from rq import get_current_job

        job = get_current_job()
        if job is not None:
            job_id = job.id
    except Exception:
        pass
    return PipelineContext.set(job_id=job_id)
