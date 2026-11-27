<script setup lang="ts">
import { ref, watch, nextTick, computed } from "vue";
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import type { FormStep } from "@/types/stepTypes";
import { vAutoAnimate } from "@formkit/auto-animate/vue";

const props = defineProps<{
  steps: FormStep[];
  currentStep: FormStep;
}>();

const emit = defineEmits<{
  (e: "step-click", step: number): void;
}>();

// Computed function to get step colors based on state
const getStepColors = (step: FormStep, isCurrentStep: boolean) => {
  if (step.validated && !isCurrentStep) {
    return {
      container: `${step.colors.bg} ${step.colors.border}`,
      indicator: `${step.colors.indicatorBg} ${step.colors.indicatorBorder}`,
      textColor: step.colors.selectedBorder
        .replace("border-", "text-")
        .replace("-400", "-600"),
    };
  } else if (isCurrentStep) {
    return {
      container: `${step.colors.bg} border-l-4 ${step.colors.selectedBorder} shadow-lg`,
      indicator: `${step.colors.indicatorBg} ${step.colors.indicatorBorder}`,
      textColor: step.colors.selectedBorder
        .replace("border-", "text-")
        .replace("-400", "-600"),
    };
  } else {
    return {
      container: `bg-gray-50 border-gray-200 border-l-1 ${step.colors.hoverBorder}`,
      indicator: `bg-gray-100 border-gray-400 ${step.colors.hoverBorder}`,
      textColor: `text-gray-600`,
    };
  }
};
</script>

<template>
  <div class="h-full">
    <ScrollArea class="h-full pr-3">
      <div class="space-y-2">
        <!-- Step 1: Cancer Type Selection (Individual) -->
        <div
          v-for="step in props.steps.filter((s) => s.number === 1)"
          :key="step.number"
          v-auto-animate
          class="flex items-center p-2 rounded-lg border transition-all duration-200 h-10"
          :class="[
            getStepColors(step, currentStep.number === step.number).container,
            step.visited
              ? 'hover:cursor-pointer'
              : 'hover:cursor-not-allowed opacity-50',
          ]"
          @click="step.visited && emit('step-click', step.number)"
        >
          <span
            class="w-5 h-5 rounded-full flex items-center justify-center mr-2 text-xs font-medium border-2 transition-all duration-200"
            :class="[
              getStepColors(step, currentStep.number === step.number).indicator,
              getStepColors(step, currentStep.number === step.number).textColor,
            ]"
          >
            {{ step.number }}
          </span>
          <span class="text-sm"> {{ step.title }} </span>
          <!-- Validation indicators -->
          <Icon
            name="material-symbols:check"
            v-if="step.validated && currentStep.number !== step.number"
            class="ml-auto text-green-500 text-xl"
          >
          </Icon>
          <span
            v-if="step.skipped"
            class="ml-auto text-red-500 text-xl font-bold"
            >−</span
          >
        </div>

        <!-- Node Acquisition Group (Steps 2-8) -->
        <div class="border rounded-lg p-2 transition-colors duration-200">
          <h3 class="mb-1 text-sm font-medium text-gray-600">
            Node Acquisition
          </h3>
          <div class="space-y-2">
            <div
              v-for="step in props.steps.filter(
                (s) => s.number >= 2 && s.number <= 8
              )"
              :key="step.number"
              v-auto-animate
              class="flex items-center p-2 rounded-lg border transition-all duration-200 h-10"
              :class="[
                getStepColors(step, currentStep.number === step.number)
                  .container,
                step.visited
                  ? 'hover:cursor-pointer'
                  : 'hover:cursor-not-allowed opacity-50',
              ]"
              @click="step.visited && emit('step-click', step.number)"
            >
              <span
                class="w-5 h-5 rounded-full flex items-center justify-center mr-2 text-xs font-medium border-2 transition-all duration-200"
                :class="[
                  getStepColors(step, currentStep.number === step.number)
                    .indicator,
                  getStepColors(step, currentStep.number === step.number)
                    .textColor,
                ]"
              >
                {{ step.number }}
              </span>
              <span class="text-sm"> {{ step.title }} </span>
              <!-- Validation indicators -->
              <Icon
                name="material-symbols:check"
                v-if="step.validated && currentStep.number !== step.number"
                class="ml-auto text-green-500 text-xl"
              >
              </Icon>
              <span
                v-if="step.skipped && currentStep.number !== step.number"
                class="ml-auto text-red-500 text-xl font-bold"
                >−</span
              >
            </div>
          </div>
        </div>

        <!-- Remaining steps (9+) -->
        <div
          v-for="step in props.steps.filter((s) => s.number > 8)"
          :key="step.number"
          v-auto-animate
          class="flex items-center p-2 rounded-lg border transition-all duration-200 h-10"
          :class="[
            getStepColors(step, currentStep.number === step.number).container,
            step.visited
              ? 'hover:cursor-pointer'
              : 'hover:cursor-not-allowed opacity-50',
          ]"
          @click="step.visited && emit('step-click', step.number)"
        >
          <span
            class="w-5 h-5 rounded-full flex items-center justify-center mr-2 text-xs font-medium border-2 transition-all duration-200"
            :class="[
              getStepColors(step, currentStep.number === step.number).indicator,
              getStepColors(step, currentStep.number === step.number).textColor,
            ]"
          >
            {{ step.number }}
          </span>
          <span class="text-sm"> {{ step.title }} </span>
          <!-- Validation indicators -->
          <Icon
            name="material-symbols:check"
            v-if="step.validated && currentStep.number !== step.number"
            class="ml-auto text-green-500 text-xl"
          >
          </Icon>
          <span
            v-if="step.skipped && currentStep.number !== step.number"
            class="ml-auto text-red-500 text-lg font-bold"
            >−</span
          >
        </div>
      </div>
      <ScrollBar />
    </ScrollArea>
  </div>
</template>
