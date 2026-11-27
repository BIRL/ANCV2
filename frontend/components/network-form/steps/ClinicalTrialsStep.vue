<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <ErrorAlert
      v-if="error"
      :error="error"
      :title="localError ? localError.title : 'Server Error'"
    />

    <div v-if="pending" class="flex flex-col gap-1">
      <Skeleton v-for="i in 5" :key="i" class="h-8 w-full" />
    </div>

    <div
      v-if="!pending && !error && trialPhases?.length > 0"
      class="flex flex-col flex-1 space-y-4"
    >
      <FormField name="clinicalTrialPhases" v-slot="{ value, handleChange }">
        <FormItem
          v-for="phase in trialPhases"
          :key="phase"
          class="flex items-center space-x-2"
        >
          <FormControl>
            <Checkbox
              :checked="value?.includes(phase)"
              @update:checked="
                (checked) =>
                  handleClinicalTrialChange(checked, phase, value, handleChange)
              "
            />
          </FormControl>
          <FormLabel>{{ phase }}</FormLabel>
        </FormItem>
      </FormField>

      <div v-auto-animate>
        <Separator
          v-if="props.form.values.clinicalTrialPhases?.length > 0"
          class="my-4"
        />
        <FormField
          v-if="props.form.values.clinicalTrialPhases?.length > 0"
          v-slot="{ value, handleChange }"
          name="downloadClinicalTrialsFiles"
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download In-Trial Therapies Files</FormLabel>
              <FormDescription>
                Download the in-trial therapies analysis files after processing
              </FormDescription>
            </div>
          </FormItem>
        </FormField>
      </div>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="props.form.values.clinicalTrialPhases?.length > 0"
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
import { computed, onMounted, ref } from "vue";
import { useClinicalTrials } from "@/components/networkVisualization/cytoscape/composables/useClinicalTrials";
import { Skeleton } from "@/components/ui/skeleton";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import { Button } from "@/components/ui/button";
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
  const result = await props.form.validateField("clinicalTrialPhases");
  if (result.valid) {
    emit("next");
  }
};

const {
  trialPhases,
  error: fetchError,
  pending,
  fetchTrialPhases,
} = useClinicalTrials();

const localError = ref<{ message: string; title: string } | null>(null);

onMounted(async () => {
  if (!props.form.values.cancerType) {
    localError.value = {
      title: "Cancer Type Required",
      message:
        "Please go back to step 1 and select a cancer type before proceeding",
    };
    return;
  }
  await fetchTrialPhases();
});

const error = computed(() => {
  if (localError.value) {
    return localError.value.message;
  }
  return fetchError.value || null;
});

const handleClinicalTrialChange = (
  checked: boolean,
  phase: string,
  currentValue: string[],
  handleChange: (value: string[]) => void
) => {
  const newValue = checked
    ? [...(currentValue || []), phase]
    : (currentValue || []).filter((p: string) => p !== phase);

  handleChange(newValue);

  // Reset download files when no trials are selected
  if (newValue.length === 0) {
    props.form.setFieldValue("downloadClinicalTrialsFiles", false);
  }
};

const handleSkip = () => {
  props.form.setFieldValue("clinicalTrialPhases", []);
  props.form.setFieldValue("downloadClinicalTrialsFiles", false);
  emit("skip");
};
</script>
