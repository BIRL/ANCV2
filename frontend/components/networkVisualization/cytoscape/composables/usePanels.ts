import { ref, readonly } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

export const usePanels = () => {
    const config = useRuntimeConfig()
    const panels = ref<string[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)
    let abortController: AbortController | null = null

    // Cache for panels by cancer type
    const panelsCache = ref<Record<string, string[]>>({})

    const fetchPanels = async (cancerType: string) => {
        if (!cancerType) {
            panels.value = []
            return
        }

        // Check cache first
        if (panelsCache.value[cancerType]) {
            panels.value = panelsCache.value[cancerType]
            return
        }

        // Abort any existing request
        if (abortController) {
            abortController.abort()
        }

        // Create new abort controller for this request
        abortController = new AbortController()
        pending.value = true
        error.value = null

        try {
            const response = await fetch(
                `${config.public.NUXT_PUBLIC_API_HOST}/UI/cancer-panel-companies/?cancer_type=${encodeURIComponent(cancerType)}`,
                {
                    headers: {
                        'Accept': 'application/json',
                    },
                    signal: abortController.signal
                }
            )

            if (!response.ok) {
                throw new Error('Failed to fetch panel companies')
            }

            const data = await response.json() as string[]
            panels.value = data || []

            // Cache the result
            panelsCache.value[cancerType] = panels.value

        } catch (err) {
            // Don't set error if it was an abort error
            if (err instanceof DOMException && err.name === "AbortError") {
                return
            }

            console.error('Error fetching panels:', err)
            error.value = 'Failed to fetch panel companies'
            panels.value = []
        } finally {
            if (abortController?.signal.aborted === false) {
                pending.value = false
            }
            abortController = null
        }
    }

    const cancelRequest = () => {
        if (abortController) {
            abortController.abort()
            abortController = null
            pending.value = false
        }
    }

    const clearCache = () => {
        panelsCache.value = {}
    }

    const clearData = () => {
        panels.value = []
        error.value = null
    }

    return {
        panels: readonly(panels),
        pending: readonly(pending),
        error: readonly(error),
        fetchPanels,
        cancelRequest,
        clearCache,
        clearData
    }
} 