<template>
  <!-- Step Card Header -->
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <!-- Error Alert -->
    <ErrorAlert
      v-if="error"
      :error="error ? error.message : error"
      :title="error ? error.title : 'Server Error'"
    />

    <!-- Loading Skeleton -->
    <div v-if="pending" class="flex flex-col gap-2">
      <div
        class="flex flex-row gap-1 items-center justify-center text-sm text-muted-foreground"
      >
        <Icon name="mingcute:loading-line" class="w-5 h-5 animate-spin" />
        Loading FDA approved therapies and their related drugs. Please wait...
      </div>
      <Skeleton v-for="i in 5" :key="i" class="h-8 w-full" />
    </div>

    <!-- Form Field for FDA Approved Therapies -->
    <div
      v-if="!pending && !error && therapiesWithDrugs.length > 0"
      class="flex flex-col flex-1 space-y-6"
      v-auto-animate
    >
      <!-- Form Field for FDA Approved Therapies -->
      <FormField
        name="fdaApprovedTherapies"
        v-slot="{ value, handleChange, errorMessage }"
      >
        <div class="space-y-4" v-auto-animate>
          <FormItem
            v-for="therapyData in therapiesWithDrugs"
            :key="therapyData.therapy_category"
            class="space-y-3"
          >
            <!-- Therapy Checkbox -->
            <div class="flex items-center space-x-2">
              <FormControl>
                <Checkbox
                  :checked="
                    isTherapySelected(therapyData.therapy_category, value)
                  "
                  @update:checked="
                    (checked) =>
                      handleTherapyChange(
                        checked,
                        therapyData.therapy_category,
                        value,
                        handleChange
                      )
                  "
                />
              </FormControl>
              <FormLabel>{{ therapyData.therapy_category }}</FormLabel>
            </div>

            <!-- Error for categories with no related drugs -->
            <div v-auto-animate>
              <div
                v-if="
                  hasBeenValidated &&
                  isTherapySelected(therapyData.therapy_category, value) &&
                  therapyData.drug_names.length === 0
                "
                class="ml-6 text-sm font-medium text-destructive"
              >
                No related drugs available for
                {{ therapyData.therapy_category }}. Please select a different
                therapy.
              </div>
            </div>

            <!-- Related Drugs Multi-Select (shown when therapy is selected) -->
            <Transition
              enter-active-class="transition-all duration-500 ease-out"
              enter-from-class="opacity-0 max-h-0"
              enter-to-class="opacity-100 max-h-96"
              leave-active-class="transition-all duration-500 ease-in"
              leave-from-class="opacity-100 max-h-96"
              leave-to-class="opacity-0 max-h-0"
            >
              <div
                v-if="isTherapySelected(therapyData.therapy_category, value)"
                class="ml-6 space-y-2 overflow-hidden"
              >
                <FormLabel class="text-sm text-gray-600"
                  >Select Related Drugs:</FormLabel
                >
                <div v-if="therapyData.drug_names.length > 0">
                  <Popover
                    v-model:open="popoverStates[therapyData.therapy_category]"
                  >
                    <PopoverTrigger as-child>
                      <Button
                        variant="outline"
                        :class="
                          cn(
                            'w-full justify-between font-normal',
                            getSelectedDrugsCount(
                              therapyData.therapy_category,
                              value
                            ) === 0 && 'text-muted-foreground'
                          )
                        "
                      >
                        <span
                          v-if="
                            getSelectedDrugsCount(
                              therapyData.therapy_category,
                              value
                            ) > 0
                          "
                        >
                          {{
                            getSelectedDrugsCount(
                              therapyData.therapy_category,
                              value
                            )
                          }}
                          drug(s) selected
                        </span>
                        <span v-else
                          >Select drugs for
                          {{ therapyData.therapy_category }}</span
                        >
                        <Icon
                          name="lucide:chevrons-up-down"
                          class="ml-2 h-3 w-3 shrink-0 opacity-50"
                        />
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent
                      class="p-0"
                      style="width: var(--radix-popover-trigger-width)"
                    >
                      <Command>
                        <CommandInput placeholder="Search drugs..." />
                        <CommandList>
                          <CommandEmpty>No drugs found.</CommandEmpty>
                          <CommandGroup>
                            <CommandItem
                              v-for="drug in therapyData.drug_names"
                              :key="drug"
                              :value="drug"
                              @select="
                                () =>
                                  handleDrugToggle(
                                    therapyData.therapy_category,
                                    drug,
                                    value,
                                    handleChange
                                  )
                              "
                            >
                              <Icon
                                :name="
                                  isDrugSelected(
                                    therapyData.therapy_category,
                                    drug,
                                    value
                                  )
                                    ? 'lucide:check'
                                    : 'lucide:circle'
                                "
                                :class="
                                  cn(
                                    'mr-2 h-4 w-4',
                                    isDrugSelected(
                                      therapyData.therapy_category,
                                      drug,
                                      value
                                    )
                                      ? 'opacity-100'
                                      : 'opacity-0'
                                  )
                                "
                              />
                              <span>{{ drug }}</span>
                            </CommandItem>
                          </CommandGroup>
                        </CommandList>
                      </Command>
                    </PopoverContent>
                  </Popover>

                  <!-- Schema-based error display -->

                  <FormDescription>
                    Select one or more drugs for
                    {{ therapyData.therapy_category }}. At least one drug must
                    be selected.
                  </FormDescription>
                  <div v-auto-animate>
                    <div
                      v-if="
                        hasBeenValidated &&
                        getTherapyError(
                          therapyData.therapy_category,
                          errorMessage
                        )
                      "
                      class="text-sm font-medium text-destructive mt-2"
                    >
                      {{
                        getTherapyError(
                          therapyData.therapy_category,
                          errorMessage
                        )
                      }}
                    </div>
                  </div>

                  <!-- Selected drugs display -->
                  <div
                    v-if="
                      getSelectedDrugsForTherapy(
                        therapyData.therapy_category,
                        value
                      ).length > 0
                    "
                    class="flex flex-wrap gap-2 mt-3"
                    v-auto-animate
                  >
                    <div
                      v-for="drug in getSelectedDrugsForTherapy(
                        therapyData.therapy_category,
                        value
                      )"
                      :key="drug"
                      class="flex items-center gap-1 px-3 py-1 text-sm bg-secondary rounded-md"
                    >
                      <span>{{ drug }}</span>
                      <button
                        type="button"
                        @click="
                          () =>
                            handleDrugToggle(
                              therapyData.therapy_category,
                              drug,
                              value,
                              handleChange
                            )
                        "
                        class="text-muted-foreground hover:text-foreground"
                      >
                        <Icon name="lucide:x" class="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                </div>
                <div v-else class="text-sm text-gray-500">
                  No related drugs available for this therapy.
                </div>
              </div>
            </Transition>

            <!-- Separator after each therapy category -->
            <Transition
              enter-active-class="transition-all duration-300 ease-out"
              enter-from-class="opacity-0"
              enter-to-class="opacity-100"
              leave-active-class="transition-all duration-200 ease-in"
              leave-from-class="opacity-100"
              leave-to-class="opacity-0"
            >
              <Separator
                v-if="isTherapySelected(therapyData.therapy_category, value)"
                class="my-4"
              />
            </Transition>
          </FormItem>
        </div>
      </FormField>

      <!-- Separator -->
      <div v-auto-animate>
        <Separator
          v-if="props.form.values.fdaApprovedTherapies?.length > 0"
          class="my-4"
        />

        <!-- Form Field for Download FDA Approved Therapies Files -->
        <FormField
          v-if="props.form.values.fdaApprovedTherapies?.length > 0"
          v-slot="{ value, handleChange }"
          name="downloadFdaApprovedTherapiesFiles"
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download FDA Approved Therapies Files</FormLabel>
              <FormDescription>
                Download the FDA approved therapies analysis files after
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
        :show-next="props.form.values.fdaApprovedTherapies?.length > 0"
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
import { Button } from "@/components/ui/button";
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormDescription,
  FormMessage,
} from "@/components/ui/form";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { useForm } from "vee-validate";
import { vAutoAnimate } from "@formkit/auto-animate/vue";
import { ref, onMounted } from "vue";
import { Skeleton } from "@/components/ui/skeleton";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import { cn } from "@/lib/utils";
import StepNavigation from "../StepNavigation.vue";
import type { FormStep } from "@/types/stepTypes";

