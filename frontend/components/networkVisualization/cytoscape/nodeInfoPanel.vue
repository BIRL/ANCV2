<template>
  <div class="m-1 w-[25rem] flex flex-col absolute bottom-0 right-0 bg-white/80 border rounded-lg shadow max-h-[80vh]">
    <!-- Loading Overlay -->
    <div v-if="isProcessing" class="absolute inset-0 bg-white/80 flex items-center justify-center z-50">
      <div class="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <!-- Search Input -->
    <div class="p-1 border-b relative w-full">
      <div class="flex items-center gap-2 w-full">
        <div class="relative w-full">
          <div class="absolute inset-y-0 left-0 pl-2 flex items-center pointer-events-none">
            <Icon name="mdi:magnify" class="h-5 w-5 text-gray-400" />
          </div>
          <input
            type="text"
            v-model="searchQuery"
            placeholder="Search nodes..."
            class="w-full pl-9 pr-3 py-1.5 border rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            @focus="showDropdown = true"
            @blur="handleBlur"
            @input="handleInput"
            @keydown.down.prevent="navigateDropdown('down')"
            @keydown.up.prevent="navigateDropdown('up')"
            @keydown.enter.prevent="handleEnter"
          />
          <!-- Search Results Dropdown -->
          <div v-if="showDropdown && filteredNodes.length > 0" 
               :class="[
                 'absolute left-0 right-0 max-h-48 overflow-y-auto bg-white border rounded-md shadow-lg z-50',
                 selectedNodeInfo 
                   ? 'top-full mt-1' // Show below when node is selected
                   : 'bottom-full mb-1' // Show above when no node is selected
               ]">
            <div
              v-for="(node, index) in filteredNodes"
              :key="node.id"
              :class="[
                'px-3 py-2 cursor-pointer text-sm',
                index === selectedIndex ? 'bg-blue-50' : 'hover:bg-gray-100'
              ]"
              @mousedown="selectNode(node)"
              @mouseover="selectedIndex = index"
            >
              {{ node.name }}
              <span v-if="node.uniprot_name" class="text-gray-500 text-xs ml-1">({{ node.uniprot_name }})</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Network Stats - Always visible -->
    <div class="px-2 py-1 border-b w-full flex flex-row">
          <div class="flex items-center justify-center gap-1 w-full">
            <span class="text-sm font-medium">Total Nodes</span>
            <span class="bg-blue-100 text-blue-800 text-xs font-medium px-2 py-0.5 rounded-full">
              {{ networkData.nodes?.length || 0 }}
            </span>
          </div>
          <div class="flex items-center justify-center gap-1 w-full">
            <span class="text-sm font-medium">Total Edges</span>
            <span class="bg-blue-100 text-blue-800 text-xs font-medium px-2 py-0.5 rounded-full">
              {{ networkData.edges?.length || 0 }}
            </span>
          </div>
    </div>
    

    <!-- Selected Node Info -->
    <div v-if="selectedNodeInfo" class="px-2">
      <h4 class="text-md font-semibold mb-2">Selected Node Details</h4>
      <div class="space-y-1">
        <p><span class="font-semibold">Name:</span> {{ selectedNodeInfo.name }}</p>
        <p><span class="font-semibold">UniProt:</span> {{ selectedNodeInfo.uniprot_name }}</p>
        <p><span class="font-semibold">Ensembl:</span> {{ selectedNodeInfo.ensemble_id }}</p>
        <p v-if="selectedNodeInfo.alternative_names?.length">
          <span class="font-semibold">Alternative Names:</span> 
          {{ selectedNodeInfo.alternative_names.join(', ') }}
        </p>
      </div>
    </div>

    <!-- Connections Table -->
    <div v-if="selectedNodeInfo" class="overflow-auto" style="max-height: calc(80vh - 250px);">
      <table class="w-full border-collapse">
        <thead class="sticky top-0 bg-gray-100 z-10">
          <tr>
            <th class="border px-2 py-1 text-left" colspan="3">
              <div class="flex items-center gap-2">
                <span>Connected Edges</span>
                <span class="bg-blue-100 text-blue-800 text-xs font-medium px-2.5 py-0.5 rounded-full">
                  {{ totalConnections }}
                </span>
              </div>
            </th>
          </tr>
          <tr>
            <th class="border px-2 py-1 text-left">Source</th>
            <th class="border px-2 py-1 text-left">Interaction</th>
            <th class="border px-2 py-1 text-left">Target</th>
          </tr>
        </thead>
        <tbody>
          <!-- Incoming edges -->
          <tr v-for="edge in selectedNodeConnections?.incoming" :key="'in-' + edge.id" class="hover:bg-gray-50">
            <td class="border px-2 py-1">
              <button 
                class="text-blue-600 hover:text-blue-800 hover:underline focus:outline-none" 
                @click="emit('updateSelectedNode', edge.source)"
              >
                {{ edge.sourceLabel }}
              </button>
              <div v-if="edge.info_source?.source" class="text-xs text-gray-500">
                Source: {{ edge.info_source.source }}
              </div>
            </td>
            <td class="border px-2 py-1">
              <span :class="edge.interaction_type === 'Activates' ? 'text-green-600' : 'text-red-600'">
                {{ edge.interaction_type }}
              </span>
              <div v-if="edge.description" class="text-xs text-gray-500">
                {{ edge.description }}
              </div>
            </td>
            <td class="border px-2 py-1">{{ selectedNodeInfo.name }}</td>
          </tr>
          <!-- Outgoing edges -->
          <tr v-for="edge in selectedNodeConnections?.outgoing" :key="'out-' + edge.id" class="hover:bg-gray-50">
            <td class="border px-2 py-1">{{ selectedNodeInfo.name }}</td>
            <td class="border px-2 py-1">
              <span :class="edge.interaction_type === 'Activates' ? 'text-green-600' : 'text-red-600'">
                {{ edge.interaction_type }}
              </span>
              <div v-if="edge.description" class="text-xs text-gray-500">
                {{ edge.description }}
              </div>
            </td>
            <td class="border px-2 py-1">
              <button 
                class="text-blue-600 hover:text-blue-800 hover:underline focus:outline-none" 
                @click="emit('updateSelectedNode', edge.target)"
              >
                {{ edge.targetLabel }}
              </button>
              <div v-if="edge.info_source?.source" class="text-xs text-gray-500">
                Source: {{ edge.info_source.source }}
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-if="!selectedNodeConnections?.incoming?.length && !selectedNodeConnections?.outgoing?.length" class="text-gray-500 mt-2 p-2">
        No connections found for this node
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, watch, computed, ref, shallowRef } from 'vue';
import { useDebounceFn } from '@vueuse/core';

