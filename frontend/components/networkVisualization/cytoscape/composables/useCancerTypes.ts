import { ref } from 'vue'
import { useRuntimeConfig } from '#app'

interface CancerTypesResponse {
    cancer_types: string[]
}

export const useCancerTypes = () => {
    const config = useRuntimeConfig()
    const cancerTypes = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchCancerTypes = async () => {
        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/fetch-cancer-types/`, {
                headers: {
                    'Accept': 'application/json',
                }
            })
            
            if (!response.ok) {
                throw new Error('Failed to fetch cancer types')
            }
            
            const data = await response.json() as CancerTypesResponse
            cancerTypes.value = data.cancer_types
            error.value = null
            return { cancerTypes: data.cancer_types, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch cancer types'
            error.value = errorMessage
            cancerTypes.value = []
            return { cancerTypes: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        cancerTypes,
        error,
        pending,
        fetchCancerTypes
    }
} 