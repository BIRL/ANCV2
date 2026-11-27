import { ref } from "vue";
import { useRuntimeConfig } from "nuxt/app";

interface ApiError {
  detail: string;
}

import type { ErrorDetails } from "../../../../types/types";

export const useBooleanModellingMethods = () => {
  const modellingMethods = ref<string[]>([]);
  const error = ref<ErrorDetails | null>(null);
  const pending = ref(false);
  const config = useRuntimeConfig();
  const abortController = ref<AbortController | null>(null);

  const cancelRequest = () => {
    if (abortController.value) {
      abortController.value.abort();
      abortController.value = null;
    }
  };

  const fetchModellingMethods = async () => {
    pending.value = true;
    error.value = null;

    // Cancel any existing request
    cancelRequest();

    // Create new abort controller for this request
    abortController.value = new AbortController();

    try {
      const response = await fetch(
        `${config.public.NUXT_PUBLIC_API_HOST}/UI/boolean-modeling-methods/`,
        {
          headers: {
            Accept: "application/json",
          },
          signal: abortController.value.signal,
        }
      );

      if (!response.ok) {
        const errorData = (await response.json()) as ApiError;
        error.value = {
          title: `Error ${response.status}`,
          message: errorData.detail,
        };
        return;
      }

      const data = await response.json();
      modellingMethods.value = (data as string[]) || [];
    } catch (e) {
      // Only set error if it's not an abort error
      if (!(e instanceof Error) || e.name !== "AbortError") {
        error.value = {
          title: "Error",
          message:
            e instanceof Error
              ? e.message
              : "Failed to fetch boolean modelling methods",
        };
      }
    } finally {
      pending.value = false;
      if (abortController.value?.signal.aborted) {
        abortController.value = null;
      }
    }
  };

  return {
    modellingMethods,
    error,
    pending,
    fetchModellingMethods,
    cancelRequest,
  };
};
