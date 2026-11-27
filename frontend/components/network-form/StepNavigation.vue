<template>
  <div class="flex justify-between gap-4" v-auto-animate>
    <Button
      v-if="showPrev"
      type="button"
      @click="$emit('prev')"
      class="shadow"
      variant="outline"
    >
      <Icon name="mingcute:left-line" /> Previous
    </Button>
    <div v-else class="w-full"></div>
    <div class="flex gap-4">
      <Button
        type="button"
        v-if="showSkip"
        @click="$emit('skip')"
        class="shadow"
        variant="outline"
      >
        Skip
      </Button>
      <Button
        type="button"
        v-if="showNext"
        @click="$emit('next')"
        class="shadow"
      >
        Next
        <Icon name="mingcute:right-line" />
      </Button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { vAutoAnimate } from "@formkit/auto-animate/vue";

const props = withDefaults(
  defineProps<{
    showPrev: boolean;
    showNext: boolean;
    showSkip: boolean;
  }>(),
  {
    showPrev: true,
    showNext: true,
    showSkip: true,
  }
);

defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();
</script>