interface TherapyWithDrugs {
  therapy_category: string;
  drug_names: string[];
}

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  therapiesWithDrugs: TherapyWithDrugs[];
  pending: boolean;
  error: any;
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

// Track popover states for each therapy
const popoverStates = ref<Record<string, boolean>>({});
// Track if validation has been attempted
const hasBeenValidated = ref(false);

const handleNext = async () => {
  hasBeenValidated.value = true;

  // Check if any selected therapies have no available drugs
  const currentValue = props.form.values.fdaApprovedTherapies || [];
  const hasTherapyWithoutDrugs = currentValue.some((therapy: any) => {
    const therapyData = props.therapiesWithDrugs.find(
      (t) => t.therapy_category === therapy.therapy
    );
    return therapyData && therapyData.drug_names.length === 0;
  });

  if (hasTherapyWithoutDrugs) {
    // Don't proceed if there are therapies without available drugs
    return;
  }

  const result = await props.form.validateField("fdaApprovedTherapies");
  if (result.valid) {
    emit("next");
  }
};

// Get validation error for a specific therapy from schema validation
const getTherapyError = (
  therapyName: string,
  fieldError: string | undefined
) => {
  if (!fieldError) return null;

  // Check if the error is related to this specific therapy
  const currentValue = props.form.values.fdaApprovedTherapies || [];
  const therapy = currentValue.find((t: any) => t.therapy === therapyName);

  if (!therapy) return null;

  // If this therapy has no drugs selected, show the error
  if (!therapy.relatedDrugs || therapy.relatedDrugs.length === 0) {
    return fieldError;
  }

  return null;
};

