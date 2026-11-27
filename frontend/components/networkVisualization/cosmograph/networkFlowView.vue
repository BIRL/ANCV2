<template>
  <div class="space-y-4">
    <!-- Flow Diagram Header -->
    <div class="text-center">
      <h4 class="text-sm font-semibold text-gray-700 mb-2">Network Flow</h4>
      <div
        class="flex items-center justify-center space-x-2 text-xs text-gray-500"
      >
        <div class="flex items-center">
          <div class="w-2 h-2 bg-green-500 rounded-full mr-1"></div>
          <span>Incoming</span>
        </div>
        <Icon name="mdi:arrow-right" class="w-3 h-3" />
        <div
          class="px-2 py-1 bg-purple-100 rounded text-purple-700 font-medium"
        >
          {{ selectedNode?.name || "Selected Node" }}
        </div>
        <Icon name="mdi:arrow-right" class="w-3 h-3" />
        <div class="flex items-center">
          <span>Outgoing</span>
          <div class="w-2 h-2 bg-blue-500 rounded-full ml-1"></div>
        </div>
      </div>
    </div>

    <!-- Incoming Section -->
    <div v-if="incomingNodes.length > 0" class="space-y-2">
      <div class="flex items-center justify-between">
        <h5 class="text-xs font-medium text-green-700 flex items-center">
          <Icon name="mdi:arrow-down" class="w-3 h-3 mr-1" />
          Incoming Nodes ({{ incomingNodes.length }})
        </h5>
        <button
          @click="expandedSections.incoming = !expandedSections.incoming"
          class="text-xs text-gray-500 hover:text-gray-700"
        >
          {{ expandedSections.incoming ? "Collapse" : "Expand" }}
        </button>
      </div>

      <div v-if="expandedSections.incoming" class="space-y-1">
        <div
          v-for="node in incomingNodes"
          :key="node.id"
          class="flex items-center p-2 bg-green-50 rounded border border-green-200 hover:border-green-300 hover:bg-green-100 transition-all cursor-pointer group"
          @click="$emit('node-selected', node)"
        >
          <div
            class="w-2 h-2 bg-green-500 rounded-full mr-2 flex-shrink-0"
          ></div>
          <div class="flex-1 min-w-0">
            <div class="font-medium text-gray-900 truncate">
              {{ node.name }}
            </div>
            <div class="text-xs text-gray-500 font-mono">{{ node.id }}</div>
          </div>
          <Icon
            name="mdi:chevron-right"
            class="w-4 h-4 text-green-500 group-hover:text-green-600"
          />
        </div>
      </div>

      <!-- Compact View -->
      <div v-else class="flex flex-wrap gap-1">
        <div
          v-for="node in incomingNodes.slice(0, 6)"
          :key="node.id"
          class="px-2 py-1 bg-green-100 rounded text-xs text-green-700 cursor-pointer hover:bg-green-200 transition-colors"
          @click="$emit('node-selected', node)"
          :title="node.name"
        >
          {{
            node.name.length > 15
              ? node.name.substring(0, 15) + "..."
              : node.name
          }}
        </div>
        <div
          v-if="incomingNodes.length > 6"
          class="px-2 py-1 bg-green-100 rounded text-xs text-green-700"
        >
          +{{ incomingNodes.length - 6 }} more
        </div>
      </div>
    </div>

    <!-- Selected Node Info -->
    <div class="p-3 bg-purple-50 rounded-lg border border-purple-200">
      <div class="text-center">
        <div class="w-3 h-3 bg-purple-500 rounded-full mx-auto mb-1"></div>
        <div class="font-medium text-purple-900">{{ selectedNode?.name }}</div>
        <div class="text-xs text-purple-600 font-mono">
          {{ selectedNode?.id }}
        </div>
      </div>
    </div>

    <!-- Outgoing Section -->
    <div v-if="outgoingNodes.length > 0" class="space-y-2">
      <div class="flex items-center justify-between">
        <h5 class="text-xs font-medium text-blue-700 flex items-center">
          <Icon name="mdi:arrow-up" class="w-3 h-3 mr-1" />
          Outgoing Nodes ({{ outgoingNodes.length }})
        </h5>
        <button
          @click="expandedSections.outgoing = !expandedSections.outgoing"
          class="text-xs text-gray-500 hover:text-gray-700"
        >
          {{ expandedSections.outgoing ? "Collapse" : "Expand" }}
        </button>
      </div>

      <div v-if="expandedSections.outgoing" class="space-y-1">
        <div
          v-for="node in outgoingNodes"
          :key="node.id"
          class="flex items-center p-2 bg-blue-50 rounded border border-blue-200 hover:border-blue-300 hover:bg-blue-100 transition-all cursor-pointer group"
          @click="$emit('node-selected', node)"
        >
          <div
            class="w-2 h-2 bg-blue-500 rounded-full mr-2 flex-shrink-0"
          ></div>
          <div class="flex-1 min-w-0">
            <div class="font-medium text-gray-900 truncate">
              {{ node.name }}
            </div>
            <div class="text-xs text-gray-500 font-mono">{{ node.id }}</div>
          </div>
          <Icon
            name="mdi:chevron-right"
            class="w-4 h-4 text-blue-500 group-hover:text-blue-600"
          />
        </div>
      </div>

      <!-- Compact View -->
      <div v-else class="flex flex-wrap gap-1">
        <div
          v-for="node in outgoingNodes.slice(0, 6)"
          :key="node.id"
          class="px-2 py-1 bg-blue-100 rounded text-xs text-blue-700 cursor-pointer hover:bg-blue-200 transition-colors"
          @click="$emit('node-selected', node)"
          :title="node.name"
        >
          {{
            node.name.length > 15
              ? node.name.substring(0, 15) + "..."
              : node.name
          }}
        </div>
        <div
          v-if="outgoingNodes.length > 6"
          class="px-2 py-1 bg-blue-100 rounded text-xs text-blue-700"
        >
          +{{ outgoingNodes.length - 6 }} more
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div
      v-if="incomingNodes.length === 0 && outgoingNodes.length === 0"
      class="text-center py-8 text-gray-500"
    >
      <Icon
        name="mdi:information-outline"
        class="w-8 h-8 mx-auto mb-2 text-gray-300"
      />
      <p class="text-sm">No connected nodes</p>
    </div>

    <!-- Quick Actions -->
    <div
      v-if="incomingNodes.length > 0 || outgoingNodes.length > 0"
      class="flex space-x-2"
    >
      <button
        @click="expandAll"
        class="flex-1 px-3 py-2 text-xs bg-gray-100 hover:bg-gray-200 rounded transition-colors"
      >
        Expand All
      </button>
      <button
        @click="collapseAll"
        class="flex-1 px-3 py-2 text-xs bg-gray-100 hover:bg-gray-200 rounded transition-colors"
      >
        Collapse All
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue";

const props = defineProps({
  selectedNode: {
    type: Object,
    default: null,
  },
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

const expandedSections = reactive({
  incoming: false,
  outgoing: false,
});

const expandAll = () => {
  expandedSections.incoming = true;
  expandedSections.outgoing = true;
};

const collapseAll = () => {
  expandedSections.incoming = false;
  expandedSections.outgoing = false;
};
</script>
