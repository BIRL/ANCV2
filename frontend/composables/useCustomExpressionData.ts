import { reactive } from "vue";
import { useRuntimeConfig } from "nuxt/app";
import {
  validateCustomExpressionData,
  type CustomDataReport,
} from "@/utilities/customExpressionValidator";
import {
  CUSTOM_UPLOAD_PATH,
  customUploadDeletePath,
} from "@/constants/customExpressionData";

/**
 * Shared state for the user's uploaded counts + metadata (flowchart view).
 * Steps 2 and 11 both read and write this one object.
 *
 * Two checks:
 *  1. report: the browser's quick check, run as soon as both files are chosen.
 *  2. server: the real check, run by uploading when the user clicks Next.
 *     Only the server can map gene IDs to GENCODE, so its answer decides.
 */

/** Same shape as ValidationReport.as_dict() in custom_data.py. */
export interface ServerReport {
  ok: boolean;
  boolean_allowed: boolean;
  errors: string[];
  warnings: string[];
  info: Record<string, unknown>;
}

export interface UploadResult {
  project_id: string;
  upload_id: string;
  tumor_samples: number;
  normal_samples: number;
  boolean_allowed: boolean;
  report: ServerReport;
}

export interface CustomExpressionDataState {
  countsFile: File | null;
  metadataFile: File | null;
  report: CustomDataReport | null; // browser check
  validating: boolean;
  readError: string | null;

  uploading: boolean;
  uploadError: string | null; // network / 5xx problems
  serverReport: ServerReport | null; // from a 422 or a successful upload
  upload: UploadResult | null; // set only after a successful upload
  uploadedKey: string | null; // which file pair `upload` belongs to
}

const fileKey = (f: File) => `${f.name}|${f.size}|${f.lastModified}`;

export const useCustomExpressionData = () => {
  const config = useRuntimeConfig();
  const api = (path: string) => `${config.public.NUXT_PUBLIC_API_HOST}${path}`;

  const state = reactive<CustomExpressionDataState>({
    countsFile: null,
    metadataFile: null,
    report: null,
    validating: false,
    readError: null,
    uploading: false,
    uploadError: null,
    serverReport: null,
    upload: null,
    uploadedKey: null,
  });

  const currentKey = () =>
    state.countsFile && state.metadataFile
      ? `${fileKey(state.countsFile)}::${fileKey(state.metadataFile)}`
      : null;

  const validate = async () => {
    if (!state.countsFile || !state.metadataFile) {
      state.report = null;
      return;
    }
    state.validating = true;
    state.readError = null;
    try {
      const [countsText, metadataText] = await Promise.all([
        state.countsFile.text(),
        state.metadataFile.text(),
      ]);
      state.report = validateCustomExpressionData(countsText, metadataText);
    } catch (e) {
      state.report = null;
      state.readError =
        e instanceof Error ? e.message : "Could not read the selected files.";
    } finally {
      state.validating = false;
    }
  };

  /** Best-effort clean-up of an upload the user replaced. */
  const deleteUpload = (uploadId: string) => {
    fetch(api(customUploadDeletePath(uploadId)), { method: "DELETE" }).catch(
      () => undefined
    );
  };

  const setFile = async (kind: "counts" | "metadata", file: File | null) => {
    if (kind === "counts") state.countsFile = file;
    else state.metadataFile = file;

    // New files mean the old upload no longer matches what the user sees.
    if (state.upload && currentKey() !== state.uploadedKey) {
      deleteUpload(state.upload.upload_id);
      state.upload = null;
      state.uploadedKey = null;
    }
    state.serverReport = null;
    state.uploadError = null;
    await validate();
  };

  /**
   * Upload the current file pair once. Calling it again with the same files
   * returns the existing upload instead of sending them again.
   */
  const ensureUploaded = async (): Promise<UploadResult | null> => {
    const key = currentKey();
    if (!key || !state.countsFile || !state.metadataFile) return null;
    if (state.upload && state.uploadedKey === key) return state.upload;
    if (state.uploading) return null;

    state.uploading = true;
    state.uploadError = null;
    state.serverReport = null;
    try {
      const body = new FormData();
      body.append("counts_file", state.countsFile);
      body.append("metadata_file", state.metadataFile);
      // No Content-Type header: the browser adds the multipart boundary.
      const res = await fetch(api(CUSTOM_UPLOAD_PATH), { method: "POST", body });
      const json = await res.json().catch(() => ({}));

      if (res.status === 422) {
        state.serverReport = (json?.report as ServerReport) ?? null;
        if (!state.serverReport) state.uploadError = json?.detail ?? "The server rejected the files.";
        return null;
      }
      if (!res.ok) {
        state.uploadError =
          typeof json?.detail === "string" ? json.detail : `Upload failed (${res.status}).`;
        return null;
      }

      // The user may have picked other files while this was uploading.
      if (currentKey() !== key) {
        deleteUpload((json as UploadResult).upload_id);
        return null;
      }
      state.upload = json as UploadResult;
      state.uploadedKey = key;
      state.serverReport = state.upload.report ?? null;
      return state.upload;
    } catch (e) {
      state.uploadError =
        e instanceof Error ? `Upload failed: ${e.message}` : "Upload failed.";
      return null;
    } finally {
      state.uploading = false;
    }
  };

  /** Forget the files. The upload itself is kept, because a submitted job may use it. */
  const reset = () => {
    state.countsFile = null;
    state.metadataFile = null;
    state.report = null;
    state.validating = false;
    state.readError = null;
    state.uploading = false;
    state.uploadError = null;
    state.serverReport = null;
    state.upload = null;
    state.uploadedKey = null;
  };

  /** Browser check passed (the server has not necessarily seen the files yet). */
  const isReady = () => !!state.report?.ok;
  /** The server accepted exactly the files currently selected. */
  const isUploaded = () => !!state.upload && state.uploadedKey === currentKey();

  return { state, setFile, validate, ensureUploaded, reset, isReady, isUploaded };
};

export type CustomExpressionData = ReturnType<typeof useCustomExpressionData>;