const emit = defineEmits(['updateSelectedNode']);
const searchQuery = ref('');
const showDropdown = ref(false);
const selectedIndex = ref(-1);

// Use shallowRef for better performance with large objects
const cachedNodes = shallowRef([]);

const props = defineProps({
  selectedNodeInfo: {
    type: Object,
    default: null
  },
  selectedNodeConnections: {
    type: Object,
    default: () => ({ incoming: [], outgoing: [] })
  },
  networkData: {
    type: Object,
    required: true,
    default: () => ({ nodes: [], edges: [] })
  },
  isProcessing: {
    type: Boolean,
    default: false
  }
});

// Memoize the filtered nodes computation
const filteredNodes = computed(() => {
  if (!searchQuery.value) return [];
  const query = searchQuery.value.toLowerCase();
  
  // Use cached nodes if available
  const nodesToSearch = cachedNodes.value.length ? cachedNodes.value : props.networkData.nodes;
  
  return nodesToSearch
    .filter(node => {
      // Early return pattern for better performance
      if (node.name?.toLowerCase().includes(query)) return true;
      if (node.uniprot_name?.toLowerCase().includes(query)) return true;
      if (node.ensemble_id?.toLowerCase().includes(query)) return true;
      return false;
    })
    .slice(0, 10);
});

// Cache nodes when networkData changes
watch(() => props.networkData.nodes, (newNodes) => {
  cachedNodes.value = newNodes;
}, { immediate: true });

// Debounced search handler
const debouncedSearch = useDebounceFn(() => {
  showDropdown.value = searchQuery.value.length > 0;
}, 150);

// Optimize watchers by removing deep option where needed
watch(filteredNodes, () => {
  selectedIndex.value = -1;
});

watch(showDropdown, (newVal) => {
  if (!newVal) selectedIndex.value = -1;
});

const navigateDropdown = (direction) => {
  if (!showDropdown.value || !filteredNodes.value.length) return;
  
  if (direction === 'down') {
    selectedIndex.value = selectedIndex.value < filteredNodes.value.length - 1 
      ? selectedIndex.value + 1 
      : 0;
  } else {
    selectedIndex.value = selectedIndex.value > 0 
      ? selectedIndex.value - 1 
      : filteredNodes.value.length - 1;
  }

  // Use requestAnimationFrame for smoother scrolling
  requestAnimationFrame(() => {
    const selectedElement = document.querySelector('.bg-blue-50');
    if (selectedElement) {
      selectedElement.scrollIntoView({ block: 'nearest' });
    }
  });
};

const handleEnter = () => {
  if (showDropdown.value && selectedIndex.value >= 0) {
    selectNode(filteredNodes.value[selectedIndex.value]);
  }
};

// Optimize input handler with debouncing
const handleInput = () => {
  debouncedSearch();
};

const selectNode = (node) => {
  searchQuery.value = node.name;
  showDropdown.value = false;
  selectedIndex.value = -1;
  emit('updateSelectedNode', node.id.toString());
};

const handleBlur = () => {
  setTimeout(() => {
    showDropdown.value = false;
  }, 200);
};

// Memoize total connections computation
const totalConnections = computed(() => {
  return (props.selectedNodeConnections?.incoming?.length || 0) +
         (props.selectedNodeConnections?.outgoing?.length || 0);
});

// Optimize watchers by removing deep watching where possible
watch(() => props.selectedNodeConnections?.incoming?.length, (newVal, oldVal) => {
  if (newVal !== oldVal) {
    console.log('NodeInfoPanel - Incoming connections updated:', newVal);
  }
});

watch(() => props.selectedNodeConnections?.outgoing?.length, (newVal, oldVal) => {
  if (newVal !== oldVal) {
    console.log('NodeInfoPanel - Outgoing connections updated:', newVal);
  }
});

watch(() => props.selectedNodeInfo, (newVal) => {
  if (!newVal) {
    searchQuery.value = '';
    showDropdown.value = false;
  }
}, { immediate: true });

onMounted(() => {
  console.log('NodeInfoPanel mounted with connections:', {
    incoming: props.selectedNodeConnections?.incoming?.length || 0,
    outgoing: props.selectedNodeConnections?.outgoing?.length || 0
  });
});
</script> 