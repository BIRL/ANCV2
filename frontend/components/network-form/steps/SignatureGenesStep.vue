<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <ErrorAlert v-if="error" :error="error" title="Server Error" />

    <div v-if="pending" class="flex flex-col gap-1">
      <Skeleton v-for="i in 3" :key="i" class="h-8 w-full" />
    </div>

    <div
      v-if="!pending && !error && signatureGenes.length > 0"
      class="flex flex-col flex-1 space-y-4"
    >
      <FormField name="signatureGenes" v-slot="{ value, handleChange }">
        <FormItem
          v-for="geneType in signatureGenes"
          :key="geneType"
          class="flex items-center space-x-2"
        >
          <FormControl>
            <Checkbox
              :checked="value?.includes(geneType)"
              @update:checked="
                (checked) =>
                  handleSignatureGeneChange(
                    checked,
                    geneType,
                    value,
                    handleChange
                  )
              "
            />
          </FormControl>
          <FormLabel>{{ formatGeneType(geneType) }}</FormLabel>
        </FormItem>
      </FormField>

      <!-- Panels Checkbox -->
      <div v-if="!pending && !error" class="space-y-4" v-auto-animate>
        <Separator class="my-4" />
        <FormField v-slot="{ value, handleChange }" name="panelsEnabled">
          <FormItem class="flex items-center space-x-2">
            <FormControl>
              <Checkbox
                :checked="value || false"
                @update:checked="handlePanelsEnabledChange"
              />
            </FormControl>
            <FormLabel>Panels</FormLabel>
          </FormItem>
        </FormField>
      </div>

      <!-- Panels Multi-Select Section -->
      <div v-if="isPanelsSelected" class="space-y-4" v-auto-animate>
        <Separator class="my-4" />
        <FormField v-slot="{ value, handleChange, errorMessage }" name="panels">
          <FormItem class="space-y-2">
            <FormLabel class="text-sm">Select Panel Companies:</FormLabel>
            <div
              v-if="panelsLoading"
              class="flex items-center gap-2 text-sm text-muted-foreground"
            >
              <Icon name="mingcute:loading-line" class="w-4 h-4 animate-spin" />
              Loading panel companies...
            </div>
            <div v-else-if="panelsError" class="text-sm text-destructive">
              {{ panelsError }}
            </div>
            <div v-else-if="availablePanels.length > 0">
              <Popover v-model:open="panelPopoverOpen">
                <PopoverTrigger as-child>
                  <Button
                    variant="outline"
                    :class="
                      cn(
                        'w-full justify-between font-normal',
                        value?.length === 0 && 'text-muted-foreground'
                      )
                    "
                  >
                    <span v-if="value?.length > 0">
                      {{ value.length }} panel(s) selected
                    </span>
                    <span v-else>Select panel companies</span>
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
                    <CommandInput placeholder="Search panels..." />
                    <CommandList>
                      <CommandEmpty>No panels found.</CommandEmpty>
                      <CommandGroup>
                        <CommandItem
                          v-for="panel in availablePanels"
                          :key="panel"
                          :value="panel"
                          @select="
                            () => handlePanelToggle(panel, value, handleChange)
                          "
                        >
                          <Icon
                            :name="
                              value?.includes(panel)
                                ? 'lucide:check'
                                : 'lucide:circle'
                            "
                            :class="
                              cn(
                                'mr-2 h-4 w-4',
                                value?.includes(panel)
                                  ? 'opacity-100'
                                  : 'opacity-0'
                              )
                            "
                          />
                          <span>{{ panel }}</span>
                        </CommandItem>
                      </CommandGroup>
                    </CommandList>
                  </Command>
                </PopoverContent>
              </Popover>
              <FormDescription>
                Select one or more panel companies for signature gene analysis.
              </FormDescription>
              <!-- Selected panels display -->
              <div
                v-if="value?.length > 0"
                class="flex flex-wrap gap-2 mt-3"
                v-auto-animate
              >
                <div
                  v-for="panel in value"
                  :key="panel"
                  class="flex items-center gap-1 px-3 py-1 text-sm bg-secondary rounded-md"
                >
                  <span>{{ panel }}</span>
                  <button
                    type="button"
                    @click="() => handlePanelToggle(panel, value, handleChange)"
                    class="text-muted-foreground hover:text-foreground"
                  >
                    <Icon name="lucide:x" class="h-3 w-3" />
                  </button>
                </div>
              </div>
            </div>
            <div v-else class="text-sm text-gray-500">
              No panel companies available for the selected cancer type.
            </div>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>
      </div>

      <div v-auto-animate>
        <Separator
          v-if="
            props.form.values.signatureGenes?.length > 0 ||
            props.form.values.panelsEnabled
          "
          class="my-4"
        />
        <FormField
          v-if="
            props.form.values.signatureGenes?.length > 0 ||
            props.form.values.panelsEnabled
          "
          v-slot="{ value, handleChange }"
          name="downloadSignatureGenesFiles"
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>
                {{
                  props.form.values.signatureGenes?.length > 0 &&
                  props.form.values.panelsEnabled
                    ? "Download Signature Genes & Panels Files"
                    : props.form.values.panelsEnabled
                    ? "Download Panels Files"
                    : "Download Signature Genes Files"
                }}
              </FormLabel>
              <FormDescription>
                {{
                  props.form.values.signatureGenes?.length > 0 &&
                  props.form.values.panelsEnabled
                    ? "Download the signature genes and panels analysis files after processing"
                    : props.form.values.panelsEnabled
                    ? "Download the panels analysis files after processing"
                    : "Download the signature genes analysis files after processing"
                }}
              </FormDescription>
            </div>
          </FormItem>
        </FormField>
      </div>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="
          props.form.values.signatureGenes?.length > 0 ||
          props.form.values.panelsEnabled
        "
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
import { computed, onMounted, ref } from "vue";
import { useSignatureGenes } from "@/components/networkVisualization/cytoscape/composables/useSignatureGenes";
import { Skeleton } from "@/components/ui/skeleton";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import { cn } from "@/lib/utils";
import StepNavigation from "../StepNavigation.vue";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  availablePanels: readonly string[];
  panelsLoading: boolean;
  panelsError: any;
  formSteps: FormStep;
}>();

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();

