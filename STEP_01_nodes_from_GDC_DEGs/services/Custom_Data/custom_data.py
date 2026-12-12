"""
Custom RNA-seq upload for AutoNetCan: validation and conversion.

A user uploads two files:
  counts.csv    first column gene_id (Ensembl ID or gene symbol), then one
                column per sample, raw integer read counts.
  metadata.csv  columns sample_id and condition (tumor or normal); an
                optional batch column is kept for later use.

This module checks the two files and turns them into what the pipeline needs:
  - cleaned raw counts and metadata for DESeq2 (Step 01)
  - a tumour-only expression matrix for Boolean modelling (Step 07), in the
    same shape that create_sample_matrix builds from GDC files

Step 07 values are FPKM computed the GDC way, using gene lengths stored in
resources/gene_annotation_gencode_v36.csv. Those lengths were derived from
GDC's own counts and fpkm_unstranded columns, and rebuild GDC's FPKM to
within about 0.0003% on a file that was not used to derive them.

Gene IDs are checked against that same annotation file, so no external
service is needed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

# Thresholds. Agree the Boolean ones with Sir before release.
MIN_SAMPLES_PER_GROUP_DESEQ2 = 3
MIN_TUMOR_SAMPLES_BOOLEAN = 10    # below this: block Boolean modelling
WARN_TUMOR_SAMPLES_BOOLEAN = 30   # below this: warn the user
MIN_GENES_MAPPED_FRACTION = 0.5   # below this: block
WARN_GENES_MAPPED_FRACTION = 0.8  # below this: warn

CONDITION_SYNONYMS = {
    "tumor": "tumor", "tumour": "tumor",
    "normal": "normal",
}
ENSEMBL_RE = re.compile(r"^ENSG\d+")
VERSION_RE = re.compile(r"\.\d+$")


@dataclass
class ValidationReport:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: Dict[str, object] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    @property
    def boolean_allowed(self) -> bool:
        return self.ok and self.info.get("tumor_samples", 0) >= MIN_TUMOR_SAMPLES_BOOLEAN

    def as_dict(self) -> dict:
        return {"ok": self.ok, "boolean_allowed": self.boolean_allowed,
                "errors": self.errors, "warnings": self.warnings, "info": self.info}


@dataclass
class CustomDataset:
    counts: pd.DataFrame      # rows: unversioned Ensembl gene_id; cols: sample_id; int64
    metadata: pd.DataFrame    # index: sample_id; columns: condition (+ batch)
    report: ValidationReport


# ---------------------------------------------------------------------------
# Annotation
# ---------------------------------------------------------------------------

def build_annotation_from_gdc_tsv(gdc_tsv_path: str) -> pd.DataFrame:
    """Gene table (gene_id, gene_name, gene_type) from one GDC STAR counts TSV.

    GDC files start with a '# gene-model' comment line and contain four N_*
    summary rows, which are dropped. PAR_Y duplicates are dropped too.
    """
    ann = pd.read_csv(gdc_tsv_path, sep="\t", comment="#",
                      usecols=["gene_id", "gene_name", "gene_type"])
    # Note: the packaged resources/gene_annotation_gencode_v36.csv also has a
    # 'length' column (from many GDC files), which Step 07 needs for FPKM.
    ann = ann[~ann["gene_id"].str.startswith("N_")]
    ann = ann[~ann["gene_id"].str.endswith("_PAR_Y")]
    ann["gene_id"] = ann["gene_id"].str.replace(VERSION_RE, "", regex=True)
    return ann.drop_duplicates("gene_id").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def _read_table(path: str) -> pd.DataFrame:
    """CSV or TSV, decided by the file's first line."""
    with open(path, "r", encoding="utf-8-sig") as fh:
        first = fh.readline()
    sep = "\t" if first.count("\t") > first.count(",") else ","
    return pd.read_csv(path, sep=sep, encoding="utf-8-sig")


