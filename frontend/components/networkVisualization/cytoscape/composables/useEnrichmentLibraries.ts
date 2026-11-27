import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

export const useEnrichmentLibraries = () => {
    const config = useRuntimeConfig()
    const enrichmentLibraries = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchEnrichmentLibraries = async () => {
        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/enrichment-libraries/`, {
                headers: {
                    'Accept': 'application/json',
                }
            })
            
            if (!response.ok) {
                throw new Error('Failed to fetch enrichment libraries')
            }
            
            const data = await response.json() as string[]
            enrichmentLibraries.value = data
            error.value = null
            return { enrichmentLibraries: data, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch enrichment libraries'
            error.value = errorMessage
            enrichmentLibraries.value = []
            return { enrichmentLibraries: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        enrichmentLibraries,
        error,
        pending,
        fetchEnrichmentLibraries
    }
} 