<template>
  <!-- Step Card Header -->
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <ErrorAlert v-if="error" :error="error.message" :title="error.title" />
    <!-- Form Field for Mutational Frequency -->
    <div v-if="!error" class="flex flex-col gap-4">
      <FormField
        name="getFrequentlyMutatedNodes"
        v-slot="{ value, handleChange }"
      >
        <FormItem class="flex items-center space-x-2">
          <FormControl>
            <Checkbox
              :checked="value"
              @update:checked="
                (checked) =>
                  handleMutationalFrequencyChange(checked, handleChange)
              "
              validateOnChange
            />
          </FormControl>
          <FormLabel>Acquire Nodes Based on Mutational Frequency</FormLabel>
        </FormItem>
      </FormField>

      <!-- Separator -->
      <div v-auto-animate>
        <Separator
          v-if="props.form.values.getFrequentlyMutatedNodes"
          class="my-4"
        />

        <!-- Form Field for Download Mutational Frequency Files -->
        <FormField
          v-if="props.form.values.getFrequentlyMutatedNodes"
          v-slot="{ value, handleChange }"
          name="downloadFrequentlyMutatedNodesFiles"
          validateOnChange
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox
                :checked="value"
                @update:checked="handleChange"
                validateOnChange
              />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download Mutational Frequency Files</FormLabel>
              <FormDescription>
                Download the mutational frequency analysis files after
                processing
              </FormDescription>
            </div>
          </FormItem>
        </FormField>
      </div>
    </div>

    <!-- Step Navigation -->
    <template #footer>
      <StepNavigation
        :show-next="props.form.values.getFrequentlyMutatedNodes"
        :show-skip="true"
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
import { Separator } from "@/components/ui/separator";
import { Checkbox } from "@/components/ui/checkbox";
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormDescription,
} from "@/components/ui/form";
import { useForm } from "vee-validate";
import { vAutoAnimate } from "@formkit/auto-animate/vue";
import StepNavigation from "../StepNavigation.vue";
import { onMounted, ref } from "vue";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  formSteps: FormStep;
}>();

const error = ref<{ message: string; title: string } | null>(null);

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();

onMounted(() => {
  if (!props.form.values.cancerType) {
    error.value = {
      title: "Cancer Type Required",
      message:
        "Please go back to step 1 and select a cancer type before proceeding",
    };
  }
});

const handleNext = async () => {
  const result = await props.form.validateField("getFrequentlyMutatedNodes");
  if (result.valid) {
    emit("next");
  }
};

const handleMutationalFrequencyChange = (
  checked: boolean,
  handleChange: (value: boolean) => void
) => {
  handleChange(checked);
  if (!checked) {
    // Reset download files when mutational frequency is disabled
    props.form.setFieldValue("downloadFrequentlyMutatedNodesFiles", false);
  }
};

const handleSkip = () => {
  props.form.setFieldValue("getFrequentlyMutatedNodes", false);
  props.form.setFieldValue("downloadFrequentlyMutatedNodesFiles", false);
  emit("skip");
};
</script>