def _keep_highest_total(df: pd.DataFrame, key: str) -> pd.DataFrame:
    """For duplicated keys keep the row with the largest row sum (first one on ties).

    Same rule as create_counts_and_metadata_files in Step 01, written without
    groupby.apply so it behaves the same on every pandas version.
    """
    totals = df.drop(columns=[key]).sum(axis=1)
    keep = totals.groupby(df[key].values).idxmax()
    return df.loc[keep.values]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _check_counts(raw: pd.DataFrame, rep: ValidationReport, allow_round: bool) -> Optional[pd.DataFrame]:
    if raw.shape[1] < 2:
        rep.errors.append("The counts file needs a gene_id column followed by at least one sample column.")
        return None

    raw = raw.rename(columns={raw.columns[0]: "gene_id"})
    raw["gene_id"] = raw["gene_id"].astype(str).str.strip()
    raw = raw[raw["gene_id"].ne("") & ~raw["gene_id"].str.startswith("N_")]
    raw.columns = ["gene_id"] + [str(c).strip() for c in raw.columns[1:]]

    dup_samples = raw.columns[1:][raw.columns[1:].duplicated()].tolist()
    if dup_samples:
        rep.errors.append(f"These sample columns appear more than once: {dup_samples[:10]}")
        return None

    values = raw.iloc[:, 1:].apply(pd.to_numeric, errors="coerce")
    bad_cols = values.columns[values.isna().any()].tolist()
    if bad_cols:
        rep.errors.append(
            f"These sample columns contain empty or non-numeric values: {bad_cols[:10]}")
        return None

    if (values < 0).any().any():
        rep.errors.append("The counts file contains negative values. Raw read counts can't be negative.")
        return None

    non_integer = (values % 1 != 0).any().any()
    if non_integer and not allow_round:
        rep.errors.append(
            "The counts contain decimals. DESeq2 needs raw integer read counts, so TPM, FPKM, "
            "CPM or log values can't be used. If these are estimated counts from Salmon or "
            "RSEM, round them to whole numbers before uploading.")
        return None
    if non_integer:
        rep.warnings.append("Decimal counts were rounded to whole numbers.")
        values = values.round()

    counts = values.astype("int64")
    counts.insert(0, "gene_id", raw["gene_id"].values)
    return counts


def _map_genes(counts: pd.DataFrame, annotation: pd.DataFrame, rep: ValidationReport) -> Optional[pd.DataFrame]:
    ids = counts["gene_id"]
    ensembl_share = ids.str.match(ENSEMBL_RE).mean()
    if ensembl_share > 0.9:
        rep.info["gene_id_type"] = "ensembl"
        counts = counts.assign(gene_id=ids.str.replace(VERSION_RE, "", regex=True))
        known = set(annotation["gene_id"])
        mapped = counts["gene_id"].isin(known)
    elif ensembl_share < 0.1:
        rep.info["gene_id_type"] = "symbol"
        sym_to_id = (annotation.drop_duplicates("gene_name")
                     .set_index("gene_name")["gene_id"])
        mapped_ids = ids.map(sym_to_id)
        mapped = mapped_ids.notna()
        counts = counts.assign(gene_id=mapped_ids.fillna(ids))
    else:
        rep.errors.append(
            "The gene_id column mixes Ensembl IDs and gene symbols. Use one kind for all rows.")
        return None

    frac = float(mapped.mean())
    rep.info["genes_uploaded"] = int(len(counts))
    rep.info["genes_mapped"] = int(mapped.sum())
    if frac < MIN_GENES_MAPPED_FRACTION:
        rep.errors.append(
            f"Only {frac:.0%} of gene IDs match the GENCODE v36 annotation that TCGA uses. "
            "Check that the IDs are human Ensembl gene IDs or HGNC symbols.")
        return None
    if frac < WARN_GENES_MAPPED_FRACTION:
        rep.warnings.append(
            f"{len(counts) - int(mapped.sum())} gene IDs ({1 - frac:.0%}) did not match the "
            "annotation and will be ignored.")

    counts = counts[mapped.values]
    if counts["gene_id"].duplicated().any():
        n = int(counts["gene_id"].duplicated().sum())
        rep.warnings.append(
            f"{n} genes appeared more than once. For each, the row with the highest total count was kept.")
        counts = _keep_highest_total(counts, "gene_id")
    return counts.set_index("gene_id")


