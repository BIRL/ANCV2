<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="props.formSteps.title"
    :description="props.formSteps.description"
  >
    <FormField v-slot="{ componentField }" name="userEmail">
      <FormItem>
        <FormLabel>Email Address</FormLabel>
        <FormControl>
          <Input
            type="email"
            placeholder="Enter your email"
            v-bind="componentField"
          />
        </FormControl>
        <FormDescription>
          We'll send updates and results to this email address
        </FormDescription>
        <div v-auto-animate>
          <FormMessage />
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
import { Input } from "@/components/ui/input";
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
  const result = await props.form.validateField("userEmail");
  if (result.valid) {
    emit("next");
  }
};

const handleSkip = () => {
  props.form.setFieldValue("userEmail", "");
  emit("skip");
};
</script>
