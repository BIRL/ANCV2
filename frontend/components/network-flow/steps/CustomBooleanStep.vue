<template>
  <BaseStepCard
    :form-step="formSteps"
    title="Boolean Modelling (your data)"
    description="Learn Boolean rules from the tumor samples in your uploaded counts, instead of a TCGA project."
  >
    <!-- No valid upload yet: upload here (same files as step 2) -->
    <template v-if="!data.state.report?.ok">
      <p class="text-sm text-muted-foreground">
        Upload your counts and metadata here, or in step 2. Both steps use the
        same files.
      </p>
      <CustomDataUploader :data="data" />
    </template>

    <ErrorAlert
      v-else-if="!data.state.report.booleanAllowed"
      title="Not enough tumor samples"
      :error="`Boolean modelling needs at least ${BOOLEAN_MIN_TUMOR_SAMPLES_BLOCK} tumor samples. Your data has ${data.state.report.summary?.tumorSamples ?? 0}.`"
    />

    <div v-else class="flex flex-col gap-y-4">
      <div class="rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm">
        Using <strong>{{ data.state.report.summary?.tumorSamples }}</strong> tumor
        samples from {{ data.state.countsFile?.name }}.
        <span
          v-if="(data.state.report.summary?.tumorSamples ?? 0) < BOOLEAN_MIN_TUMOR_SAMPLES_WARN"
          class="block text-amber-800"
        >
          Fewer than {{ BOOLEAN_MIN_TUMOR_SAMPLES_WARN }} samples: the learned rules may be unreliable.
        </span>
      </div>

      <ErrorAlert v-if="methodsError" :error="methodsError.message" :title="methodsError.title" />
      <p v-else-if="methodsPending" class="text-sm text-muted-foreground animate-pulse">
        Loading modelling methods…
      </p>

      <FormField v-else name="booleanModellingMethod" v-slot="{ componentField }">
        <FormItem class="space-y-4">
          <div>
            <FormLabel>Select Logical Rules Modeling Method</FormLabel>
            <FormDescription>Select one modeling method</FormDescription>
          </div>
          <FormControl>
            <RadioGroup v-bind="componentField">
              <div class="space-y-4">
                <FormItem
                  v-for="method in modellingMethods"
                  :key="method"
                  class="flex flex-row items-start space-x-3 space-y-0"
                >
                  <FormControl>
                    <RadioGroupItem :value="method" />
                  </FormControl>
                  <FormLabel>{{ method }}</FormLabel>
                </FormItem>
              </div>
            </RadioGroup>
          </FormControl>
          <FormMessage />
        </FormItem>
      </FormField>

      <FormField
        v-if="form.values.booleanModellingMethod"
        v-slot="{ value, handleChange }"
        name="downloadBooleanModellingFiles"
      >
        <FormItem class="flex flex-row items-start space-x-3 space-y-0">
          <FormControl>
            <Checkbox :checked="value" @update:checked="handleChange" />
          </FormControl>
          <div class="space-y-1 leading-none">
            <FormLabel>Download Logical Rules Modeling Files</FormLabel>
            <FormDescription>Download the modelling files after processing.</FormDescription>
          </div>
        </FormItem>
      </FormField>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="!!data.state.report?.booleanAllowed"
        :show-skip="false"
        :show-prev="true"
        @prev="emit('prev')"
        @next="handleNext"
      />
    </template>
  </BaseStepCard>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
import { useForm } from "vee-validate";
import BaseStepCard from "@/components/network-form/BaseStepCard.vue";
import StepNavigation from "@/components/network-form/StepNavigation.vue";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import CustomDataUploader from "../CustomDataUploader.vue";
import { Checkbox } from "@/components/ui/checkbox";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { useBooleanModellingMethods } from "@/components/networkVisualization/cytoscape/composables/useBooleanModellingMethods";
import {
  CUSTOM_PROJECT_ID,
  BOOLEAN_MIN_TUMOR_SAMPLES_BLOCK,
  BOOLEAN_MIN_TUMOR_SAMPLES_WARN,
} from "@/constants/customExpressionData";
import type { CustomExpressionData } from "@/composables/useCustomExpressionData";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  formSteps: FormStep;
  data: CustomExpressionData;
}>();

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
}>();

const {
  modellingMethods,
  error: methodsError,
  pending: methodsPending,
  fetchModellingMethods,
} = useBooleanModellingMethods();

// Unlike the TCGA step, the method list does not wait for a project list,
// so a failing project endpoint cannot block it.
onMounted(() => {
  fetchModellingMethods();
});

const handleNext = async () => {
  if (!props.data.state.report?.booleanAllowed) return;
  props.form.setFieldValue("booleanModelling", true);
  props.form.setFieldValue("booleanModellingProject", CUSTOM_PROJECT_ID);
  const result = await props.form.validateField("booleanModellingMethod");
  if (result.valid) emit("next");
};
</script>
