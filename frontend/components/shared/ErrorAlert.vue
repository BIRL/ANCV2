<template>
    <Alert v-if="error" class="space-y-1" variant="destructive">
        <div class="flex items-start gap-2 space-y-1">
            <Icon name="lucide:alert-circle" class="w-5 h-5" />
            <AlertTitle>{{ title }}</AlertTitle>
        </div>
        <AlertDescription>
            {{ error }}
        </AlertDescription>
    </Alert>
</template>

<script setup lang="ts">
import {
    Alert,
    AlertDescription,
    AlertTitle,
} from '~/components/ui/alert'

defineProps<{
    error: string | null
    title?: string
}>()
</script>