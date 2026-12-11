# Uploaded expression data (custom counts + metadata)

Status: frontend done in the flowchart view (`/createNetworkFlow`), backend not built.
Submitting is blocked until `CUSTOM_DATA_BACKEND_READY` in
`constants/customExpressionData.ts` is set to `true`.

## What the user uploads

Templates: `public/templates/counts_template.csv`, `public/templates/metadata_template.csv`.

**counts file** (CSV or TSV)
- First column `gene_id`: Ensembl IDs (with or without version, e.g. `ENSG00000141510.18`) or gene symbols (`TP53`).
- One column per sample. Values are raw integer read counts (not TPM, FPKM or log values).

**metadata file** (CSV or TSV)
- `sample_id`: must match the count column names exactly.
- `condition`: `tumor` or `normal` (case-insensitive; `tumour` accepted).
- `batch`: optional.

## Checks done in the browser (`utilities/customExpressionValidator.ts`)

The backend must repeat these; the browser check is only for fast feedback.

| Check | Result |
|---|---|
| Required columns present | error |
| Sample IDs identical in both files, no duplicates | error |
| Condition is tumor / normal | error |
| Counts are numbers, ≥ 0, whole numbers | error |
| Duplicate genes after removing Ensembl versions | warning (backend adds them together) |
| Sample with all-zero counts | error |
| At least 3 tumor and 3 normal samples (DESeq2) | error |
| Ensembl share between 10% and 90% (mixed IDs) | error |
| Fewer than 1,000 genes | warning |
| Tumor samples < 10 | error (Boolean modelling is required, so the upload can't be used) |
| Tumor samples < 30 | warning (rules may be unreliable) |

Gene-ID mapping (how many genes could not be mapped) can only be checked on the
backend, against the gene reference table. The rules above mirror
`custom_data.py` (`validate_upload`), so a file the browser accepts should only
fail on the backend because of gene mapping (<50% mapped is an error there).

## Request sent to the backend

`POST {NUXT_PUBLIC_API_HOST}/Create-Network/network-create-custom`, `multipart/form-data`:

| Part | Content |
|---|---|
| `payload` | JSON string: the normal create-network payload, plus the fields below |
| `counts_file` | the counts file, unchanged |
| `metadata_file` | the metadata file, unchanged |

Extra payload fields:

```json
{
  "expression_source": "custom",
  "degs_project": "CUSTOM_UPLOAD",
  "boolean_modelling_project": "CUSTOM_UPLOAD",
  "custom_data": {
    "counts_file_name": "counts.csv",
    "metadata_file_name": "metadata.csv",
    "gene_id_type": "ensembl | symbol | mixed",
    "genes": 60660,
    "tumor_samples": 112,
    "normal_samples": 20,
    "used_for_degs": true,
    "used_for_boolean_modelling": true
  }
}
```

`cancer_type` is still sent, because steps 3–8 (mutations, therapies, trials,
signatures) still depend on it. Only DEGs and Boolean modelling use the upload.
TCGA jobs are unchanged and still go to `/Create-Network/network-create` as JSON.

## Backend adapter plan (from the existing pipeline)

- **DESeq2 (STEP_01, R):** the TCGA path feeds the R script raw counts from the
  GDC `unstranded` column, written by `processing_tsv_for_metadata_countsdata.py`.
  Convert the upload into exactly those counts and metadata files (same file
  names, column names and condition labels), so `DeSeq2_Script.R` runs unchanged.
- **Boolean modelling (STEP_07, Python):** the TCGA path builds the sample
  matrix from `fpkm_unstranded`, keyed by `gene_name` and filtered by `gene_type`,
  in `create_sample_matrix.py`. For uploads, compute CPM from the raw counts
  (denominator: reads on protein-coding genes, to match GDC's FPKM), use tumor
  samples only, and write the same `gene_name × P_1..P_n` matrix. Step 07
  min-max scales each gene, which cancels the gene-length factor that separates
  FPKM from CPM.
- **Gene annotation:** map user IDs to `gene_name` / `gene_type` using one GDC
  STAR TSV saved as a reference table (it has `gene_id`, `gene_name`, `gene_type`).
- **Still to decide:** where uploads are stored, how long they are kept, and who
  can access them.