// Check if a therapy is selected
const isTherapySelected = (therapy: string, currentValue: any[]) => {
  return currentValue?.some((item: any) => item.therapy === therapy) || false;
};

// Check if a drug is selected for a specific therapy
const isDrugSelected = (therapy: string, drug: string, currentValue: any[]) => {
  const therapyObj = currentValue?.find(
    (item: any) => item.therapy === therapy
  );
  return therapyObj?.relatedDrugs?.includes(drug) || false;
};

// Get count of selected drugs for a therapy
const getSelectedDrugsCount = (therapy: string, currentValue: any[]) => {
  const therapyObj = currentValue?.find(
    (item: any) => item.therapy === therapy
  );
  return therapyObj?.relatedDrugs?.length || 0;
};

// Get selected drugs for a specific therapy
const getSelectedDrugsForTherapy = (therapy: string, currentValue: any[]) => {
  const therapyObj = currentValue?.find(
    (item: any) => item.therapy === therapy
  );
  return therapyObj?.relatedDrugs || [];
};

// Handle therapy selection/deselection
const handleTherapyChange = (
  checked: boolean,
  therapy: string,
  currentValue: any[],
  handleChange: (value: any[]) => void
) => {
  let newValue = [...(currentValue || [])];

  if (checked) {
    // Add therapy with empty relatedDrugs array
    newValue.push({
      therapy: therapy,
      relatedDrugs: [],
    });
  } else {
    // Remove therapy and its related drugs
    newValue = newValue.filter((item: any) => item.therapy !== therapy);
    // Close popover for this therapy
    popoverStates.value[therapy] = false;
  }

  handleChange(newValue);

  // Reset download files when no therapies are selected
  if (newValue.length === 0) {
    props.form.setFieldValue("downloadFdaApprovedTherapiesFiles", false);
  }

  // Reset validation state when user makes changes
  hasBeenValidated.value = false;
};

// Handle drug toggle (select/deselect)
const handleDrugToggle = (
  therapy: string,
  drug: string,
  currentValue: any[],
  handleChange: (value: any[]) => void
) => {
  const newValue = [...(currentValue || [])];
  const therapyIndex = newValue.findIndex(
    (item: any) => item.therapy === therapy
  );

  if (therapyIndex !== -1) {
    if (!newValue[therapyIndex].relatedDrugs) {
      newValue[therapyIndex].relatedDrugs = [];
    }

    const drugIndex = newValue[therapyIndex].relatedDrugs.indexOf(drug);
    if (drugIndex > -1) {
      // Remove drug
      newValue[therapyIndex].relatedDrugs.splice(drugIndex, 1);
    } else {
      // Add drug
      newValue[therapyIndex].relatedDrugs.push(drug);
    }
  }

  handleChange(newValue);

  // Reset validation state when user makes changes
  hasBeenValidated.value = false;
};

const handleSkip = () => {
  hasBeenValidated.value = false; // Reset validation state when skipping
  props.form.setFieldValue("fdaApprovedTherapies", []);
  props.form.setFieldValue("downloadFdaApprovedTherapiesFiles", false);
  emit("skip");
};
</script>
