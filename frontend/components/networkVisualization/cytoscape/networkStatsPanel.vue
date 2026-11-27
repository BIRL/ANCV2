<template>
  <div class="m-1 p-1 absolute top-0 right-0 bg-white/80 border rounded-lg shadow">
      <div class="flex flex-row gap-2">
        <div class="flex items-center gap-2">
          <span class="font-semibold">Nodes:</span>
          <span class="bg-blue-100 text-blue-800 text-xs font-medium px-2.5 py-0.5 rounded-full">
            {{ totalNodes }}
          </span>
        </div>
        <div class="flex items-center gap-2">
          <span class="font-semibold">Edges:</span>
          <span class="bg-blue-100 text-blue-800 text-xs font-medium px-2.5 py-0.5 rounded-full">
            {{ totalEdges }}
          </span>
        </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  networkData: {
    type: Object,
    required: true,
    default: () => ({ nodes: [], edges: [] })
  }
});

const totalNodes = computed(() => props.networkData.nodes?.length || 0);
const totalEdges = computed(() => props.networkData.edges?.length || 0);
</script> 