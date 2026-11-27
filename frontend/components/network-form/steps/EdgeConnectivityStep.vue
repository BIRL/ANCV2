<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="props.formSteps.title"
    :description="props.formSteps.description"
  >
    <FormField
      name="downloadEdgeConnectivityFiles"
      v-slot="{ value, handleChange }"
    >
      <FormItem class="flex flex-row items-start space-x-3 space-y-0">
        <FormControl>
          <Checkbox :checked="value" @update:checked="handleChange" />
        </FormControl>
        <div class="space-y-1 leading-none">
          <FormLabel>Download Edge Connectivity Files</FormLabel>
          <FormDescription>
            Download the edge connectivity analysis files after processing
          </FormDescription>
        </div>
      </FormItem>
    </FormField>

    <template #footer>
      <StepNavigation
        :show-next="true"
        :show-skip="false"
        :show-prev="true"
        @prev="$emit('prev')"
        @next="handleNext"
        @skip="handleSkip"
      />
    </template>
  </BaseStepCard>
</template>

<script setup lang="ts">
import BaseStepCard from "../BaseStepCard.vue";
import { Checkbox } from "@/components/ui/checkbox";
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormDescription,
} from "@/components/ui/form";
import { useForm } from "vee-validate";
import StepNavigation from "../StepNavigation.vue";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  formSteps: FormStep;
}>();

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();

const handleNext = async () => {
  const result = await props.form.validateField(
    "downloadEdgeConnectivityFiles"
  );
  if (result.valid) {
    emit("next");
  }
};

const handleSkip = () => {
  props.form.setFieldValue("downloadEdgeConnectivityFiles", false);
  emit("skip");
};
</script>
