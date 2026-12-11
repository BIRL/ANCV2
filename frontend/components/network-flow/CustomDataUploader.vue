<template>
  <div class="space-y-4">
    <!-- Templates -->
    <div class="rounded-md border bg-slate-50 px-4 py-3 text-sm">
      <p class="font-medium">Start from the templates</p>
      <p class="text-muted-foreground">
        Counts: one row per gene, first column <code>gene_id</code> (Ensembl ID
        or gene symbol), then one column per sample with raw integer counts.
        Metadata: <code>sample_id</code> and <code>condition</code> (<code
          >tumor</code
        >
        or <code>normal</code>). Sample IDs must match the count column names
        exactly.
      </p>
      <div class="mt-2 flex flex-wrap gap-4">
        <a
          :href="COUNTS_TEMPLATE_URL"
          download
          class="text-primary hover:underline"
        >
          Download counts template
        </a>
        <a
          :href="METADATA_TEMPLATE_URL"
          download
          class="text-primary hover:underline"
        >
          Download metadata template
        </a>
      </div>
    </div>

    <!-- File inputs -->
    <div class="grid gap-4 sm:grid-cols-2">
      <label class="block space-y-1">
        <span class="text-sm font-medium">Count data (.csv or .tsv)</span>
        <input
          type="file"
          accept=".csv,.tsv,.txt"
          class="block w-full text-sm file:mr-3 file:rounded-md file:border file:bg-white file:px-3 file:py-1.5"
          @change="onFile('counts', $event)"
        />
        <span
          v-if="data.state.countsFile"
          class="block text-xs text-muted-foreground"
        >
          {{ data.state.countsFile.name }} ·
          {{ formatSize(data.state.countsFile.size) }}
        </span>
      </label>
      <label class="block space-y-1">
        <span class="text-sm font-medium">Metadata (.csv or .tsv)</span>
        <input
          type="file"
          accept=".csv,.tsv,.txt"
          class="block w-full text-sm file:mr-3 file:rounded-md file:border file:bg-white file:px-3 file:py-1.5"
          @change="onFile('metadata', $event)"
        />
        <span
          v-if="data.state.metadataFile"
          class="block text-xs text-muted-foreground"
        >
          {{ data.state.metadataFile.name }}
        </span>
      </label>
    </div>

    <p v-if="largeFile" class="text-xs text-amber-700">
      This file is large, so checking it in the browser may take a moment.
    </p>

    <!-- Result -->
    <div
      v-if="data.state.validating"
      class="text-sm text-muted-foreground animate-pulse"
    >
      Checking your files…
    </div>
    <p v-else-if="data.state.readError" class="text-sm text-red-600">
      {{ data.state.readError }}
    </p>
    <div v-else-if="report" class="space-y-3">
      <div
        v-if="report.summary"
        :class="[
          'rounded-md border px-4 py-3 text-sm',
          report.ok
            ? 'border-emerald-200 bg-emerald-50'
            : 'border-gray-200 bg-white',
        ]"
      >
        <p class="font-medium">
          {{
            report.ok
              ? "Files look good."
              : "Files read, but there are problems."
          }}
        </p>
        <p class="text-muted-foreground">
          {{ report.summary.genes.toLocaleString() }} genes ·
          {{ report.summary.samples }} samples ({{
            report.summary.tumorSamples
          }}
          tumor, {{ report.summary.normalSamples }} normal) · gene IDs:
          {{ geneIdLabel }}
        </p>
      </div>
      <ul
        v-if="report.errors.length"
        class="list-disc space-y-1 rounded-md border border-red-200 bg-red-50 py-3 pl-8 pr-4 text-sm text-red-700"
      >
        <li v-for="e in report.errors" :key="e">{{ e }}</li>
      </ul>
      <ul
        v-if="report.warnings.length"
        class="list-disc space-y-1 rounded-md border border-amber-200 bg-amber-50 py-3 pl-8 pr-4 text-sm text-amber-800"
      >
        <li v-for="w in report.warnings" :key="w">{{ w }}</li>
      </ul>
    </div>
    <p v-else class="text-sm text-muted-foreground">
      Choose both files to check them.
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { CustomExpressionData } from "@/composables/useCustomExpressionData";
import {
  COUNTS_TEMPLATE_URL,
  METADATA_TEMPLATE_URL,
  LARGE_FILE_WARN_BYTES,
} from "@/constants/customExpressionData";

const props = defineProps<{ data: CustomExpressionData }>();

const report = computed(() => props.data.state.report);

const largeFile = computed(
  () => (props.data.state.countsFile?.size ?? 0) > LARGE_FILE_WARN_BYTES
);

const geneIdLabel = computed(() => {
  const s = report.value?.summary;
  if (!s) return "";
  if (s.geneIdType === "ensembl")
    return s.ensemblWithVersion > 0
      ? "Ensembl (versions will be removed)"
      : "Ensembl";
  if (s.geneIdType === "symbol") return "gene symbols";
  return "mixed";
});

const formatSize = (bytes: number) =>
  bytes > 1024 * 1024
    ? `${(bytes / 1024 / 1024).toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`;

const onFile = (kind: "counts" | "metadata", event: Event) => {
  const input = event.target as HTMLInputElement;
  props.data.setFile(kind, input.files?.[0] ?? null);
};
</script>
