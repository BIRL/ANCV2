<template>
  <div class="rounded-lg border bg-white p-3 shadow-sm">
    <p class="mb-2 text-sm font-medium">{{ heading }}</p>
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
      {{ hint }}
    </p>
  </div>
</template>

<script setup lang="ts">
export type ExpressionSource = "tcga" | "custom";

import { computed } from "vue";

// Steps 2 and 11 each have their own switch. They share one upload, so a
// file uploaded in either step is reused by the other.
const props = defineProps<{ modelValue: ExpressionSource; step: "degs" | "boolean" }>();

const heading = computed(() =>
  props.step === "degs"
    ? "Expression data for differential expression (DEGs)"
    : "Expression data for Boolean modelling"
);
const hint = computed(() => {
  if (props.modelValue === "tcga")
    return "A TCGA project from the Genomic Data Commons is used for this step.";
  return props.step === "degs"
    ? "DESeq2 runs on your uploaded counts, tumor vs normal. The cancer type still drives steps 3–8."
    : "Rules are learned from the tumor samples in your upload. This needs at least 10 tumor samples.";
});
const emit = defineEmits<{
  (e: "update:modelValue", value: ExpressionSource): void;
}>();

const options: { value: ExpressionSource; label: string }[] = [
  { value: "tcga", label: "TCGA (GDC)" },
  { value: "custom", label: "Upload my own data" },
];
</script>
