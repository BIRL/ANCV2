<template>
  <div class="w-full h-screen relative">
    <!-- Loading State -->
    <div
      v-if="loading"
      class="absolute inset-0 flex flex-col items-center justify-center bg-white/80 z-50"
    >
      <Icon
        name="mingcute:loading-fill"
        class="text-5xl text-gray-500 mb-4 animate-spin"
      />
      <p class="text-lg text-gray-500 animate-pulse">
        Loading your network. Please wait...
      </p>
    </div>

    <!-- Error State -->
    <div v-if="error" class="px-[700px] py-[200px] relative">
      <Alert variant="destructive" class="shadow-lg">
        <AlertTitle class="flex items-center gap-1 pb-1">
          <Icon name="mdi:alert-circle-outline" class="w-4 h-4" />
          Error
        </AlertTitle>
        <AlertDescription>
          {{ error }}
        </AlertDescription>
      </Alert>
      <div class="mt-4 flex justify-center">
        <button
          @click="loadNetworkData"
          class="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
        >
          Retry
        </button>
      </div>
    </div>

    <CosmographContainer
      ref="cosmographContainerRef"
      v-if="!loading && !error"
      :nodes="nodes"
      :links="links"
      @node-selected="handleNodeSelection"
      :selected-node="selectedNode"
    />
    <NodeInfoPanel
      v-if="!loading && !error"
      :network-data="networkData"
      :nodes="nodes"
      :links="links"
      :selected-node="selectedNode"
      @node-selected="handleNodeSelection"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from "vue";
import { useRoute } from "vue-router";
import CosmographContainer from "~/components/networkVisualization/cosmograph/cosmographContainer.vue";
import NodeInfoPanel from "~/components/networkVisualization/cosmograph/nodeInfoPanel.vue";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";

const route = useRoute();

// Reactive data
const loading = ref(true);
const error = ref(null);
const networkData = ref(null);
const nodes = ref([]);
const links = ref([]);
const selectedNode = ref(null);
const cosmographContainerRef = ref(null);

// Function to transform network data to Cosmograph format
const transformNetworkData = (data) => {
  if (!data || !data.nodes || !data.edges) {
    throw new Error("Invalid network data format");
  }

  // Transform nodes
  const transformedNodes = data.nodes.map((node) => ({
    id: node.id.toString(),
    label: node.name,
    name: node.name,
    source_node_ids: node.source_node_ids || [],
    rule_string: node.rule_string || null,
    incoming_edges: node.incoming_edges || [],
    outgoing_edges: node.outgoing_edges || [],
    uniprot_name: node.uniprot_name || null,
    ensemble_id: node.ensemble_id || null,
    alternative_names: node.alternative_names || [],
    description: node.description || null,
    node_metrics: node.node_metrics || null,
  }));

  // Transform edges
  const transformedLinks = data.edges.map((edge) => ({
    source: edge.source_node_id.toString(),
    target: edge.target_node_id.toString(),
    source_node: edge.source_node,
    target_node: edge.target_node,
    interaction_type:
      networkData.value.boolean_modelling_method === "Expectation Maximization"
        ? edge.interaction_type
        : null,
    color: getInteractionColor(edge.interaction_type),
  }));

  return {
    nodes: transformedNodes,
    links: transformedLinks,
  };
};

// Function to get color based on interaction type
const getInteractionColor = (interactionType) => {
  const colorMap = {
    Activates: "#4ade80", // Green for activation
    Inhibits: "#f87171", // Red for inhibition
    Binds: "#60a5fa", // Blue for binding
    Phosphorylates: "#a78bfa", // Purple for phosphorylation
    Dephosphorylates: "#fbbf24", // Yellow for dephosphorylation
    default: "#636363", // Default gray
  };

  return colorMap[interactionType] || colorMap.default;
};

// Function to load network data from URL
const loadNetworkData = async () => {
  const networkUrl = route.query.network;

  if (!networkUrl) {
    error.value =
      "No network URL provided. Please add ?network=<url> to the URL.";
    loading.value = false;
    return;
  }

  try {
    loading.value = true;
    error.value = null;

    console.log("Loading network from:", networkUrl);

    const response = await fetch(networkUrl);

    if (!response.ok) {
      throw new Error(
        `Failed to fetch network data: ${response.status} ${response.statusText}`
      );
    }

    const data = await response.json();

    // Validate the data structure
    if (!data.name || !data.nodes || !data.edges) {
      throw new Error(
        "Invalid network data format. Missing required fields: name, nodes, or edges"
      );
    }

    networkData.value = data;

    // Transform the data for Cosmograph
    const transformed = transformNetworkData(data);
    nodes.value = transformed.nodes;
    links.value = transformed.links;

    console.log("Network loaded successfully:", {
      name: data.name,
      nodes: nodes.value.length,
      links: links.value.length,
    });
  } catch (err) {
    console.error("Error loading network:", err);
    error.value = err.message || "Failed to load network data";
  } finally {
    loading.value = false;
  }
};

// Handle node selection from CosmographContainer or NodeInfoPanel
const handleNodeSelection = (node) => {
  if (node) {
    selectedNode.value = node;
  } else {
    selectedNode.value = null;
  }
};

// Load network data on mount
onMounted(() => {
  loadNetworkData();
});

// Watch for route changes to reload data if URL changes
watch(
  () => route.query.network,
  () => {
    if (route.query.network) {
      loadNetworkData();
    }
  }
);
</script>

<style>
.node-label {
  opacity: 1 !important;
  font-size: 16px !important;
  color: #000000 !important;
  background-color: transparent !important;
  text-align: center !important;
}
.node-label-hover {
  font-size: 16px !important;
  color: #ffffff !important;
  background-color: #616161e0 !important;
  text-align: center !important;
}
</style>
