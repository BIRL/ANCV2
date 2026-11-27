<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <ErrorAlert v-if="error" :error="error" title="Server Error" />

    <div v-if="pending" class="flex flex-col gap-1">
      <Skeleton class="h-5 w-20" />
      <Skeleton class="h-10 w-full" />
    </div>

    <FormField
      v-if="!pending && !error && cancerTypes.length > 0"
      v-slot="{ componentField }"
      name="cancerType"
    >
      <FormItem>
        <FormLabel>Type of Cancer</FormLabel>
        <FormControl>
          <Select v-bind="componentField">
            <SelectTrigger>
              <SelectValue placeholder="Select cancer type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem v-for="type in cancerTypes" :key="type" :value="type">
                {{ type }}
              </SelectItem>
            </SelectContent>
          </Select>
        </FormControl>
        <div v-auto-animate class="mt-2">
          <FormMessage />
        </div>
      </FormItem>
    </FormField>

    <template #footer>
      <StepNavigation
        :show-prev="false"
        :show-next="true"
        :show-skip="false"
        @prev="$emit('prev')"
        @next="handleNext"
        @skip="handleSkip"
      />
    </template>
  </BaseStepCard>
</template>

<script setup lang="ts">
import BaseStepCard from "../BaseStepCard.vue";
import StepNavigation from "../StepNavigation.vue";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { vAutoAnimate } from "@formkit/auto-animate/vue";
import { useForm } from "vee-validate";
import { computed, ref, onMounted } from "vue";
import { Skeleton } from "@/components/ui/skeleton";
import { useCancerTypes } from "@/components/networkVisualization/cytoscape/composables/useCancerTypes";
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
  const result = await props.form.validateField("cancerType");
  if (result.valid) {
    emit("next");
  }
};

const handleSkip = () => {
  // Set form field to skip value
  props.form.setFieldValue("cancerType", "");
  emit("skip");
};

const {
  cancerTypes,
  error: fetchError,
  pending,
  fetchCancerTypes,
} = useCancerTypes();

// const sortedCancerTypes = computed(() => {
//     if (!cancerTypes.value) return []
//     return [
//         ...cancerTypes.value.filter(type => type === "Head and Neck"),
//         ...cancerTypes.value.filter(type => type !== "Head and Neck")
//     ]
// })

onMounted(async () => {
  await fetchCancerTypes();
});

const error = computed(() => fetchError.value || null);
</script>
