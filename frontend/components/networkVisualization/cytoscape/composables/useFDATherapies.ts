import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

interface TherapyWithDrugs {
    therapy_category: string
    drug_names: string[]
}

export const useFDATherapies = () => {
    const config = useRuntimeConfig()
    const therapiesWithDrugs = ref<TherapyWithDrugs[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)
    let abortController: AbortController | null = null

    const fetchFDATherapiesWithDrugs = async (cancerType: string) => {
        if (!cancerType) {
            therapiesWithDrugs.value = []
            return
        }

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
                `${config.public.NUXT_PUBLIC_API_HOST}/UI/fda-approved-therapies/?cancer_type=${encodeURIComponent(cancerType)}`,
                {
                    headers: {
                        'Accept': 'application/json',
                    },
                    signal: abortController.signal
                }
            )

            if (!response.ok) {
                throw new Error('Failed to fetch FDA approved therapies')
            }

            const data = await response.json() as TherapyWithDrugs[]
            therapiesWithDrugs.value = data
            return { therapiesWithDrugs: data, error: null }
        } catch (err) {
            // Don't set error if it was an abort error
            if (err instanceof DOMException && err.name === "AbortError") {
                return;
            }

            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch FDA approved therapies'
            error.value = errorMessage
            therapiesWithDrugs.value = []
            return { therapiesWithDrugs: [], error: errorMessage }
        } finally {
            if (abortController?.signal.aborted === false) {
                pending.value = false;
            }
            abortController = null;
        }
    }

    const cancelRequest = () => {
        if (abortController) {
            abortController.abort();
            abortController = null;
            pending.value = false;
        }
    }

    const clearData = () => {
        therapiesWithDrugs.value = []
        error.value = null
    }

    return {
        therapiesWithDrugs,
        error,
        pending,
        fetchFDATherapiesWithDrugs,
        cancelRequest,
        clearData
    }
} 