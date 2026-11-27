<template>
  <div class="mt-12 h-[calc(100vh-4.75rem)] w-screen relative flex flex-col">
    <div
      v-if="isLoading"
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
    <div v-if="errorMessage" class="px-[700px] py-[200px] relative">
      <Alert variant="destructive" class="shadow-lg">
        <AlertTitle class="flex items-center gap-1 pb-1">
          <Icon name="mdi:alert-circle-outline" class="w-4 h-4" />
          Error
        </AlertTitle>
        <AlertDescription>
          {{ errorMessage }}
        </AlertDescription>
      </Alert>
    </div>
    <div v-if="!errorMessage" class="h-full w-full relative">
      <CytoscapeCanvas
        :elements="graphElements"
        :layout="graphLayout"
        :styleSheet="graphStyle"
        @init="onCytoscapeInit"
      />
      <ControlPanel
        :current-layout="currentLayout"
        d
        @zoom-in="zoomIn"
        @zoom-out="zoomOut"
        @fit-to-view="fitToView"
        @toggle-layout="toggleLayout"
      />
      <!-- <NetworkStatsPanel :network-data="networkData" /> -->
      <NodeInfoPanel
        :selected-node-info="selectedNodeInfo"
        :selected-node-connections="selectedNodeConnections"
        :network-data="networkData"
        :is-processing="isProcessing"
        @update-selected-node="updateSelectedNode"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import CytoscapeCanvas from "@/components/networkVisualization/cytoscape/cytoscapeCanvas.vue";
import ControlPanel from "@/components/networkVisualization/cytoscape/controlPanel.vue";
import NodeInfoPanel from "@/components/networkVisualization/cytoscape/nodeInfoPanel.vue";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { safeParseResponse } from "~/lib/utils";

const route = useRoute();
const cytoscapeInstance = ref(null);
const isLoading = ref(true);
const isProcessing = ref(false);
const currentLayout = ref("cose");
const selectedNodeInfo = ref(null);
const selectedNodeConnections = ref({ incoming: [], outgoing: [] });
const graphElements = ref([]);
const networkData = ref({
  nodes: [],
  edges: [],
  boolean_modelling_method: null,
});

// Dialog state
const errorMessage = ref("");

onMounted(async () => {
  isLoading.value = true;
  const networkUrl = route.query.network_object_url;
  if (networkUrl) {
    try {
      const response = await fetch(networkUrl);
      if (!response.ok) {
        throw new Error("Network response was not ok");
      }
      //For removing the headers in stored in the file
      const data = await safeParseResponse(response);

      // Store the original network data
      networkData.value = data;

      // Transform nodes to Cytoscape.js format
      const transformedNodes = data.nodes.map((node) => ({
        data: {
          id: node.id.toString(),
          name: node.name,
          uniprot_name: node.uniprot_name,
          ensemble_id: node.ensemble_id,
          alternative_names: node.alternative_names,
        },
      }));

      // Transform edges to Cytoscape.js format
      const transformedEdges = data.edges.map((edge) => ({
        data: {
          id: edge.id.toString(),
          source: edge.source_node_id.toString(),
          target: edge.target_node_id.toString(),
          interaction_type:
            networkData.value.boolean_modelling_method ===
            "Expectation Maximization"
              ? edge.interaction_type
              : null,
          info_source: edge.info_source,
          description: edge.description,
        },
      }));

      //filter edges where interation type is activates or inhibits
      // const filteredEdges = transformedEdges.filter(
      //   (edge) =>
      //     edge.data.interaction_type === "Activates" ||
      //     edge.data.interaction_type === "Inhibits"
      // );

      graphElements.value = [...transformedNodes, ...transformedEdges];
    } catch (error) {
      console.error("Error fetching network data:", error);
      errorMessage.value =
        "Error fetching network data. Your network link may be expired or invalid.";
    }
  } else {
    errorMessage.value =
      "No network link provided. Please provide a valid network link.";
  }
  isLoading.value = false;
});

