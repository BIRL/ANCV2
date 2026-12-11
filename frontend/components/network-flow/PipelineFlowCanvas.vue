<template>
  <VueFlow
    :nodes="nodes"
    :edges="edges"
    :nodes-draggable="false"
    :nodes-connectable="false"
    :elements-selectable="false"
    :zoom-on-double-click="false"
    :min-zoom="0.3"
    :max-zoom="1.5"
    fit-view-on-init
    class="pipeline-flow"
    @node-click="onNodeClick"
  >
    <template #node-step="nodeProps">
      <PipelineStepNode
        v-bind="nodeProps"
        @turn-on="(n) => emit('open-step', n)"
        @turn-off="(n) => emit('turn-off', n)"
      />
    </template>
    <template #node-source-group="nodeProps">
      <SourceGroupNode v-bind="nodeProps" />
    </template>
  </VueFlow>
</template>

<script setup lang="ts">
import { computed } from "vue";
import {
  VueFlow,
  MarkerType,
  type Edge,
  type Node,
  type NodeMouseEvent,
} from "@vue-flow/core";
import "@vue-flow/core/dist/style.css";
import "@vue-flow/core/dist/theme-default.css";
import PipelineStepNode, {
  type PipelineNodeStatus,
  type PipelineStepNodeData,
} from "./PipelineStepNode.vue";
import SourceGroupNode from "./SourceGroupNode.vue";
import {
  PIPELINE_STEPS,
  SOURCE_GROUP_ID,
  SOURCE_GROUP_POSITION,
  SOURCE_GROUP_SIZE,
  SOURCE_STEPS,
  countActiveSources,
  type PipelineStepDef,
} from "@/constants/pipelineFlow";
import type { CreateNetworkFormType } from "@/schemas/createNetworkForm";
import { CUSTOM_PROJECT_ID } from "@/constants/customExpressionData";

const props = defineProps<{
  values: CreateNetworkFormType;
  activeStep: number | null;
  /** After a successful submit the graph shows what was sent, read-only. */
  submitted?: boolean;
}>();

const emit = defineEmits<{
  (e: "open-step", stepNumber: number): void;
  (e: "turn-off", stepNumber: number): void;
}>();

const stepStatus = (
  step: PipelineStepDef,
  v: CreateNetworkFormType
): PipelineNodeStatus => {
  if (step.number === 13 && props.submitted) return "on";
  if (step.isOn(v)) return "on";
  if (step.skippable) return "off";
  return "todo";
};

// One short line under each node, so the canvas doubles as a summary.
const stepSummary = (n: number, v: CreateNetworkFormType): string => {
  switch (n) {
    case 1:
      return v.cancerType || "";
    case 2:
      return v.geneExpression?.degsProject === CUSTOM_PROJECT_ID
        ? "your data"
        : v.geneExpression?.degsProject || "";
    case 4:
      return `${v.fdaApprovedTherapies?.length ?? 0} therapies`;
    case 5:
      return (v.clinicalTrialPhases ?? []).join(", ");
    case 6:
      return `z ≤ ${v.expTherapiesZScore}`;
    case 7:
      return `${v.repairPathways?.length ?? 0} pathways`;
    case 8: {
      const genes = v.signatureGenes?.length ?? 0;
      const panels = v.panels?.length ?? 0;
      return [genes ? `${genes} types` : "", panels ? `${panels} panels` : ""]
        .filter(Boolean)
        .join(", ");
    }
    case 9:
      return v.enrichmentLibraries || "";
    case 11:
      return [
        v.booleanModellingMethod,
        v.booleanModellingProject === CUSTOM_PROJECT_ID ? "your data" : "",
      ]
        .filter(Boolean)
        .join(" · ");
    case 12:
      return v.userEmail || "";
    default:
      return "";
  }
};

const activeSources = computed(() => countActiveSources(props.values));
const enrichmentOn = computed(
  () => !!PIPELINE_STEPS.find((s) => s.number === 9)?.isOn(props.values)
);

const nodes = computed<Node[]>(() => {
  const v = props.values;
  const groupNode: Node = {
    id: SOURCE_GROUP_ID,
    type: "source-group",
    position: SOURCE_GROUP_POSITION,
    style: {
      width: `${SOURCE_GROUP_SIZE.width}px`,
      height: `${SOURCE_GROUP_SIZE.height}px`,
    },
    data: { activeCount: activeSources.value, total: SOURCE_STEPS.length },
    selectable: false,
  };

  const stepNodes: Node[] = PIPELINE_STEPS.map((step) => {
    const data: PipelineStepNodeData = {
      number: step.number,
      title: step.shortTitle,
      kind: step.kind,
      skippable: step.skippable,
      status: stepStatus(step, v),
      summary: stepSummary(step.number, v),
      isActive: props.activeStep === step.number,
      locked: !!props.submitted,
    };
    return {
      id: String(step.number),
      type: "step",
      position: step.position,
      data,
      ...(step.kind === "source"
        ? { parentNode: SOURCE_GROUP_ID, extent: "parent" as const }
        : {}),
    };
  });

  // Parent must come before its children.
  return [groupNode, ...stepNodes];
});

const ACTIVE = { stroke: "#64748b", strokeWidth: 2 };
const INACTIVE = { stroke: "#cbd5e1", strokeWidth: 2, strokeDasharray: "6 4" };

const edge = (
  id: string,
  source: string,
  target: string,
  active: boolean,
  label?: string
): Edge => ({
  id,
  source,
  target,
  type: "smoothstep",
  label: active ? label : undefined,
  style: active ? ACTIVE : INACTIVE,
  markerEnd: { type: MarkerType.ArrowClosed, color: active ? "#64748b" : "#cbd5e1" },
  labelBgStyle: { fill: "#ffffff" },
  labelStyle: { fill: "#475569", fontSize: "11px" },
});

const edges = computed<Edge[]>(() => {
  const haveSources = activeSources.value > 0;
  return [
    edge("input-sources", "1", SOURCE_GROUP_ID, !!props.values.cancerType),
    edge("sources-enrichment", SOURCE_GROUP_ID, "9", haveSources && enrichmentOn.value),
    edge("enrichment-edges", "9", "10", haveSources && enrichmentOn.value),
    edge(
      "sources-edges",
      SOURCE_GROUP_ID,
      "10",
      haveSources && !enrichmentOn.value,
      "enrichment skipped"
    ),
    edge("edges-boolean", "10", "11", true),
    edge("boolean-contact", "11", "12", true),
    edge("contact-review", "12", "13", true),
  ];
});

const onNodeClick = ({ node }: NodeMouseEvent) => {
  if (props.submitted) return;
  if (node.type === "step") emit("open-step", Number(node.id));
};
</script>

<style>
.pipeline-flow .vue-flow__node-step,
.pipeline-flow .vue-flow__node-source-group {
  padding: 0;
  border: none;
  background: transparent;
  box-shadow: none;
}
.pipeline-flow .vue-flow__handle {
  width: 8px;
  height: 8px;
  background: #94a3b8;
  border: none;
}
</style>
