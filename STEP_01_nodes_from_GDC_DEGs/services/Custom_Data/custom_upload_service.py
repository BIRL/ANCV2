"""
Custom upload storage and the pipeline hooks that use it.

An upload is identified in the pipeline by a project id of the form
"custom:<upload_id>", so it can be passed anywhere a TCGA project id goes
(DEGRequest.project_id, the Boolean modelling project_id).

Files live on the server's disk under CUSTOM_UPLOAD_DIR (default
~/anc/custom_uploads), one folder per upload:

    <upload_id>/
        counts_clean.csv          validated raw counts, rows = Ensembl gene_id
        metadata_clean.csv        sample_id, condition (+ batch)
        info.json                 upload time, original file names, report
        deseq2/Project_custom_<upload_id>/
            ..._counts.csv, ..._metadata.csv, ..._processed.csv,
            ..._sample_mapping.csv, ..._DeSeq2_results.csv
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import subprocess
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

import pandas as pd

from STEP_01_nodes_from_GDC_DEGs.services.Custom_Data.custom_data import (
    CustomDataset,
    ValidationReport,
    boolean_expression_matrix,
    validate_upload,
    write_virtual_project,
)

CUSTOM_PREFIX = "custom:"
_HERE = os.path.dirname(os.path.abspath(__file__))
ANNOTATION_PATH = os.path.join(_HERE, "resources", "gene_annotation_gencode_v36.csv")
TEMPLATES_DIR = os.path.join(_HERE, "templates")
R_SCRIPT_PATH = os.path.join(os.path.dirname(_HERE), "DEGs", "DeSeq2_Script.R")
UPLOAD_ROOT = os.environ.get("CUSTOM_UPLOAD_DIR", os.path.expanduser("~/anc/custom_uploads"))
DESEQ2_TIMEOUT_S = int(os.environ.get("CUSTOM_DESEQ2_TIMEOUT_S", "3600"))
_UPLOAD_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_ALLOWED_EXT = {".csv", ".tsv", ".txt"}


# ---------------------------------------------------------------------------
# Ids and paths
# ---------------------------------------------------------------------------

def is_custom_project(project_id: object) -> bool:
    return isinstance(project_id, str) and project_id.startswith(CUSTOM_PREFIX)


def project_id_for(upload_id: str) -> str:
    return f"{CUSTOM_PREFIX}{upload_id}"


def upload_id_from_project(project_id: str) -> str:
    return check_upload_id(project_id[len(CUSTOM_PREFIX):])


def check_upload_id(upload_id: str) -> str:
    """Upload ids are uuid4 hex. Rejecting anything else also blocks path tricks."""
    if not _UPLOAD_ID_RE.match(upload_id or ""):
        raise ValueError(f"Invalid upload id: {upload_id!r}")
    return upload_id


def upload_dir(upload_id: str) -> str:
    return os.path.join(UPLOAD_ROOT, check_upload_id(upload_id))


@lru_cache(maxsize=1)
def load_annotation() -> pd.DataFrame:
    return pd.read_csv(ANNOTATION_PATH)


@contextmanager
def _locked(path: str):
    """One process at a time per upload (two jobs can share an upload)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


# ---------------------------------------------------------------------------
# Upload lifecycle
# ---------------------------------------------------------------------------

def _ext(filename: Optional[str]) -> str:
    ext = os.path.splitext(filename or "")[1].lower()
    return ext if ext in _ALLOWED_EXT else ".csv"


def save_upload(counts_bytes: bytes, counts_name: str,
                metadata_bytes: bytes, metadata_name: str,
                *, allow_round: bool = False) -> Tuple[Optional[str], dict]:
    """Validate two uploaded files and keep the cleaned copies if they pass.

    Returns (upload_id, report). upload_id is None when validation failed;
    nothing is kept in that case.
    """
    upload_id = uuid.uuid4().hex
    incoming = os.path.join(UPLOAD_ROOT, ".incoming", upload_id)
    os.makedirs(incoming, exist_ok=True)
    try:
        counts_path = os.path.join(incoming, "counts_raw" + _ext(counts_name))
        meta_path = os.path.join(incoming, "metadata_raw" + _ext(metadata_name))
        with open(counts_path, "wb") as fh:
            fh.write(counts_bytes)
        with open(meta_path, "wb") as fh:
            fh.write(metadata_bytes)

        ds = validate_upload(counts_path, meta_path, load_annotation(), allow_round=allow_round)
        report = ds.report.as_dict()
        if not ds.report.ok:
            return None, report

        dest = upload_dir(upload_id)
        os.makedirs(dest, exist_ok=False)
        ds.counts.to_csv(os.path.join(dest, "counts_clean.csv"))
        ds.metadata.to_csv(os.path.join(dest, "metadata_clean.csv"))
        with open(os.path.join(dest, "info.json"), "w") as fh:
            json.dump({
                "upload_id": upload_id,
                "project_id": project_id_for(upload_id),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "counts_file_name": counts_name,
                "metadata_file_name": metadata_name,
                "report": report,
            }, fh, indent=2)
        return upload_id, report
    finally:
        shutil.rmtree(incoming, ignore_errors=True)