const {
  signatureGenes,
  error: fetchError,
  pending,
  fetchSignatureGenes,
} = useSignatureGenes();

const localError = ref<{ message: string; title: string } | null>(null);

onMounted(async () => {
  if (!props.form.values.cancerType) {
    localError.value = {
      title: "Cancer Type Required",
      message:
        "Please go back to step 1 and select a cancer type before proceeding",
    };
  }

  await fetchSignatureGenes();
});

const error = computed(() => {
  const currentError = localError.value || fetchError.value;
  if (typeof currentError === "string") {
    return currentError;
  }
  if (
    currentError &&
    typeof currentError === "object" &&
    "message" in currentError
  ) {
    return currentError.message;
  }
  return null;
});

const handleNext = async () => {
  const validationPromises = [props.form.validateField("signatureGenes")];

  // Include panels validation if enabled
  if (props.form.values.panelsEnabled) {
    validationPromises.push(props.form.validateField("panels"));
  }

  const results = await Promise.all(validationPromises);

  if (results.every((r) => r.valid)) {
    emit("next");
  }
};

// Panel popover state
const panelPopoverOpen = ref(false);

// Check if panels is selected
const isPanelsSelected = computed(
  () => props.form.values.panelsEnabled || false
);

const formatGeneType = (type: string) => {
  return type
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ");
};

const handleSignatureGeneChange = (
  checked: boolean,
  geneType: string,
  currentValue: string[],
  handleChange: (value: string[]) => void
) => {
  const newValue = checked
    ? [...(currentValue || []), geneType]
    : (currentValue || []).filter((g: string) => g !== geneType);

  handleChange(newValue);

  // Reset download files when no gene types and panels are selected
  if (newValue.length === 0 && !props.form.values.panelsEnabled) {
    props.form.setFieldValue("downloadSignatureGenesFiles", false);
  }
};

// Handle panels enabled change
const handlePanelsEnabledChange = (checked: boolean) => {
  props.form.setFieldValue("panelsEnabled", checked);
  if (!checked) {
    // Clear panels when disabled
    props.form.setFieldValue("panels", []);
  } else {
    // Validate panels when enabled
    setTimeout(() => {
      props.form.validateField("panels");
    }, 100);
  }
};

// Handle panel toggle (select/deselect)
const handlePanelToggle = (
  panel: string,
  currentValue: string[],
  handleChange: (value: string[]) => void
) => {
  const newValue = [...(currentValue || [])];
  const panelIndex = newValue.indexOf(panel);

  if (panelIndex > -1) {
    // Remove panel
    newValue.splice(panelIndex, 1);
  } else {
    // Add panel
    newValue.push(panel);
  }

  handleChange(newValue);
};

const handleSkip = () => {
  props.form.setFieldValue("signatureGenes", []);
  props.form.setFieldValue("panelsEnabled", false);
  props.form.setFieldValue("panels", []);
  props.form.setFieldValue("downloadSignatureGenesFiles", true);
  emit("skip");
};
</script>
