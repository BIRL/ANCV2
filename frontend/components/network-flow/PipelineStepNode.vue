<template>
  <div
    :class="[
      'rounded-lg border-2 bg-white shadow-sm transition-colors select-none',
      data.locked ? 'cursor-default' : 'cursor-pointer',
      data.kind === 'source' ? 'w-[250px] px-3 py-2' : 'w-[210px] px-3 py-3',
      statusStyle.card,
      data.isActive ? 'ring-2 ring-primary ring-offset-2' : '',
    ]"
  >
    <Handle
      v-if="data.kind !== 'input' && data.kind !== 'source'"
      type="target"
      :position="Position.Left"
      :connectable="false"
    />

    <div class="flex items-center gap-2">
      <span
        :class="[
          'flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-semibold',
          statusStyle.badge,
        ]"
      >
        {{ data.number }}
      </span>
      <span
        :class="[
          'flex-1 text-sm font-medium leading-tight',
          data.status === 'off' ? 'text-gray-400' : 'text-gray-900',
        ]"
      >
        {{ data.title }}
      </span>
      <Switch
        v-if="data.skippable"
        :checked="data.status === 'on'"
        :disabled="data.locked"
        :aria-label="`Turn ${data.title} on or off`"
        @click.stop
        @update:checked="onToggle"
      />
    </div>

    <div class="mt-1 flex items-center gap-2 pl-8">
      <span :class="['text-[11px] font-medium uppercase tracking-wide', statusStyle.label]">
        {{ statusLabel }}
      </span>
      <span
        v-if="data.summary && data.status === 'on'"
        class="truncate text-[11px] text-gray-500"
        :title="data.summary"
      >
        · {{ data.summary }}
      </span>
    </div>

    <Handle
      v-if="data.kind !== 'source' && data.number !== 13"
      type="source"
      :position="Position.Right"
      :connectable="false"
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { Handle, Position } from "@vue-flow/core";
import { Switch } from "@/components/ui/switch";

export type PipelineNodeStatus = "on" | "off" | "todo";

export interface PipelineStepNodeData {
  number: number;
  title: string;
  kind: "input" | "source" | "refine" | "core" | "finish";
  skippable: boolean;
  status: PipelineNodeStatus;
  summary?: string;
  isActive?: boolean;
  /** True after the job is submitted: the graph becomes read-only. */
  locked?: boolean;
}

const props = defineProps<{
  id: string;
  data: PipelineStepNodeData;
}>();

const emit = defineEmits<{
  (e: "turn-on", stepNumber: number): void;
  (e: "turn-off", stepNumber: number): void;
}>();

const onToggle = (checked: boolean) => {
  if (checked) emit("turn-on", props.data.number);
  else emit("turn-off", props.data.number);
};

const statusLabel = computed(() => {
  if (props.data.number === 13)
    return props.data.status === "on" ? "Submitted" : "Final check";
  if (props.data.status === "on") return "On";
  if (props.data.status === "todo") return "Needs setup";
  return props.data.skippable ? "Off" : "Not set";
});

const statusStyle = computed(() => {
  switch (props.data.status) {
    case "on":
      return {
        card: "border-emerald-300 hover:border-emerald-500",
        badge: "border-emerald-400 bg-emerald-50 text-emerald-700",
        label: "text-emerald-700",
      };
    case "todo":
      return {
        card: "border-amber-300 hover:border-amber-500",
        badge: "border-amber-400 bg-amber-50 text-amber-700",
        label: "text-amber-700",
      };
    default:
      return {
        card: "border-dashed border-gray-300 bg-gray-50 hover:border-gray-400",
        badge: "border-gray-300 bg-white text-gray-400",
        label: "text-gray-400",
      };
  }
});
</script>
