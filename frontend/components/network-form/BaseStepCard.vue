<template>
  <div class="h-full flex flex-col shadow-lg max-h-full overflow-hidden">
    <div
      :class="[
        'rounded-lg border shadow-sm flex flex-col h-full max-h-full bg-white overflow-hidden',
        getStepCardColor().cardBorder,
      ]"
    >
      <div
        :class="[
          'flex flex-col space-y-1.5 px-6 py-4 border-b flex-shrink-0',
          getStepCardColor().headerBorder,
        ]"
      >
        <div class="flex items-center gap-2">
          <div
            :class="[
              'flex items-center justify-center w-8 h-8 rounded-full border-2 font-medium',
              getStepCardColor().stepIndicator,
            ]"
          >
            {{ props.formStep.number }}
          </div>
          <h3 class="text-2xl font-semibold leading-none tracking-tight">
            {{ title }}
          </h3>
        </div>
        <p class="text-sm text-muted-foreground">{{ description }}</p>
      </div>
      <div class="flex-1 flex flex-col min-h-0 overflow-hidden">
        <ScrollArea class="flex-1 px-5 py-4" type="always">
          <div class="space-y-4 px-1">
            <slot />
          </div>
          <ScrollBar />
        </ScrollArea>
        <div
          :class="[
            'px-6 py-4 border-t flex-shrink-0',
            getStepCardColor().footerBorder,
          ]"
        >
          <slot name="footer" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  formStep: FormStep;
  title: string;
  description: string;
}>();

// Function to get color for step cards based on formStep colors
const getStepCardColor = () => {
  const colors = props.formStep.colors;

  // Extract color name from the border class (e.g., "border-red-200" -> "red")
  const colorName = colors.border.replace("border-", "").replace("-200", "");

  return {
    cardBorder: colors.border,
    headerBorder: colors.border,
    footerBorder: colors.border,
    stepIndicator: `${colors.indicatorBorder} text-${colorName}-700 ${colors.indicatorBg}`,
  };
};
</script>
