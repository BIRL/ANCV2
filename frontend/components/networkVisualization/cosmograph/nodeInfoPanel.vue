<template>
  <div
    class="absolute top-0 right-0 mt-12 w-96 z-50 bg-white border border-gray-200 shadow-lg max-h-[calc(100vh-75px)] overflow-hidden"
  >
    <!-- Search Bar with Autocomplete -->
    <div class="relative px-1 pt-1">
      <Input
        v-model="searchQuery"
        @input="handleSearchInput"
        @focus="handleFocus"
        @blur="handleBlur"
        placeholder="Search nodes..."
        class="pr-8"
      />
      <Icon
        v-if="!isSearching"
        name="mdi:magnify"
        class="absolute right-3 top-2.5 w-4 h-4 text-gray-400 pointer-events-none"
      />
      <Icon
        v-else
        name="mingcute:loading-line"
        class="absolute right-3 top-2.5 w-4 h-4 text-gray-400 pointer-events-none animate-spin"
      />
      <!-- Autocomplete Dropdown -->
      <div
        v-if="showDropdown && filteredNodes.length > 0"
        class="absolute top-full left-0 right-0 z-[60] bg-white border border-gray-200 rounded-md shadow-lg max-h-96 overflow-y-auto"
      >
        <div v-if="!isSearching" class="py-1" v-auto-animate>
          <div
            v-for="node in filteredNodes"
            :key="node.id"
            class="px-3 py-2 text-sm cursor-pointer hover:bg-gray-100 border-b border-gray-200"
            @mousedown="selectNode(node)"
          >
            <div class="flex flex-col">
              <span class="font-medium text-gray-900">{{ node.name }}</span>
              <span class="text-xs text-gray-500 font-mono">
                incoming edges: {{ node.incoming_edges.length }} | outgoing
                edges: {{ node.outgoing_edges.length }}
              </span>
            </div>
          </div>
        </div>
        <div v-else class="py-1">
          <div
            class="px-3 py-2 text-sm cursor-pointer hover:bg-gray-100 border-b border-gray-200"
          >
            Searching...
          </div>
        </div>
      </div>

      <!-- No Results Message -->
      <div
        v-if="showDropdown && searchQuery && filteredNodes.length === 0"
        class="absolute top-full left-0 right-0 z-[60] bg-white border border-gray-200 rounded-md shadow-lg"
      >
        <div class="px-3 py-4 text-center text-sm text-gray-500">
          No nodes found matching "{{ searchQuery }}"
        </div>
      </div>
    </div>
    <div class="p-1 h-full flex flex-col overflow-y-auto">
      <!-- Network Stats -->
      <div class="p-1 bg-gray-50 rounded border border-gray-200">
        <div class="grid grid-cols-2 gap-3 text-center" v-auto-animate>
          <div>
            <div class="text-lg font-bold text-gray-700">
              {{ nodes.length }}
            </div>
            <div class="text-xs text-gray-500">Total Nodes</div>
          </div>
          <div>
            <div class="text-lg font-bold text-gray-700">
              {{ links.length }}
            </div>
            <div class="text-xs text-gray-500">Total Edges</div>
          </div>
        </div>
      </div>

      <!-- Node Info  -->
      <div
        v-if="selectedNode"
        class="mt-1 p-2 bg-green-50 rounded-lg border border-green-200"
      >
        <!-- Node Header -->
        <h3 class="text-lg font-semibold text-gray-900 mb-1">
          {{ selectedNode.name }}
        </h3>
        <div class="space-y-1 text-sm text-gray-600 font-mono">
          <!-- <div><b>ID:</b> {{ selectedNode.id }}</div> -->
          <div v-if="selectedNode.ensemble_id">
            <b>Ensembl ID:</b> {{ selectedNode.ensemble_id }}
          </div>
          <div v-if="selectedNode.uniprot_name">
            <b>UniProt Name:</b> {{ selectedNode.uniprot_name }}
          </div>

          <div
            v-if="
              selectedNode.alternative_names &&
              selectedNode.alternative_names.length > 0
            "
          >
            <b>Alternative Names:</b>
            {{ selectedNode.alternative_names.join(", ") }}
          </div>
        </div>
      </div>

      <!-- Node Metrics -->
      <div
        v-if="selectedNode && selectedNode.node_metrics"
        class="mt-1 p-2 bg-blue-50 rounded-lg border border-blue-200"
      >
        <h4 class="text-xs font-semibold text-blue-900 mb-1">
          Network Metrics
        </h4>
        <div class="text-xs space-y-1">
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">Degree:</span>
            <span class="text-blue-600 font-mono">{{
              selectedNode.node_metrics.degree
            }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">In/Out:</span>
            <span class="text-blue-600 font-mono"
              >{{ selectedNode.node_metrics.in_degree }}/{{
                selectedNode.node_metrics.out_degree
              }}</span
            >
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">Clustering:</span>
            <span class="text-blue-600 font-mono">{{
              formatMetric(selectedNode.node_metrics.clustering)
            }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">Eccentricity:</span>
            <span class="text-blue-600 font-mono">{{
              selectedNode.node_metrics.eccentricity
            }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">Closeness:</span>
            <span class="text-blue-600 font-mono">{{
              formatMetric(selectedNode.node_metrics.closeness)
            }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">Betweenness:</span>
            <span class="text-blue-600 font-mono">{{
              formatMetric(selectedNode.node_metrics.betweenness)
            }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">Eigenvector:</span>
            <span class="text-blue-600 font-mono">{{
              formatMetric(selectedNode.node_metrics.eigenvector)
            }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-blue-800 font-medium">PageRank:</span>
            <span class="text-blue-600 font-mono">{{
              formatMetric(selectedNode.node_metrics.pagerank)
            }}</span>
          </div>
        </div>
      </div>

      <!-- Rule String -->
      <div
        v-if="
          selectedNode &&
          selectedNode.rule_string &&
          selectedNode.rule_string !== 'Undefined'
        "
        class="my-1 p-2 bg-yellow-50 rounded-lg border border-yellow-200"
      >
        <div class="space-y-1 text-sm text-gray-600 font-mono">
          <div v-if="networkData && networkData.boolean_modelling_method">
            <b>Boolean Expression Method:</b>
            <br />
            {{ networkData.boolean_modelling_method }}
          </div>
          <div>
            <b>Boolean Expression:</b>
          </div>
          <div
            class="text-xs text-gray-600 font-mono bg-gray-100 p-2 rounded border overflow-hidden"
          >
            {{
              selectedNode.rule_string.length > 100
                ? selectedNode.rule_string.substring(0, 100) + "..."
                : selectedNode.rule_string
            }}
            <span
              v-if="selectedNode.rule_string.length > 100"
              class="text-xs text-gray-500 cursor-pointer ml-1 hover:text-gray-700"
              @click="openRuleDialog"
            >
              read more
            </span>
          </div>
        </div>
      </div>

      <!-- Rule String Dialog -->
      <Dialog v-model:open="showRuleDialog">
        <DialogContent class="max-w-4xl max-h-[80vh]">
          <DialogHeader>
            <DialogTitle>Boolean Expression</DialogTitle>
            <DialogDescription>
              Complete boolean expression for {{ selectedNode?.name }}
            </DialogDescription>
          </DialogHeader>
          <div class="space-y-4">
            <div v-if="networkData && networkData.boolean_modelling_method">
              <h4 class="font-semibold text-sm text-gray-700">
                Boolean Expression Method:
              </h4>
              <p class="text-sm text-gray-600 mt-1">
                {{ networkData.boolean_modelling_method }}
              </p>
            </div>
            <div>
              <h4 class="font-semibold text-sm text-gray-700">
                Boolean Expression:
              </h4>
              <div
                class="mt-2 p-4 bg-gray-50 rounded-lg border max-h-96 overflow-y-auto"
              >
                <pre
                  class="text-sm text-gray-800 font-mono whitespace-pre-wrap break-words"
                  >{{ selectedNode?.rule_string }}</pre
                >
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" @click="showRuleDialog = false">
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <!-- Connected Nodes Tabs -->
      <div
        class="flex-1 min-h-0 flex flex-col overflow-hidden max-h-[calc(100vh-600px)]"
      >
        <div class="flex" v-auto-animate>
          <button
            v-if="incomingNodes.length > 0"
            @click="activeTab = 'incoming'"
            :class="[
              'flex-1 px-3 py-2 text-sm font-medium border-b-2 transition-colors flex items-center justify-center gap-1 border rounded-lg border-gray-200',
              activeTab === 'incoming'
                ? 'text-blue-700 bg-blue-50 border-b-2 border-b-blue-500'
                : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50',
            ]"
          >
            <Icon name="material-symbols:arrow-downward" class="text-lg" />
            Incoming Nodes ({{ incomingNodes.length }})
          </button>
          <button
            v-if="outgoingNodes.length > 0"
            @click="activeTab = 'outgoing'"
            :class="[
              'flex-1 px-3 py-2 text-sm font-medium border-b-2 transition-colors flex items-center justify-center gap-1 border rounded-lg border-gray-200',
              activeTab === 'outgoing'
                ? 'text-blue-700 bg-blue-50 border-b-2 border-b-blue-500'
                : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50',
            ]"
          >
            <Icon name="material-symbols:arrow-upward" class="text-lg" />
            Outgoing Nodes ({{ outgoingNodes.length }})
          </button>
        </div>

        <!-- Incoming Nodes Tab -->
        <div
          v-if="activeTab === 'incoming' && incomingNodes.length > 0"
          class="flex-1 min-h-0 overflow-y-auto max-h-full"
        >
          <div class="space-y-1 py-1" v-auto-animate>
            <div
              v-for="node in incomingNodes"
              :key="node.id"
              :class="[
                'group px-2 py-1 bg-white rounded border border-gray-200 transition-all cursor-pointer',
                node.interactionType === 'Activates'
                  ? 'hover:border-green-300 hover:bg-green-50'
                  : node.interactionType === 'Inhibits'
                  ? 'hover:border-red-300 hover:bg-red-50'
                  : 'hover:border-gray-300 hover:bg-gray-50',
              ]"
              @click="selectNode(node)"
            >
              <div class="flex items-center justify-between">
                <div class="flex-1 min-w-0">
                  <div class="flex items-center">
                    <div
                      :class="[
                        'w-1.5 h-1.5 rounded-full mr-1.5 flex-shrink-0',
                        node.interactionType === 'Activates'
                          ? 'bg-green-500'
                          : node.interactionType === 'Inhibits'
                          ? 'bg-red-500'
                          : 'bg-gray-400',
                      ]"
                    ></div>
                    <div class="font-medium text-gray-900 truncate text-xs">
                      {{ node.name }}
                    </div>
                  </div>
                  <div
                    v-if="node.ensemble_id"
                    class="text-xs text-gray-500 font-mono ml-3"
                  >
                    Ensembl ID: {{ node.ensemble_id }}
                  </div>
                  <div
                    v-if="node.interactionType"
                    :class="[
                      'text-xs font-mono ml-3',
                      node.interactionType === 'Activates'
                        ? 'text-green-500'
                        : 'text-red-500',
                    ]"
                  >
                    {{ node.interactionType }}
                  </div>
                </div>
                <Icon
                  name="mdi:chevron-right"
                  class="w-2.5 h-2.5 text-gray-400 group-hover:text-blue-500 transition-colors flex-shrink-0 ml-1"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- Outgoing Nodes Tab -->
        <div
          v-if="activeTab === 'outgoing' && outgoingNodes.length > 0"
          class="flex-1 min-h-0 overflow-y-auto max-h-full"
        >
          <div class="space-y-1 py-1" v-auto-animate>
            <div
              v-for="node in outgoingNodes"
              :key="node.id"
              :class="[
                'group px-2 py-1 bg-white rounded border border-gray-200 transition-all cursor-pointer',
                node.interactionType === 'Activates'
                  ? 'hover:border-green-300 hover:bg-green-50'
                  : node.interactionType === 'Inhibits'
                  ? 'hover:border-red-300 hover:bg-red-50'
                  : 'hover:border-gray-300 hover:bg-gray-50',
              ]"
              @click="selectNode(node)"
            >
              <div class="flex items-center justify-between">
                <div class="flex-1 min-w-0">
                  <div class="flex items-center">
                    <div
                      :class="[
                        'w-1.5 h-1.5 rounded-full mr-1.5 flex-shrink-0',
                        node.interactionType === 'Activates'
                          ? 'bg-green-500'
                          : node.interactionType === 'Inhibits'
                          ? 'bg-red-500'
                          : 'bg-gray-400',
                      ]"
                    ></div>
                    <div class="font-medium text-gray-900 truncate text-xs">
                      {{ node.name }}
                    </div>
                  </div>
                  <div
                    v-if="node.ensemble_id"
                    class="text-xs text-gray-500 font-mono ml-3"
                  >
                    Ensembl ID: {{ node.ensemble_id }}
                  </div>
                  <div
                    v-if="node.interactionType"
                    :class="[
                      'text-xs font-mono ml-3',
                      node.interactionType === 'Activates'
                        ? 'text-green-500'
                        : 'text-red-500',
                    ]"
                  >
                    {{ node.interactionType }}
                  </div>
                </div>
                <Icon
                  name="mdi:chevron-right"
                  class="w-2.5 h-2.5 text-gray-400 group-hover:text-blue-500 transition-colors flex-shrink-0 ml-1"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

