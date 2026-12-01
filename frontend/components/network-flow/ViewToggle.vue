<template>
  <div
    v-if="enabled"
    class="inline-flex items-center rounded-lg border bg-white p-1 text-sm shadow-sm"
    role="group"
    aria-label="Create network view"
  >
    <NuxtLink
      to="/createNetwork"
      :class="[
        'rounded-md px-3 py-1.5 font-medium transition-colors',
        current === 'classic'
          ? 'bg-primary text-primary-foreground'
          : 'text-gray-600 hover:bg-gray-100',
      ]"
    >
      Step-by-step form
    </NuxtLink>
    <NuxtLink
      to="/createNetworkFlow"
      :class="[
        'rounded-md px-3 py-1.5 font-medium transition-colors',
        current === 'flow'
          ? 'bg-primary text-primary-foreground'
          : 'text-gray-600 hover:bg-gray-100',
      ]"
    >
      Flowchart <span class="ml-1 text-xs opacity-75">beta</span>
    </NuxtLink>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useRuntimeConfig } from "nuxt/app";

// Renders nothing unless the flow-builder feature flag is on.
// Flag: NUXT_PUBLIC_ENABLE_FLOW_BUILDER=true
defineProps<{ current: "classic" | "flow" }>();

const config = useRuntimeConfig();
const enabled = computed(() => !!config.public.enableFlowBuilder);
</script>
