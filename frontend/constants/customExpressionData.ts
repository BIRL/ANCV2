/**
 * Settings for user-uploaded expression data (counts + metadata) in the
 * flowchart view. See docs/custom-expression-data.md for the full contract.
 */

/** Marker sent as degs_project / boolean_modelling_project for uploaded data. */
export const CUSTOM_PROJECT_ID = "CUSTOM_UPLOAD";

/**
 * The backend endpoint for uploaded data does not exist yet.
 * Flip this to true once POST {API}/Create-Network/network-create-custom works.
 * Until then, the flow view lets users upload and validate, but blocks submit.
 */
export const CUSTOM_DATA_BACKEND_READY = false;
export const CUSTOM_DATA_ENDPOINT = "/Create-Network/network-create-custom";

/** Allowed condition labels (case-insensitive) and what they map to. */
export const CONDITION_ALIASES: Record<string, "tumor" | "normal"> = {
  tumor: "tumor",
  tumour: "tumor",
  normal: "normal",
};

/** DESeq2 needs replicates in both groups. */
export const MIN_SAMPLES_PER_CONDITION = 3;

/**
 * Boolean modelling learns rules from tumour samples only.
 * PLACEHOLDER numbers: agree the final values with Sir.
 */
export const BOOLEAN_MIN_TUMOR_SAMPLES_BLOCK = 10;
export const BOOLEAN_MIN_TUMOR_SAMPLES_WARN = 30;

/** Files above this size are parsed in the browser but may be slow. */
export const LARGE_FILE_WARN_BYTES = 200 * 1024 * 1024;

export const COUNTS_TEMPLATE_URL = "/templates/counts_template.csv";
export const METADATA_TEMPLATE_URL = "/templates/metadata_template.csv";
