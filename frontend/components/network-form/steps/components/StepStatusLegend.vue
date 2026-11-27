<template>
  <div class="mb-6 p-4 bg-gray-50 rounded-lg border">
    <h4 class="font-medium text-sm mb-3">Step Status Legend:</h4>
    <div class="flex flex-wrap gap-4 text-xs">
      <div class="flex items-center gap-2">
        <span
          class="w-4 h-4 rounded-full bg-blue-100 border-2 border-blue-400 text-green-700 flex items-center justify-center text-xs"
        >
          1
        </span>
        <span>Completed (green text)</span>
      </div>
      <div class="flex items-center gap-2">
        <span class="text-red-500 font-medium">− Step Skipped</span>
        <span>(shown in step content)</span>
      </div>
      <div class="flex items-center gap-2">
        <span
          class="w-4 h-4 rounded-full bg-blue-50 border-2 border-blue-200 text-gray-600 flex items-center justify-center text-xs"
        >
          1
        </span>
        <span>Pending</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
// No props or logic needed for this simple component
</script>
