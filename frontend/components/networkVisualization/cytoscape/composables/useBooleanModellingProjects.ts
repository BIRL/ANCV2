import { ref } from "vue";
import { useRuntimeConfig } from "nuxt/app";
import type { ErrorDetails, ApiError } from "@/types/errors";

export interface BooleanProject {
  project_id: string;
  tumor_samples: number;
}

export const useBooleanModellingProjects = () => {
  const booleanModellingProjects = ref<BooleanProject[]>([]);
  const error = ref<ErrorDetails | null>(null);
  const pending = ref(false);
  const config = useRuntimeConfig();
  let abortController: AbortController | null = null;

  const fetchBooleanModellingProjects = async (cancerType: string) => {
    // Abort any existing request
    if (abortController) {
      abortController.abort();
    }

    // Create new abort controller for this request
    abortController = new AbortController();
    pending.value = true;
    error.value = null;

    try {
      const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/boolean-modeling-projects/?cancer_type=${encodeURIComponent( cancerType)}`,
        { signal: abortController.signal }
      );

      if (!response.ok) {
        const errorData = (await response.json()) as ApiError;
        error.value = {
          title: `Error ${response.status}`,
          message: errorData.detail,
        };

        return;
      }
      
      booleanModellingProjects.value =
        (await response.json()) as BooleanProject[];
    } catch (e) {
      // Don't set error if it was an abort error
      if (e instanceof DOMException && e.name === "AbortError") {
        return;
      }

      error.value = {
        title: "Error",
        message:
          e instanceof Error
            ? e.message
            : "Failed to fetch boolean modeling projects",
      };
    } finally {
      if (abortController?.signal.aborted === false) {
        pending.value = false;
      }
      abortController = null;
    }
  };

  const cancelRequest = () => {
    if (abortController) {
      abortController.abort();
      abortController = null;
      pending.value = false;
    }
  };

  return {
    booleanModellingProjects,
    error,
    pending,
    fetchBooleanModellingProjects,
    cancelRequest,
  };
};