const generateRandomNetwork = (nodeCount = 100, avgEdgesPerNode = 3) => {
  const nodes = [];
  const edges = [];

  // Generate nodes
  for (let i = 1; i <= nodeCount; i++) {
    nodes.push({
      data: {
        id: `n${i}`,
        label: `Node ${i}`,
      },
    });
  }

  // Generate edges
  // Each node will connect to ~avgEdgesPerNode other nodes
  for (let i = 1; i <= nodeCount; i++) {
    const edgeCount = Math.floor(Math.random() * (avgEdgesPerNode * 2)) + 1; // 1 to 6 edges per node

    for (let j = 0; j < edgeCount; j++) {
      // Pick a random target node that isn't the source
      let target;
      do {
        target = Math.floor(Math.random() * nodeCount) + 1;
      } while (target === i);

      const edgeId = `e${i}_${j}`;
      edges.push({
        data: {
          id: edgeId,
          source: `n${i}`,
          target: `n${target}`,
          type: Math.random() < 0.5 ? "activation" : "inhibition",
        },
      });
    }
  }

  return [...nodes, ...edges];
};

const graphLayout = ref({
  name: "cose",
  animate: false,
  animationDuration: 500,
  randomize: true,
  componentSpacing: 50,
  nodeOverlap: 5,
  refresh: 50,
  fit: true,
  padding: 30,
  nodeRepulsion: function (node) {
    return 4000;
  },
});

const graphStyle = ref([
  {
    selector: "node",
    style: {
      "background-color": "#4285F4",
      label: "data(name)",
      color: "#ffffff",
      opacity: 0.8,
      "font-size": 8,
      width: 30,
      height: 30,
      "text-valign": "center",
      "text-halign": "center",
      "text-outline-color": "#4285F4",
      "text-outline-width": 1,
    },
  },
  {
    selector: 'edge[interaction_type = "Activates"]',
    style: {
      width: 0.5,
      "line-color": "#7bf1a8",
      "target-arrow-color": "#2ECC71",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.5,
      "curve-style": "bezier",
      opacity: 0.8,
      "z-index": 999,
    },
  },
  {
    selector: 'edge[interaction_type = "Inhibits"]',
    style: {
      width: 0.5,
      "line-color": "#ff5d8f",
      "target-arrow-color": "#E74C3C",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.5,
      "curve-style": "bezier",
      opacity: 0.8,
      "z-index": 999,
    },
  },
  {
    selector: "edge[!interaction_type]",
    style: {
      width: 0.5,
      "line-color": "#666666",
      "target-arrow-color": "#666666",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.5,
      "curve-style": "bezier",
      opacity: 0.8,
      "z-index": 999,
    },
  },
  {
    selector: ".dimmed",
    style: {
      opacity: 0.1,
      "z-index": 1,
    },
  },
  {
    selector: ".selected",
    style: {
      "underlay-color": "#39FF14",
      "underlay-shape": "ellipse",
      "underlay-opacity": 0.5,
      "underlay-padding": 3,
    },
  },
]);

const handleNodeSelection = async (node, cy) => {
  try {
    isProcessing.value = true;

    // Remove previous selection and dimming
    cy.elements().removeClass("selected dimmed");

    // Get all connected elements (nodes and edges)
    const connectedEdges = node.connectedEdges();
    const connectedNodes = connectedEdges.connectedNodes();
    const allConnected = connectedEdges.union(connectedNodes).union(node);

    // Batch DOM operations
    cy.batch(() => {
      // Dim elements that are not connected
      cy.elements().not(allConnected).addClass("dimmed");

      // Highlight the selected node
      node.addClass("selected");
    });

    // Update selected node info
    selectedNodeInfo.value = {
      id: node.id(),
      name: node.data("name"),
      uniprot_name: node.data("uniprot_name"),
      ensemble_id: node.data("ensemble_id"),
      alternative_names: node.data("alternative_names"),
    };

    // Process edges in a more efficient way
    const connectedEdgesData = connectedEdges.map((edge) => ({
      id: edge.id(),
      source: edge.source().id(),
      sourceLabel: edge.source().data("name"),
      target: edge.target().id(),
      targetLabel: edge.target().data("name"),
      interaction_type: edge.data("interaction_type"),
      info_source: edge.data("info_source"),
      description: edge.data("description"),
    }));

    // Split edges into incoming and outgoing more efficiently
    const nodeId = node.id();
    const { incoming, outgoing } = connectedEdgesData.reduce(
      (acc, edge) => {
        if (edge.target === nodeId) {
          acc.incoming.push(edge);
        } else {
          acc.outgoing.push(edge);
        }
        return acc;
      },
      { incoming: [], outgoing: [] }
    );

    selectedNodeConnections.value = { incoming, outgoing };

    // Animate zoom to fit all connected elements
    await cy
      .animation({
        fit: {
          eles: allConnected,
          padding: 50,
        },
        duration: 500,
        easing: "ease-out-cubic",
      })
      .play()
      .promise();
  } catch (error) {
    console.error("Error in node selection:", error);
  } finally {
    isProcessing.value = false;
  }
};

