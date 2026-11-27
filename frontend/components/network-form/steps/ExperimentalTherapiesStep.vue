<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <ErrorAlert v-if="error" :error="error.message" :title="error.title" />
    <div v-if="!error">
      <FormField v-slot="{ componentField }" name="expTherapiesZScore">
        <FormItem>
          <FormLabel>Z-Score Threshold</FormLabel>
          <FormControl>
            <Input type="number" step="0.1" v-bind="componentField" />
          </FormControl>
          <FormDescription>
            The Z-score threshold for including experimental therapeutic targets
          </FormDescription>
          <div v-auto-animate>
            <FormMessage />
          </div>
        </FormItem>
      </FormField>

      <div v-auto-animate>
        <Separator class="my-4" />
        <FormField
          v-slot="{ value, handleChange }"
          name="downloadExpTherapiesFiles"
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download Experimental Therapies Files</FormLabel>
              <FormDescription>
                Download the experimental therapies analysis files after
                processing
              </FormDescription>
            </div>
          </FormItem>
        </FormField>
      </div>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="true"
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
import { Input } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/checkbox";
import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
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
  await props.form.setFieldValue("expTherapies", true);

  const result = await props.form.validateField("expTherapiesZScore");
  if (result.valid) {
    emit("next");
  }
};

const handleSkip = () => {
  props.form.setFieldValue("expTherapies", false);
  props.form.setFieldValue("expTherapiesZScore", -2.5);
  props.form.setFieldValue("downloadExpTherapiesFiles", true);
  emit("skip");
};
</script>