def _check_metadata(raw: pd.DataFrame, rep: ValidationReport) -> Optional[pd.DataFrame]:
    cols = {c.strip().lower(): c for c in raw.columns}
    missing = [c for c in ("sample_id", "condition") if c not in cols]
    if missing:
        rep.errors.append(f"The metadata file is missing these columns: {missing}")
        return None

    meta = raw.rename(columns={cols["sample_id"]: "sample_id", cols["condition"]: "condition"})
    if "batch" in cols:
        meta = meta.rename(columns={cols["batch"]: "batch"})
    meta["sample_id"] = meta["sample_id"].astype(str).str.strip()
    meta["condition"] = meta["condition"].astype(str).str.strip().str.lower().map(CONDITION_SYNONYMS)

    bad = raw.loc[meta["condition"].isna(), cols["condition"]].unique().tolist()
    if bad:
        rep.errors.append(f"Condition must be 'tumor' or 'normal'. Found: {bad[:10]}")
        return None
    if meta["sample_id"].duplicated().any():
        rep.errors.append("Some sample_id values appear more than once in the metadata.")
        return None

    keep = ["sample_id", "condition"] + (["batch"] if "batch" in meta.columns else [])
    return meta[keep].set_index("sample_id")


def validate_upload(counts_path: str, metadata_path: str, annotation: pd.DataFrame,
                    *, allow_round: bool = False) -> CustomDataset:
    rep = ValidationReport()
    try:
        raw_counts = _read_table(counts_path)
        raw_meta = _read_table(metadata_path)
    except Exception as exc:
        rep.errors.append(f"Could not read the files: {exc}")
        return CustomDataset(pd.DataFrame(), pd.DataFrame(), rep)

    counts = _check_counts(raw_counts, rep, allow_round)
    meta = _check_metadata(raw_meta, rep)
    if counts is None or meta is None:
        return CustomDataset(pd.DataFrame(), pd.DataFrame(), rep)

    in_counts = set(counts.columns[1:])
    in_meta = set(meta.index)
    only_counts = sorted(in_counts - in_meta)
    only_meta = sorted(in_meta - in_counts)
    if only_counts or only_meta:
        if only_counts:
            rep.errors.append(f"Samples in counts but not in metadata: {only_counts[:10]}")
        if only_meta:
            rep.errors.append(f"Samples in metadata but not in counts: {only_meta[:10]}")
        return CustomDataset(pd.DataFrame(), pd.DataFrame(), rep)

    counts = _map_genes(counts, annotation, rep)
    if counts is None:
        return CustomDataset(pd.DataFrame(), pd.DataFrame(), rep)

    meta = meta.loc[counts.columns]  # same order as the counts columns
    lib = counts.sum(axis=0)
    empty = lib.index[lib == 0].tolist()
    if empty:
        rep.errors.append(f"These samples have zero total counts: {empty[:10]}")

    n_tumor = int((meta["condition"] == "tumor").sum())
    n_normal = int((meta["condition"] == "normal").sum())
    rep.info.update({"samples": int(len(meta)), "tumor_samples": n_tumor,
                     "normal_samples": n_normal,
                     "median_library_size": int(lib.median())})

    if min(n_tumor, n_normal) < MIN_SAMPLES_PER_GROUP_DESEQ2:
        rep.errors.append(
            f"DESeq2 needs at least {MIN_SAMPLES_PER_GROUP_DESEQ2} tumor and "
            f"{MIN_SAMPLES_PER_GROUP_DESEQ2} normal samples. Found {n_tumor} tumor "
            f"and {n_normal} normal.")
    if n_tumor < MIN_TUMOR_SAMPLES_BOOLEAN:
        rep.warnings.append(
            f"Boolean modelling needs at least {MIN_TUMOR_SAMPLES_BOOLEAN} tumor samples to "
            f"learn rules. With {n_tumor}, only the DEG and network steps can run.")
    elif n_tumor < WARN_TUMOR_SAMPLES_BOOLEAN:
        rep.warnings.append(
            f"Only {n_tumor} tumor samples. Boolean rules learned from fewer than "
            f"{WARN_TUMOR_SAMPLES_BOOLEAN} samples may not be reliable.")

    return CustomDataset(counts, meta, rep)


