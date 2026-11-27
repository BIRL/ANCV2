<template>
  <div class="space-y-4">
    <!-- Summary Cards -->
    <div class="grid grid-cols-2 gap-3">
      <div
        class="p-3 bg-gradient-to-br from-green-50 to-green-100 rounded-lg border border-green-200 cursor-pointer hover:shadow-md transition-all"
        @click="activeView = 'incoming'"
        :class="{ 'ring-2 ring-green-300': activeView === 'incoming' }"
      >
        <div class="flex items-center justify-between">
          <div>
            <div class="text-lg font-bold text-green-700">
              {{ incomingNodes.length }}
            </div>
            <div class="text-xs text-green-600">Incoming</div>
          </div>
          <Icon name="mdi:arrow-down" class="w-5 h-5 text-green-600" />
        </div>
      </div>

      <div
        class="p-3 bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg border border-blue-200 cursor-pointer hover:shadow-md transition-all"
        @click="activeView = 'outgoing'"
        :class="{ 'ring-2 ring-blue-300': activeView === 'outgoing' }"
      >
        <div class="flex items-center justify-between">
          <div>
            <div class="text-lg font-bold text-blue-700">
              {{ outgoingNodes.length }}
            </div>
            <div class="text-xs text-blue-600">Outgoing</div>
          </div>
          <Icon name="mdi:arrow-up" class="w-5 h-5 text-blue-600" />
        </div>
      </div>
    </div>

    <!-- Compact List View -->
    <div class="space-y-2">
      <div class="flex items-center justify-between">
        <h4 class="text-sm font-semibold text-gray-700">
          {{ activeView === "incoming" ? "Incoming" : "Outgoing" }} Nodes
        </h4>
        <div class="flex space-x-1">
          <button
            @click="viewMode = 'list'"
            :class="[
              'p-1 rounded text-xs',
              viewMode === 'list'
                ? 'bg-gray-200 text-gray-700'
                : 'text-gray-400 hover:text-gray-600',
            ]"
          >
            <Icon name="mdi:format-list-bulleted" class="w-4 h-4" />
          </button>
          <button
            @click="viewMode = 'grid'"
            :class="[
              'p-1 rounded text-xs',
              viewMode === 'grid'
                ? 'bg-gray-200 text-gray-700'
                : 'text-gray-400 hover:text-gray-600',
            ]"
          >
            <Icon name="mdi:view-grid" class="w-4 h-4" />
          </button>
        </div>
      </div>

      <!-- List View -->
      <div
        v-if="viewMode === 'list'"
        class="space-y-1 max-h-64 overflow-y-auto"
      >
        <div
          v-for="node in currentNodes"
          :key="node.id"
          class="flex items-center p-2 bg-white rounded border border-gray-200 hover:border-gray-300 hover:shadow-sm transition-all cursor-pointer group"
          @click="$emit('node-selected', node)"
        >
          <div
            :class="[
              'w-3 h-3 rounded-full mr-3 flex-shrink-0',
              activeView === 'incoming' ? 'bg-green-500' : 'bg-blue-500',
            ]"
          ></div>
          <div class="flex-1 min-w-0">
            <div class="font-medium text-gray-900 truncate">
              {{ node.name }}
            </div>
            <div class="text-xs text-gray-500 font-mono">{{ node.id }}</div>
          </div>
          <Icon
            :name="
              activeView === 'incoming'
                ? 'mdi:chevron-left'
                : 'mdi:chevron-right'
            "
            :class="[
              'w-4 h-4 text-gray-400 group-hover:text-gray-600 transition-colors',
              activeView === 'incoming'
                ? 'group-hover:text-green-500'
                : 'group-hover:text-blue-500',
            ]"
          />
        </div>
      </div>

      <!-- Grid View -->
      <div v-else class="grid grid-cols-2 gap-2 max-h-64 overflow-y-auto">
        <div
          v-for="node in currentNodes"
          :key="node.id"
          class="p-2 bg-white rounded border border-gray-200 hover:border-gray-300 hover:shadow-sm transition-all cursor-pointer text-center"
          @click="$emit('node-selected', node)"
        >
          <div
            :class="[
              'w-2 h-2 rounded-full mx-auto mb-1',
              activeView === 'incoming' ? 'bg-green-500' : 'bg-blue-500',
            ]"
          ></div>
          <div class="text-xs font-medium text-gray-900 truncate">
            {{ node.name }}
          </div>
          <div class="text-xs text-gray-500 font-mono truncate">
            {{ node.id }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";

const props = defineProps({
  incomingNodes: {
    type: Array,
    default: () => [],
  },
  outgoingNodes: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(["node-selected"]);

const activeView = ref("incoming");
const viewMode = ref("list"); // 'list' or 'grid'

const currentNodes = computed(() => {
  return activeView.value === "incoming"
    ? props.incomingNodes
    : props.outgoingNodes;
});
</script>
