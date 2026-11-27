import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

export const useSignatureGenes = () => {
    const config = useRuntimeConfig()
    const signatureGenes = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchSignatureGenes = async () => {
        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/signatures-gene-types/`, {
                headers: {
                    'Accept': 'application/json',
                }
            })
            
            if (!response.ok) {
                throw new Error('Failed to fetch signature genes')
            }
            
            const data = await response.json() as string[]
            signatureGenes.value = data
            error.value = null
            return { signatureGenes: data, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch signature genes'
            error.value = errorMessage
            signatureGenes.value = []
            return { signatureGenes: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        signatureGenes,
        error,
        pending,
        fetchSignatureGenes
    }
} 