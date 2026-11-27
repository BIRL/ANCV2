<script setup lang="ts">
import { computed, watch } from "vue";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  totalSteps: number;
  currentStep: FormStep;
  formSteps: FormStep[];
}>();

const progressPercentage = computed(() => {
  const percentage = Math.round(
    (props.currentStep.number / props.totalSteps) * 100
  );
  return percentage;
});

// Function to get the appropriate background color for the progress bar
const getProgressBarColor = computed(() => {
  const stepNumber = props.currentStep.number;
  const colors = props.currentStep.colors;

  // Use the selectedBorder color and convert it to a background color
  const selectedBorder = colors.selectedBorder;
  const bgColor = selectedBorder.replace("border-", "bg-");

  console.log(
    `Step ${stepNumber}: Progress bar color: ${bgColor}, Selected border: ${selectedBorder}`
  );

  return bgColor;
});

// Function to get the background color as a CSS color value
const getProgressBarStyle = computed(() => {
  const stepNumber = props.currentStep.number;

  // Define color mappings for each step
  const colorMap: Record<number, string> = {
    1: "#f87171", // red-400
    2: "#fb923c", // orange-400
    3: "#f472b6", // pink-400
    4: "#818cf8", // indigo-400
    5: "#a78bfa", // purple-400
    6: "#38bdf8", // sky-400
    7: "#818cf8", // indigo-400
    8: "#22d3ee", // cyan-400
    9: "#2dd4bf", // teal-400
    10: "#34d399", // emerald-400
    11: "#4ade80", // green-400
    12: "#60a5fa", // blue-400
  };

  const backgroundColor = colorMap[stepNumber] || "#9ca3af"; // gray-400 as fallback

  console.log(`Step ${stepNumber}: Using background color: ${backgroundColor}`);

  return {
    backgroundColor,
    width: `${progressPercentage.value}%`,
    height: "0.625rem",
    borderRadius: "9999px",
    transition: "all 0.3s ease",
  };
});

// Watch for changes in currentStep to debug
watch(
  () => props.currentStep.number,
  (newStepNumber) => {
    console.log(`Step changed to: ${newStepNumber}`);
  },
  { immediate: true }
);
</script>

<template>
  <div class="mb-4">
    <div class="flex justify-between mb-2">
      <span class="text-sm"
        >Step {{ currentStep.number }} of {{ totalSteps }}</span
      >
    </div>
    <div class="w-full bg-gray-200 rounded-full h-2.5">
      <div
        :key="`progress-${currentStep.number}`"
        :style="getProgressBarStyle"
      ></div>
    </div>
  </div>
</template>
