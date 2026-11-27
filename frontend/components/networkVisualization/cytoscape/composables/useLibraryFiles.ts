import { ref } from 'vue'
import type { Ref } from 'vue'
import { useRuntimeConfig } from 'nuxt/app'

export const useLibraryFiles = (selectedLibrary: Ref<string | null>) => {
    const config = useRuntimeConfig()
    const libraryFiles = ref<string[]>([])
    const error = ref<string | null>(null)
    const pending = ref(false)

    const fetchLibraryFiles = async (library: string) => {
        if (!library) {
            libraryFiles.value = []
            error.value = null
            return { libraryFiles: [], error: null }
        }

        try {
            pending.value = true
            const response = await fetch(`${config.public.NUXT_PUBLIC_API_HOST}/UI/library-files/${library.toLowerCase()}`, {
                headers: {
                    'Accept': 'application/json',
                }
            })
            
            if (!response.ok) {
                throw new Error(`Failed to fetch library files for ${library}`)
            }
            
            const data = await response.json() as string[]
            libraryFiles.value = data
            error.value = null
            return { libraryFiles: data, error: null }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : `Failed to fetch library files for ${library}`
            error.value = errorMessage
            libraryFiles.value = []
            return { libraryFiles: [], error: errorMessage }
        } finally {
            pending.value = false
        }
    }

    return {
        libraryFiles,
        error,
        pending,
        fetchLibraryFiles
    }
} 