const resetSelection = async (cy) => {
  try {
    isProcessing.value = true;

    // Batch DOM operations
    cy.batch(() => {
      cy.elements().removeClass("dimmed selected");
    });

    selectedNodeInfo.value = null;
    selectedNodeConnections.value = { incoming: [], outgoing: [] };

    // Animate zoom to fit all elements
    await cy
      .animation({
        fit: {
          eles: cy.elements(),
          padding: 50,
        },
        duration: 500,
        easing: "ease-out-cubic",
      })
      .play()
      .promise();
  } catch (error) {
    console.error("Error in reset selection:", error);
  } finally {
    isProcessing.value = false;
  }
};

const onCytoscapeInit = (cy) => {
  cytoscapeInstance.value = cy;

  cy.on("tap", "node", function (evt) {
    if (!isProcessing.value) {
      handleNodeSelection(evt.target, cy);
    }
  });

  cy.on("tap", function (evt) {
    if (evt.target === cy || evt.target.isNode === undefined) {
      if (!isProcessing.value) {
        resetSelection(cy);
      }
    }
  });

  // Listen for layout end event
  cy.on("layoutstop", () => {
    isLoading.value = false;
  });
};

// Function to change layout type
const changeLayout = (layoutName) => {
  isLoading.value = true;
  const layouts = {
    grid: {
      name: "grid",
      animate: false,
      animationDuration: 500,
      padding: 30,
      stop: () => {
        isLoading.value = false;
      },
    },
    circle: {
      name: "circle",
      animate: false,
      animationDuration: 500,
      padding: 30,
      radius: 500,
      stop: () => {
        isLoading.value = false;
      },
    },
    cose: {
      name: "cose",
      animate: false,
      animationDuration: 500,
      randomize: true,
      componentSpacing: 100,
      nodeOverlap: 20,
      refresh: 20,
      fit: true,
      padding: 30,
      nodeRepulsion: function (node) {
        return 400000;
      },
      stop: () => {
        isLoading.value = false;
      },
    },
  };

  graphLayout.value = layouts[layoutName];

  // Force layout application through the Cytoscape instance
  if (cytoscapeInstance.value) {
    cytoscapeInstance.value.layout(layouts[layoutName]).run();
  }
};

// Add these functions after the generateRandomNetwork function
const zoomIn = () => {
  if (!cytoscapeInstance.value) return;
  const cy = cytoscapeInstance.value;

  cy.animate({
    zoom: cy.zoom() * 1.5,
    center: {
      eles: cy.elements(),
    },
    duration: 50,
  });
};

const zoomOut = () => {
  if (!cytoscapeInstance.value) return;
  const cy = cytoscapeInstance.value;

  cy.animate({
    zoom: cy.zoom() * 0.75,
    center: {
      eles: cy.elements(),
    },
    duration: 50,
  });
};

const fitToView = () => {
  if (!cytoscapeInstance.value) return;
  cytoscapeInstance.value.animate({
    fit: {
      eles: cytoscapeInstance.value.elements(),
      padding: 50,
    },
    duration: 500,
    easing: "ease-out-cubic",
  });
};

const toggleLayout = () => {
  const layouts = ["cose", "grid", "circle"];
  const currentIndex = layouts.indexOf(currentLayout.value);
  const nextIndex = (currentIndex + 1) % layouts.length;
  currentLayout.value = layouts[nextIndex];
  changeLayout(layouts[nextIndex]);
};

const getNextLayout = () => {
  const layouts = ["cose", "grid", "circle"];
  const currentIndex = layouts.indexOf(currentLayout.value);
  const nextIndex = (currentIndex + 1) % layouts.length;
  const layoutNames = {
    cose: "Force-Directed",
    grid: "Grid",
    circle: "Circle",
  };
  return layoutNames[layouts[nextIndex]];
};

const updateSelectedNode = (nodeId) => {
  if (!cytoscapeInstance.value) return;
  const cy = cytoscapeInstance.value;

  // Find the node in the graph
  const node = cy.$(`#${nodeId}`);
  if (!node.length) return;

  handleNodeSelection(node, cy);
};
</script>