# ---------------------------------------------------------------------------
# Conversion for Step 01 (DESeq2)
# ---------------------------------------------------------------------------

TUMOR_SAMPLE_TYPE = "Primary Tumor"
NORMAL_SAMPLE_TYPE = "Solid Tissue Normal"


def to_processed_df(ds: CustomDataset, annotation: pd.DataFrame) -> pd.DataFrame:
    """Same layout as {project_id}_processed.csv from GDC files.

    Protein-coding genes only, first column gene_name, then one column per
    sample named "{sample_id}_{GDC sample type}".
    """
    ann = annotation.set_index("gene_id")
    pc = ann.index[ann["gene_type"] == "protein_coding"].intersection(ds.counts.index, sort=False)
    df = ds.counts.loc[pc].copy()
    stype = ds.metadata["condition"].map({"tumor": TUMOR_SAMPLE_TYPE, "normal": NORMAL_SAMPLE_TYPE})
    df.columns = [f"{s}_{stype[s]}" for s in df.columns]
    df.insert(0, "gene_name", ann.loc[pc, "gene_name"].values)
    return df.reset_index(drop=True)


def counts_and_metadata(processed_df: pd.DataFrame):
    """Same output as create_counts_and_metadata_files in Step 01.

    Tumour columns become Sample1.k and normal columns Sample2.k, numbered in
    column order, and the metadata rows follow the same order. Duplicate
    gene names keep the row with the highest total. Rows end up sorted by
    gene_name, as groupby does in the original.
    Returns (counts_df, metadata_df, sample_mapping_df).
    """
    rows, mapping = [], {}
    n_t = n_c = 0
    for col in processed_df.columns[1:]:
        if col.endswith("_" + TUMOR_SAMPLE_TYPE):
            n_t += 1
            name, group = f"Sample1.{n_t}", "tumor"
        elif col.endswith("_" + NORMAL_SAMPLE_TYPE):
            n_c += 1
            name, group = f"Sample2.{n_c}", "control"
        else:
            continue
        rows.append([name, group])
        mapping[col] = name

    metadata_df = pd.DataFrame(rows, columns=["Sample", "Group"])
    counts_df = processed_df[["gene_name"] + list(mapping)].rename(columns=mapping)
    counts_df = _keep_highest_total(counts_df, "gene_name")
    counts_df = counts_df.sort_values("gene_name", kind="stable").reset_index(drop=True)

    sample_mapping = pd.DataFrame({
        "internal_name": list(mapping.values()),
        "uploaded_sample_id": [c.rsplit("_", 1)[0] for c in mapping],
        "group": metadata_df["Group"].values,
    })
    return counts_df, metadata_df, sample_mapping


def write_virtual_project(ds: CustomDataset, annotation: pd.DataFrame,
                          output_folder: str, project_id: str) -> Dict[str, str]:
    """Write a project folder shaped like a processed TCGA project.

    Creates Project_{project_id}/ with {project_id}_processed.csv,
    {project_id}_counts.csv and {project_id}_metadata.csv, which is what
    run_DeSeq2_r_script expects, plus {project_id}_sample_mapping.csv so the
    user can trace Sample1.k back to their own IDs.
    """
    import os
    out = os.path.join(output_folder, f"Project_{project_id}")
    os.makedirs(out, exist_ok=True)

    processed = to_processed_df(ds, annotation)
    counts_df, metadata_df, mapping = counts_and_metadata(processed)

    paths = {
        "processed": os.path.join(out, f"{project_id}_processed.csv"),
        "counts": os.path.join(out, f"{project_id}_counts.csv"),
        "metadata": os.path.join(out, f"{project_id}_metadata.csv"),
        "sample_mapping": os.path.join(out, f"{project_id}_sample_mapping.csv"),
    }
    processed.to_csv(paths["processed"], index=False)
    counts_df.to_csv(paths["counts"], index=False)
    metadata_df.to_csv(paths["metadata"], index=False)
    mapping.to_csv(paths["sample_mapping"], index=False)
    return paths


