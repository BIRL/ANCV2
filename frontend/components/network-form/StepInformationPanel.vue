<template>
  <div
    :class="[
      'rounded-lg p-6 overflow-y-auto',
      props.currentStep.colors.bg || 'bg-gray-50',
    ]"
  >
    <div class="space-y-4">
      <div class="prose prose-sm text-gray-700">
        <p v-html="props.currentStep.detailDescription"></p>
      </div>

      <div
        v-if="props.currentStep.whatThisStepDoes"
        class="bg-white rounded-md p-4 border border-gray-200"
      >
        <h4 class="font-medium text-gray-900 mb-2">What this step does:</h4>
        <ul class="text-sm text-gray-600 space-y-1">
          <li
            v-for="detail in props.currentStep.whatThisStepDoes"
            :key="detail"
            class="flex items-start"
          >
            <Icon
              name="heroicons:check-circle"
              class="w-4 h-4 text-green-500 mt-0.5 mr-2 flex-shrink-0"
            />
            {{ detail }}
          </li>
        </ul>
      </div>

      <div
        v-if="props.currentStep.tips"
        class="bg-blue-50 rounded-md p-4 border border-blue-200"
      >
        <h4 class="font-medium text-blue-900 mb-2 flex items-center">
          <Icon name="heroicons:light-bulb" class="w-4 h-4 mr-2" />
          Tips
        </h4>
        <ul class="text-sm text-blue-800 space-y-1">
          <li
            v-for="tip in props.currentStep.tips"
            :key="tip"
            class="flex items-start"
          >
            <span
              class="w-1.5 h-1.5 bg-blue-400 rounded-full mt-2 mr-2 flex-shrink-0"
            ></span>
            {{ tip }}
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { FormStep } from "@/types/stepTypes";

interface StepInfo {
  title: string;
  description: string;
  details?: string[];
  tips?: string[];
}

const props = defineProps<{
  currentStep: FormStep;
}>();
</script>
