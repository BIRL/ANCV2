import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

export const useGeneTypes = () => {
    const config = useRuntimeConfig()
    const geneTypes = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchGeneTypes = async () => {
        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/gene-types/`, {
                headers: {
                    'Accept': 'application/json',
                }
            })
            
            if (!response.ok) {
                throw new Error('Failed to fetch gene types')
            }
            
            const data = await response.json() as string[]
            geneTypes.value = data
            error.value = null
            return { geneTypes: data, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch gene types'
            error.value = errorMessage
            geneTypes.value = []
            return { geneTypes: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        geneTypes,
        error,
        pending,
        fetchGeneTypes
    }
} 