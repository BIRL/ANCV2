<template>
  <div class="p-1 flex flex-col gap-1 absolute top-0 left-0">
    <Button variant="outline" size="icon" @click="zoomIn" title="Zoom In" class="shadow">
        <Icon name="iconamoon:zoom-in-light" class="text-xl" />
    </Button>
    <Button variant="outline" size="icon" @click="zoomOut" title="Zoom Out" class="shadow">
        <Icon name="iconamoon:zoom-out-light" class="text-xl" />
    </Button>
    <Button variant="outline" size="icon" @click="fitToView" title="Fit to View" class="shadow">
        <Icon name="material-symbols:filter-center-focus" class="text-xl" />
    </Button>
    <Button variant="outline" size="icon" @click="toggleLayout" :title="`Switch to ${getNextLayout()} Layout`" class="shadow">
        <Icon name="carbon:chart-relationship" class="text-xl" />
    </Button>
  </div>
</template>

<script setup>
import { Button } from '@/components/ui/button';

const props = defineProps({
  currentLayout: {
    type: String,
    required: true
  }
});

const emit = defineEmits(['zoom-in', 'zoom-out', 'fit-to-view', 'toggle-layout']);

const zoomIn = () => emit('zoom-in');
const zoomOut = () => emit('zoom-out');
const fitToView = () => emit('fit-to-view');
const toggleLayout = () => emit('toggle-layout');

const getNextLayout = () => {
  const layouts = ['cose', 'grid', 'circle'];
  const currentIndex = layouts.indexOf(props.currentLayout);
  const nextIndex = (currentIndex + 1) % layouts.length;
  const layoutNames = {
    'cose': 'Force-Directed',
    'grid': 'Grid',
    'circle': 'Circle'
  };
  return layoutNames[layouts[nextIndex]];
};
</script> 