# ---------------------------------------------------------------------------
# Conversion for Step 07
# ---------------------------------------------------------------------------

def boolean_expression_matrix(ds: CustomDataset, annotation: pd.DataFrame) -> pd.DataFrame:
    """Same matrix process_sample_files() builds from GDC files in Step 07.

    Values are FPKM computed the way GDC does it:
        FPKM = count * 1e9 / (protein-coding reads in the sample * gene length)
    Gene lengths come from the 'length' column of the annotation, which was
    derived from GDC's own counts and fpkm_unstranded columns, so the values
    match GDC's FPKM closely. Step 07 normalises with a +0.01 offset, which is
    not scale-free, so matching FPKM (not CPM) matters.

    Tumour samples only, protein-coding genes, duplicate gene names keep the
    row with the largest total, genes sorted by name, then transposed: rows
    P_0, P_1, ... and columns are gene names.
    """
    tumor = ds.metadata.index[ds.metadata["condition"] == "tumor"]
    counts = ds.counts[tumor]
    ann = annotation.set_index("gene_id")
    pc = ann.index[ann["gene_type"] == "protein_coding"].intersection(counts.index, sort=False)
    pc_counts = counts.loc[pc].astype("float64")

    if "length" in ann.columns:
        length = ann.loc[pc, "length"].astype("float64")
        length = length.fillna(ann.loc[ann["gene_type"] == "protein_coding", "length"].median())
    else:  # older annotation without lengths: CPM, close but not identical
        length = pd.Series(1000.0, index=pc)

    fpkm = pc_counts.div(pc_counts.sum(axis=0), axis=1).mul(1e9).div(length.values, axis=0)
    fpkm.columns = [f"P_{i}" for i in range(fpkm.shape[1])]
    fpkm.insert(0, "gene_name", ann.loc[pc, "gene_name"].values)
    fpkm = _keep_highest_total(fpkm.reset_index(drop=True), "gene_name")
    fpkm = fpkm.sort_values("gene_name", kind="stable").set_index("gene_name")

    matrix = fpkm.T
    matrix.columns.name = "gene_name"
    return matrix


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description="Validate a custom counts + metadata upload.")
    ap.add_argument("counts")
    ap.add_argument("metadata")
    ap.add_argument("--annotation", required=True,
                    help="CSV from build_annotation_from_gdc_tsv, or a raw GDC STAR TSV")
    ap.add_argument("--allow-round", action="store_true")
    ap.add_argument("--out", help="folder to write cleaned outputs to")
    a = ap.parse_args()

    if a.annotation.endswith(".tsv"):
        annotation = build_annotation_from_gdc_tsv(a.annotation)
    else:
        annotation = pd.read_csv(a.annotation)

    ds = validate_upload(a.counts, a.metadata, annotation, allow_round=a.allow_round)
    print(json.dumps(ds.report.as_dict(), indent=2))

    if a.out and ds.report.ok:
        import os
        os.makedirs(a.out, exist_ok=True)
        ds.counts.to_csv(f"{a.out}/counts_clean.csv")
        ds.metadata.to_csv(f"{a.out}/metadata_clean.csv")
        print(json.dumps(write_virtual_project(ds, annotation, a.out, "custom_test"), indent=2))
        if ds.report.boolean_allowed:
            boolean_expression_matrix(ds, annotation).to_csv(f"{a.out}/boolean_matrix.csv")
