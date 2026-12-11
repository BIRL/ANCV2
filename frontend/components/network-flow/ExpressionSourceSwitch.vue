<template>
  <div class="rounded-lg border bg-white p-3 shadow-sm">
    <p class="mb-2 text-sm font-medium">Expression data for DEGs and Boolean modelling</p>
    <div class="inline-flex rounded-md border bg-slate-50 p-1 text-sm" role="radiogroup">
      <button
        v-for="option in options"
        :key="option.value"
        type="button"
        role="radio"
        :aria-checked="modelValue === option.value"
        :class="[
          'rounded px-3 py-1.5 font-medium transition-colors',
          modelValue === option.value
            ? 'bg-primary text-primary-foreground'
            : 'text-gray-600 hover:bg-white',
        ]"
        @click="emit('update:modelValue', option.value)"
      >
        {{ option.label }}
      </button>
    </div>
    <p class="mt-2 text-xs text-muted-foreground">
      {{
        modelValue === "custom"
          ? "Your uploaded counts are used for both DEGs and Boolean modelling. The cancer type still drives steps 3–8."
          : "TCGA data from the Genomic Data Commons is used for DEGs and Boolean modelling."
      }}
    </p>
  </div>
</template>

<script setup lang="ts">
export type ExpressionSource = "tcga" | "custom";

defineProps<{ modelValue: ExpressionSource }>();
const emit = defineEmits<{
  (e: "update:modelValue", value: ExpressionSource): void;
}>();

const options: { value: ExpressionSource; label: string }[] = [
  { value: "tcga", label: "TCGA (GDC)" },
  { value: "custom", label: "Upload my own data" },
];
</script>
