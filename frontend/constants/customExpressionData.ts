/**
 * Settings for user-uploaded expression data (counts + metadata) in the
 * flowchart view. See docs/custom-expression-data.md for the full contract.
 */

/**
 * Uploaded data is sent to the server when the user clicks Next on step 2
 * (or step 11). The server validates it against GENCODE and returns a
 * project_id of the form "custom:<id>". That id then goes wherever a TCGA
 * project id normally goes, and the job is submitted to the normal
 * /Create-Network/network-create endpoint.
 */
const DEGS_ROUTER = `/${encodeURIComponent("GDC derived DEGs")}`;
export const CUSTOM_UPLOAD_PATH = `${DEGS_ROUTER}/custom-data/upload`;
export const customUploadDeletePath = (uploadId: string) =>
  `${DEGS_ROUTER}/custom-data/${encodeURIComponent(uploadId)}`;

/** Project ids returned by the upload endpoint start with this prefix. */
export const CUSTOM_PROJECT_PREFIX = "custom:";
export const isCustomProjectId = (id: unknown): boolean =>
  typeof id === "string" && id.startsWith(CUSTOM_PROJECT_PREFIX);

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
