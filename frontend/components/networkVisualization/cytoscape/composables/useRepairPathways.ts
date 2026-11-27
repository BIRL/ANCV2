import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

interface RepairPathwaysResponse {
    repair_pathways: string[]
}

export const useRepairPathways = () => {
    const config = useRuntimeConfig()
    const repairPathways = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchRepairPathways = async () => {
        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/repair-pathways/`, {
                headers: {
                    'Accept': 'application/json',
                }
            })
            
            if (!response.ok) {
                throw new Error('Failed to fetch repair pathways')
            }
            
            const data = await response.json() as RepairPathwaysResponse
            repairPathways.value = data.repair_pathways
            error.value = null
            return { repairPathways: data.repair_pathways, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch repair pathways'
            error.value = errorMessage
            repairPathways.value = []
            return { repairPathways: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        repairPathways,
        error,
        pending,
        fetchRepairPathways
    }
}