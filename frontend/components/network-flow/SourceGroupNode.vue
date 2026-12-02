<template>
  <div
    :class="[
      'h-full w-full rounded-xl border-2 border-dashed',
      data.activeCount > 0
        ? 'border-emerald-300 bg-emerald-50/40'
        : 'border-amber-300 bg-amber-50/40',
    ]"
  >
    <Handle type="target" :position="Position.Left" :connectable="false" />
    <div class="px-4 pt-3">
      <div class="text-sm font-semibold text-gray-900">Node sources</div>
      <div
        :class="[
          'text-xs',
          data.activeCount > 0 ? 'text-emerald-700' : 'text-amber-700',
        ]"
      >
        {{ data.activeCount }} of {{ data.total }} on · at least 1 required
      </div>
    </div>
    <Handle type="source" :position="Position.Right" :connectable="false" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from "@vue-flow/core";

defineProps<{
  id: string;
  data: { activeCount: number; total: number };
}>();
</script>