def get_upload_info(upload_id: str) -> dict:
    path = os.path.join(upload_dir(upload_id), "info.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Upload {upload_id} not found")
    with open(path) as fh:
        return json.load(fh)


def delete_upload(upload_id: str) -> bool:
    path = upload_dir(upload_id)
    if not os.path.isdir(path):
        return False
    shutil.rmtree(path)
    return True


def load_dataset(upload_id: str) -> CustomDataset:
    d = upload_dir(upload_id)
    if not os.path.exists(os.path.join(d, "counts_clean.csv")):
        raise FileNotFoundError(f"Upload {upload_id} not found or was deleted")
    counts = pd.read_csv(os.path.join(d, "counts_clean.csv"), index_col=0)
    metadata = pd.read_csv(os.path.join(d, "metadata_clean.csv"), index_col=0, dtype={"condition": str})
    metadata.index = metadata.index.astype(str)
    counts.columns = counts.columns.astype(str)
    return CustomDataset(counts=counts, metadata=metadata, report=ValidationReport())


# ---------------------------------------------------------------------------
# Step 01: DESeq2 and DEG filtering
# ---------------------------------------------------------------------------

def run_deseq2(upload_id: str) -> str:
    """Run DeSeq2_Script.R on the upload once and return the results path.

    Results are cached in the upload folder. DESeq2 is deterministic, so later
    DEG requests with other thresholds reuse them.
    """
    d = upload_dir(upload_id)
    pid = f"custom_{upload_id}"
    project_dir = os.path.join(d, "deseq2", f"Project_{pid}")
    results_path = os.path.join(project_dir, f"{pid}_DeSeq2_results.csv")

    with _locked(os.path.join(d, "deseq2.lock")):
        if os.path.exists(results_path):
            return results_path

        paths = write_virtual_project(load_dataset(upload_id), load_annotation(),
                                      os.path.join(d, "deseq2"), pid)
        proc = subprocess.run(
            ["Rscript", R_SCRIPT_PATH, paths["counts"], paths["metadata"], results_path],
            capture_output=True, text=True, timeout=DESEQ2_TIMEOUT_S,
        )
        if proc.returncode != 0 or not os.path.exists(results_path):
            tail = (proc.stderr or proc.stdout or "").strip()[-1500:]
            raise RuntimeError(f"DESeq2 failed for upload {upload_id}: {tail}")
        return results_path


def custom_degs(project_ids: List[str], min_log2FoldChange: float,
                max_log2FoldChange: float, pvalue: float) -> pd.DataFrame:
    """Same filtering and columns as filter_degs_data, for custom projects."""
    frames = []
    for project_id in project_ids:
        results_path = run_deseq2(upload_id_from_project(project_id))
        df = pd.read_csv(results_path)
        df.columns.values[0] = "Gene Name"
        up = (df["log2FoldChange"] >= max_log2FoldChange) & (df["padj"] < pvalue)
        down = (df["log2FoldChange"] <= min_log2FoldChange) & (df["padj"] < pvalue)
        df["Gene Regulation"] = "Not Significant"
        df.loc[down, "Gene Regulation"] = "Downregulated"
        df.loc[up, "Gene Regulation"] = "Upregulated"
        df["Project ID"] = project_id
        frames.append(df[df["Gene Regulation"].isin(["Upregulated", "Downregulated"])])
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Step 07: Boolean modelling matrix
# ---------------------------------------------------------------------------

def boolean_matrix_for_project(project_id: str) -> pd.DataFrame:
    return boolean_expression_matrix(load_dataset(upload_id_from_project(project_id)),
                                     load_annotation())
