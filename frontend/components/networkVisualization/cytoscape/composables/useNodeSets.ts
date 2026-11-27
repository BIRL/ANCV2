import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

export function useNodeSets() {
    const nodeSets = ref<string[]>([])
    const error = ref<Error | null>(null)
    const pending = ref(false)
    const config = useRuntimeConfig()

    const fetchNodeSets = async () => {
        pending.value = true
        error.value = null
        try {
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/node-sets-to-enrich`)
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`)
            }
            nodeSets.value = await response.json()
        } catch (e) {
            error.value = e instanceof Error ? e : new Error('An error occurred while fetching node sets')
            console.error('Error fetching node sets:', e)
        } finally {
            pending.value = false
        }
    }

    return {
        nodeSets,
        error,
        pending,
        fetchNodeSets
    }
} 