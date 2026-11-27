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
      <Skeleton v-for="i in 8" :key="i" class="h-8 w-full" />
    </div>

    <div
      v-if="!pending && !error && repairPathways.length > 0"
      class="flex flex-col flex-1 space-y-4"
    >
      <FormField name="repairPathways" v-slot="{ value, handleChange }">
        <FormItem
          v-for="pathway in repairPathways"
          :key="pathway"
          class="flex items-center space-x-2"
        >
          <FormControl>
            <Checkbox
              :checked="value?.includes(pathway)"
              @update:checked="
                (checked) =>
                  handleRepairPathwayChange(
                    checked,
                    pathway,
                    value,
                    handleChange
                  )
              "
            />
          </FormControl>
          <FormLabel>{{ pathway }}</FormLabel>
        </FormItem>
      </FormField>

      <div v-auto-animate>
        <Separator
          v-if="props.form.values.repairPathways?.length > 0"
          class="my-4"
        />
        <FormField
          v-if="props.form.values.repairPathways?.length > 0"
          v-slot="{ value, handleChange }"
          name="downloadRepairPathwaysFiles"
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download Repair Pathways Files</FormLabel>
              <FormDescription>
                Download the repair pathways analysis files after processing
              </FormDescription>
            </div>
          </FormItem>
        </FormField>
      </div>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="props.form.values.repairPathways?.length > 0"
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
import { useRepairPathways } from "@/components/networkVisualization/cytoscape/composables/useRepairPathways";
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

const {
  repairPathways,
  error: fetchError,
  pending,
  fetchRepairPathways,
} = useRepairPathways();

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
  await fetchRepairPathways();
});

const error = computed(() => {
  if (localError.value) {
    return localError.value.message;
  }
  return fetchError.value || null;
});

const handleRepairPathwayChange = (
  checked: boolean,
  pathway: string,
  currentValue: string[],
  handleChange: (value: string[]) => void
) => {
  const newValue = checked
    ? [...(currentValue || []), pathway]
    : (currentValue || []).filter((p: string) => p !== pathway);

  handleChange(newValue);

  // Reset download files when no pathways are selected
  if (newValue.length === 0) {
    props.form.setFieldValue("downloadRepairPathwaysFiles", false);
  }
};

const handleNext = async () => {
  const result = await props.form.validateField("repairPathways");
  if (result.valid) {
    emit("next");
  }
};

const handleSkip = () => {
  props.form.setFieldValue("repairPathways", []);
  props.form.setFieldValue("downloadRepairPathwaysFiles", false);
  emit("skip");
};
</script>
