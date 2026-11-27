<template>
  <div id="cy" ref="cyElement"></div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue';
import cytoscape from 'cytoscape';

const props = defineProps({
  elements: {
    type: Array,
    default: () => []
  },
  layout: {
    type: Object,
    default: () => ({ name: 'grid' })
  },
  styleSheet: {
    type: Array,
    default: () => []
  }
});

const emit = defineEmits(['init']);
const cyElement = ref(null);
const cy = ref(null);

// Default elements for empty state
const defaultElements = [

];

const initCytoscape = () => {
  const container = cyElement.value;
  
  
  const defaultStyle = [
    {
      selector: 'node',
      style: {
        'background-color': '#666',
        'label': 'data(id)'
      }
    },
    {
      selector: 'edge',
      style: {
        'width': 3,
        'line-color': '#ccc',
        'target-arrow-color': '#ccc',
        'target-arrow-shape': 'triangle',
        'curve-style': 'bezier'
      }
    }
  ];
  
  cy.value = cytoscape({
    container,
    elements: props.elements.length ? props.elements : defaultElements,
    style: props.styleSheet.length ? props.styleSheet : defaultStyle,
    layout: props.layout,
    wheelSensitivity: 10
  });
  
  // Emit the cytoscape instance for parent components to use if needed
  emit('init', cy.value);
};

const resize = () => {
  if (cy.value) {
    cy.value.resize();
    cy.value.fit();
  }
};
onMounted(() => {
  initCytoscape();
});

watch(() => props.elements, (newElements) => {
  if (cy.value) {
    cy.value.elements().remove();
    cy.value.add(newElements);
    cy.value.layout(props.layout).run();
  }
}, { deep: true });

watch(() => props.layout, (newLayout) => {
  if (cy.value) {
    cy.value.layout(newLayout).run();
  }
}, { deep: true });

watch(() => props.styleSheet, (newStyle) => {
  if (cy.value) {
    cy.value.style(newStyle);
  }
}, { deep: true });

onBeforeUnmount(() => {
  if (cy.value) {
    cy.value.destroy();
  }
});

// Expose methods that might be useful when using template refs
defineExpose({
  resize,
  getCy: () => cy.value
});
</script>

<style scoped>
#cy {
  width: 100%;
  height: 100%;
  min-height: 400px;
  position: relative;
}
</style>

