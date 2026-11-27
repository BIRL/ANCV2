<template>
  <div class="w-full h-full relative">
    <div ref="cosmographContainer" class="w-full h-full"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch, computed } from "vue";
import { Cosmograph } from "@cosmograph/cosmograph";

const props = defineProps({
  nodes: {
    type: Array,
    required: true,
  },
  links: {
    type: Array,
    required: true,
  },
  selectedNode: {
    type: Object,
    required: false,
  },
});

const emit = defineEmits(["zoom-change", "node-selected"]);

const cosmographContainer = ref(null);
const cosmograph = ref(null);

// Computed property for selected node ID
const selectedNodeId = computed(() => props.selectedNode?.id);

// Lifecycle hooks
onMounted(async () => {
  await nextTick();
  await initializeCosmograph();
  if (props.selectedNode) {
    selectNodeById(props.selectedNode.id);
  }
});

// Network configuration
const defaultConfig = {
  // Canvas settings
  backgroundColor: "#ffffff",

  // Node settings - matching the purple/blue theme from image
  nodeColor: "rgba(139, 92, 246, 0.3)", // Purple color like in the image
  nodeSize: 20, // Smaller nodes for better density
  scaleNodesOnZoom: false,
  nodeSizeScale: 1,
  focusedNodeRingColor: "#00FF9C",
  nodeGreyoutOpacity: 0.5,
  showDynamicLabels: true, // Show node names as labels
  showHoveredNodeLabel: true,
  nodeLabelAccessor: (node) => node.name,
  nodeLabelClassName: "node-label",
  hoveredNodeLabelClassName: "node-label-hover",

  // Link settings
  linkColor: (d) => {
    if (d.interaction_type === "Activates") {
      return "#4ade80";
    } else if (d.interaction_type === "Inhibits") {
      return "#f87171";
    } else {
      return "#636363";
    }
  },
  linkWidth: 2, // Thinner links for better visibility
  renderLinks: true,
  linkArrow: true,
  linkArrowScaleWithZoom: true,
  linkWidthScale: 1,
  curvedLinks: true,

  // Static layout settings for quick, stable display
  disableSimulation: false, // Disable simulation for instant display
  simulation: "none", // No simulation

  // Initial positioning
  randomSeed: 42, // For consistent random positioning

  // Viewport settings
  //fitViewOnInit: true,
  fitViewPadding: 100, // More padding to see scattered nodes

  // Interaction settings
  enableZoom: true,
  enablePan: true,
  zoomLevel: 5, // Start more zoomed out to see the spread
  maxZoomLevel: 20,
  minZoomLevel: 0.05,

  onClick: (clickedNode, index, nodePosition, event) => {
    if (clickedNode) {
      selectNodeById(clickedNode.id);
      emit("node-selected", clickedNode, true);
    } else {
      clearNodeSelection();
      emit("node-selected", null, false);
    }
  },
};

const initializeCosmograph = async () => {
  if (!cosmographContainer.value) return;

  try {
    // Create new cosmograph instance
    cosmograph.value = new Cosmograph(cosmographContainer.value, defaultConfig);

    // Set data
    cosmograph.value.setData(props.nodes, props.links);

    // Wait for next tick to ensure rendering is complete
    await nextTick();
  } catch (error) {
    console.error("Error initializing cosmograph:", error);
  }
};

const selectNodeById = (nodeId) => {
  //check if cosmograph is initialized
  if (!cosmograph.value || !nodeId) return;

  // Find the node in the current data
  const node = props.nodes.find((n) => n.id === nodeId);

  if (node) {
    //select node and adjacent nodes
    cosmograph.value?.selectNode(node, true);
    //focus node
    cosmograph.value?.focusNode(node);
    //get selected nodes
    const selectedNodes = cosmograph.value?.getSelectedNodes() || [];
    //get selected node ids
    const selectedNodeIds = new Set(selectedNodes.map((node) => node.id));
    //update config to show labels for selected nodes
    updateCosmographConfig(selectedNodes, selectedNodeIds);
    //fit view to selected nodes
    fitViewOrZoom(selectedNodes, selectedNodeIds);
  }
};

const clearNodeSelection = () => {
  //unselect the selected nodes
  cosmograph.value?.unselectNodes();
  //unfocus the focused node
  cosmograph.value?.focusNode(null);
  //update config to hide labels for all nodes
  updateCosmographConfig([], new Set());
  //fit view to all nodes
  fitViewOrZoom([], new Set());
};

const updateCosmographConfig = (selectedNodes, selectedNodeIds) => {
  if (selectedNodes.length > 0) {
    // Update Cosmograph config to show labels for selected nodes
    const newConfig = {
      ...defaultConfig,
      showLabelsFor: selectedNodes, // Show labels for selected nodes
      nodeColor: (d) =>
        selectedNodeIds.has(d.id) ? "#8b5cf6" : "rgba(139, 92, 246, 0.3)",
      linkColor: (d) => {
        // Check if this link is connected to selected nodes
        const isSelected =
          selectedNodeIds.has(d.source) || selectedNodeIds.has(d.target);

        if (isSelected) {
          // Use dark colors for selected edges
          if (d.interaction_type === "Activates") {
            return "#166534"; // Dark green
          } else if (d.interaction_type === "Inhibits") {
            return "#991b1b"; // Dark red
          } else {
            return "#8b5cf6"; // Purple for other selected edges
          }
        } else {
          // Use light gray for non-selected edges
          return "#d1d5db";
        }
      },
      // Keep dynamic labels enabled
      showDynamicLabels: false,
    };
    cosmograph.value?.setConfig(newConfig);
  } else {
    // Clear selected node ids
    const newConfig = {
      ...defaultConfig,
      showLabelsFor: [],
      nodeColor: "rgba(139, 92, 246, 0.3)",
      showDynamicLabels: true,
    }; // Hide all labels

    cosmograph.value?.setConfig(newConfig);
  }
};

const fitViewOrZoom = (selectedNodes, selectedNodeIds) => {
  if (selectedNodes.length > 0) {
    if (selectedNodes.length > 1) {
      cosmograph.value?.fitViewByNodeIds(Array.from(selectedNodeIds), 500);
    } else {
      cosmograph.value?.zoomToNode(selectedNodes[0]);
    }
  } else {
    cosmograph.value?.focusNode(null);
    cosmograph.value?.fitView(500); // Zoom out to show all nodes
  }
};

// Watch selectedNode prop
watch(
  () => props.selectedNode,
  (newVal) => {
    if (newVal) {
      selectNodeById(newVal.id);
    } else {
      clearNodeSelection();
    }
  },
  { immediate: true }
);
</script>
