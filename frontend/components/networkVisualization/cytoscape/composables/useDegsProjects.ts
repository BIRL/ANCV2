import { ref } from "vue";
import { useRuntimeConfig } from "nuxt/app";

export interface DegsProject {
  project_id: string;
  tumor_samples: number;
  normal_samples: number;
}

export interface ApiError {
  detail: string;
}

import type { ErrorDetails } from "../../../../types/types";

export const useDegsProjects = () => {
  const degsProjects = ref<DegsProject[]>([]);
  const error = ref<ErrorDetails | null>(null);
  const pending = ref(false);
  const config = useRuntimeConfig();
  let abortController: AbortController | null = null;

  const fetchDegsProjects = async (cancerType: string) => {
    // Abort any existing request
    if (abortController) {
      abortController.abort();
    }

    // Create new abort controller for this request
    abortController = new AbortController();
    pending.value = true;
    error.value = null;

    try {
      const response = await fetch(
        `${config.public.NUXT_PUBLIC_API_HOST
        }/UI/get-degs-project-folders/?cancer_type=${encodeURIComponent(
          cancerType
        )}`,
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
      degsProjects.value = (await response.json()) as DegsProject[];
    } catch (e) {
      // Don't set error if it was an abort error
      if (e instanceof DOMException && e.name === "AbortError") {
        return;
      }

      error.value = {
        title: "Error",
        message:
          e instanceof Error ? e.message : "Failed to fetch DEGs projects",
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
    degsProjects,
    error,
    pending,
    fetchDegsProjects,
    cancelRequest,
  };
};
