import { reactive } from "vue";
import {
  validateCustomExpressionData,
  type CustomDataReport,
} from "@/utilities/customExpressionValidator";

/**
 * Holds the user's uploaded counts + metadata files for the flowchart view.
 * Files live here, not in the vee-validate form, because they are not
 * serialisable form values. The page creates one instance and passes it to
 * the custom-data steps.
 */
export interface CustomExpressionDataState {
  countsFile: File | null;
  metadataFile: File | null;
  report: CustomDataReport | null;
  validating: boolean;
  readError: string | null;
}

export const useCustomExpressionData = () => {
  const state = reactive<CustomExpressionDataState>({
    countsFile: null,
    metadataFile: null,
    report: null,
    validating: false,
    readError: null,
  });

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

  const setFile = async (kind: "counts" | "metadata", file: File | null) => {
    if (kind === "counts") state.countsFile = file;
    else state.metadataFile = file;
    await validate();
  };

  const reset = () => {
    state.countsFile = null;
    state.metadataFile = null;
    state.report = null;
    state.validating = false;
    state.readError = null;
  };

  /** Ready = both files present and no validation errors. */
  const isReady = () => !!state.report?.ok;

  return { state, setFile, validate, reset, isReady };
};

export type CustomExpressionData = ReturnType<typeof useCustomExpressionData>;
