<template>
    <Stepper orientation="vertical" class="flex flex-col justify-start gap-10">
        <StepperItem
            v-for="step in steps"
            :key="step.step"
            :step="step.step"
            v-slot="{ state }"
            class="flex items-start"
        >

            <div class="flex flex-row justify-center items-center space-x-4">
            <StepperTrigger >
                <Button
                size="icon"
                class="rounded-full shrink-0"
                :class="[
                    getStepState(step.step - 1) === 'completed' ? 'bg-green-600 text-white' :
                    getStepState(step.step - 1) === 'active' ? 'bg-primary text-white' :
                    'bg-black text-white',
                    getStepState(step.step - 1) === 'active' && 'ring-2 ring-primary ring-offset-4'
                ]"
                >
                <div class="flex items-center">
                    <Check v-if="getStepState(step.step - 1) === 'completed'" />
                    <Circle v-else-if="getStepState(step.step - 1) === 'active'" />
                    <span
                    class="text-xl font-normal"
                    :class="[]"
                    >
                    {{ step.step }}
                    </span>
                </div>
                </Button>
            </StepperTrigger>

            <StepperTitle
                :class="[
                getStepState(step.step - 1) === 'completed' ? 'text-green-600' :
                getStepState(step.step - 1) === 'active' ? ' text-primary' :
                'text-black'
                ]"
                class="text-xl font-normal transition break-words overflow-hidden"
                style="white-space: normal; word-wrap: break-word;"
            >
                {{ step.title }}
            </StepperTitle>
            </div>
        </StepperItem>
    </Stepper>

</template>

<script lang="ts" setup>
import { Stepper, StepperDescription, StepperItem, StepperSeparator, StepperTitle, StepperTrigger } from '@/components/ui/stepper'

import { defineProps } from "vue";

// Define props for FormStepper
defineProps({
  steps: {
    type: Array,
    required: true,
  },
  getStepState: {
    type: Function,
    required: true,
  },
  goToStep: {
    type: Function,
    required: true,
  },
});

</script>

<style>
</style>