const props = defineProps({
  networkData: {
    type: Object,
    default: null,
  },
  nodes: {
    type: Array,
    default: () => [],
  },
  links: {
    type: Array,
    default: () => [],
  },
  selectedNode: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits(["node-selected"]);

// Reactive data
const searchQuery = ref("");
const showDropdown = ref(false);
const filteredNodes = ref([]);
const showRuleDialog = ref(false);
const activeTab = ref("incoming"); // Default to incoming

// Debounced search functionality
const searchTimeout = ref(null);
const isSearching = ref(false);

// Computed properties for connected nodes
const incomingNodes = computed(() => {
  if (!props.selectedNode || !props.links || !props.selectedNode.id) return [];

  return props.links
    .filter((link) => link.target === props.selectedNode.id)
    .map((link) => {
      const sourceNode = props.nodes.find((node) => node.id === link.source);
      return {
        ...(sourceNode || { id: link.source, name: link.source }),
        interactionType: link.interaction_type,
      };
    });
});

const outgoingNodes = computed(() => {
  if (!props.selectedNode || !props.links || !props.selectedNode.id) return [];

  return props.links
    .filter((link) => link.source === props.selectedNode.id)
    .map((link) => {
      const targetNode = props.nodes.find((node) => node.id === link.target);
      return {
        ...(targetNode || { id: link.target, name: link.target }),
        interactionType: link.interaction_type,
      };
    });
});

// Methods
const filterNodes = () => {
  if (!searchQuery.value.trim()) {
    // Show all nodes when search is empty
    filteredNodes.value = props.nodes;
    return;
  }

  const query = searchQuery.value.toLowerCase();
  const filtered = props.nodes.filter(
    (node) =>
      node.name?.toLowerCase().includes(query) ||
      node.id?.toLowerCase().includes(query)
  );
  filteredNodes.value = filtered; // Show all filtered results
};

// Debounced search handler
const handleSearchInput = () => {
  // Clear any existing timeout
  if (searchTimeout.value) {
    clearTimeout(searchTimeout.value);
  }

  // Set searching state
  isSearching.value = true;

  // Create new timeout for debounced search
  searchTimeout.value = setTimeout(() => {
    filterNodes();
    isSearching.value = false;
  }, 300); // 300ms delay
};

const handleFocus = () => {
  showDropdown.value = true;
  // Use immediate search on focus to show all nodes
  if (searchQuery.value.trim()) {
    handleSearchInput();
  } else {
    filterNodes();
  }
};

const handleBlur = () => {
  // Delay hiding dropdown to allow for clicks on dropdown items
  setTimeout(() => {
    showDropdown.value = false;
  }, 200);
};

const selectNode = (node) => {
  showDropdown.value = false;
  searchQuery.value = "";
  emit("node-selected", node);
};

const openRuleDialog = () => {
  showRuleDialog.value = true;
};

const formatMetric = (value) => {
  if (typeof value === "number") {
    // Format very small numbers with scientific notation
    if (Math.abs(value) < 0.001 && value !== 0) {
      return value.toExponential(4);
    }
    // Format regular numbers with appropriate decimal places
    return value.toFixed(6);
  }
  return value;
};

// Watch selectedNode to auto-switch tabs
watch(
  () => props.selectedNode,
  (newNode) => {
    if (newNode) {
      // Auto-switch to the tab with more nodes, or incoming if equal
      if (incomingNodes.value.length >= outgoingNodes.value.length) {
        activeTab.value = "incoming";
      } else {
        activeTab.value = "outgoing";
      }
    }
  },
  { immediate: true }
);

// Call filterNodes on mount
onMounted(() => {
  filterNodes();
});

// Cleanup timeout on unmount
onUnmounted(() => {
  if (searchTimeout.value) {
    clearTimeout(searchTimeout.value);
  }
});
</script>
