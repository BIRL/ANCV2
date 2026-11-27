import { ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

interface ClinicalTrialsResponse {
    trial_phases: string[]
}

export const useClinicalTrials = () => {
    const config = useRuntimeConfig()
    const trialPhases = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchTrialPhases = async () => {
        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/clinical-trial-phases/`, {
                headers: {
                    'Accept': 'application/json',
                }
            })

            if (!response.ok) {
                throw new Error('Failed to fetch clinical trial phases')
            }

            const data = await response.json() as ClinicalTrialsResponse
            trialPhases.value = data.trial_phases
            error.value = null
            return { trialPhases: data.trial_phases, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch clinical trial phases'
            error.value = errorMessage
            trialPhases.value = []
            return { trialPhases: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        trialPhases,
        error,
        pending,
        fetchTrialPhases
    }
}