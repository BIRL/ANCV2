<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="props.formSteps.title"
    :description="props.formSteps.description"
  >
    <ErrorAlert v-if="error" :error="error" :title="errorTitle" />

    <div v-if="pending" class="flex flex-col gap-1">
      <Skeleton class="h-5 w-20" />
      <Skeleton class="h-10 w-full" />
    </div>

    <div
      v-if="!pending && !error && enrichmentLibraries.length > 0"
      class="space-y-6"
    >
      <FormField
        v-slot="{ componentField, handleChange }"
        name="enrichmentLibraries"
      >
        <FormItem>
          <FormLabel>Enrichment Library</FormLabel>
          <FormControl>
            <Select
              v-bind="componentField"
              @update:modelValue="(value: string) => handleLibraryChange(value, handleChange)"
            >
              <SelectTrigger>
                <SelectValue placeholder="Select Library" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem
                  v-for="library in enrichmentLibraries"
                  :key="library"
                  :value="library"
                >
                  {{ formatDisplayName(library) }}
                </SelectItem>
              </SelectContent>
            </Select>
          </FormControl>
          <FormDescription>
            The database to use for node enrichment analysis
          </FormDescription>
          <div v-auto-animate>
            <FormMessage />
          </div>
        </FormItem>
      </FormField>

      <div v-if="selectedLibrary">
        <ErrorAlert
          v-if="libraryFilesError"
          :error="libraryFilesError"
          title="Server Error"
        />

        <div v-if="libraryFilesPending" class="flex flex-col gap-1">
          <Skeleton class="h-5 w-20" />
          <Skeleton class="h-10 w-full" />
        </div>

        <FormField
          v-if="
            !libraryFilesPending &&
            !libraryFilesError &&
            libraryFiles.length > 0
          "
          v-slot="{ field, handleChange }"
          name="enrichmentLibraryFiles"
        >
          <FormItem>
            <FormLabel>Library Files</FormLabel>
            <FormControl>
              <Popover>
                <PopoverTrigger as-child>
                  <Button
                    variant="outline"
                    :class="
                      cn(
                        'w-full justify-between',
                        !field.value?.length && 'text-muted-foreground'
                      )
                    "
                  >
                    <span v-if="field.value?.length"
                      >{{ field.value.length }} files selected</span
                    >
                    <span v-else>Select files</span>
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
                    <CommandInput placeholder="Search files..." />
                    <CommandList>
                      <CommandEmpty>No files found.</CommandEmpty>
                      <CommandGroup>
                        <CommandItem
                          v-for="file in libraryFiles"
                          :key="file"
                          :value="file"
                          @select="() => {
                                                        const newValue = field.value || []
                                                        const index = newValue.indexOf(file)
                                                        if (index === -1) {
                                                            handleChange([...newValue, file])
                                                        } else {
                                                            handleChange(newValue.filter((v: string) => v !== file))
                                                        }
                                                    }"
                        >
                          <Icon
                            :name="
                              field.value?.includes(file)
                                ? 'lucide:check'
                                : 'lucide:circle'
                            "
                            :class="
                              cn(
                                'mr-2 h-4 w-4',
                                field.value?.includes(file)
                                  ? 'opacity-100'
                                  : 'opacity-0'
                              )
                            "
                          />
                          {{ file }}
                        </CommandItem>
                      </CommandGroup>
                    </CommandList>
                  </Command>
                </PopoverContent>
              </Popover>
            </FormControl>
            <FormDescription>
              Select the library files to use for enrichment analysis
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
            <div
              v-if="field.value?.length > 0"
              class="flex flex-wrap gap-2 mt-3"
              v-auto-animate
            >
              <div
                v-for="file in field.value"
                :key="file"
                class="flex items-center gap-1 px-3 py-1 text-sm bg-secondary rounded-md"
              >
                <span>{{ file }}</span>
                <button
                  type="button"
                  @click="() => {
                                    handleChange(field.value.filter((v: string) => v !== file))
                                }"
                  class="text-muted-foreground hover:text-foreground"
                >
                  <Icon name="lucide:x" class="h-3 w-3" />
                </button>
              </div>
            </div>
          </FormItem>
        </FormField>
      </div>

      <FormField
        v-if="!libraryFilesPending && !libraryFilesError"
        v-slot="{ field, handleChange }"
        name="nodeSetsToBeEnriched"
      >
        <FormItem>
          <FormLabel>Node Sets to Enrich</FormLabel>
          <FormControl>
            <Popover>
              <PopoverTrigger as-child>
                <Button
                  variant="outline"
                  :class="
                    cn(
                      'w-full justify-between',
                      !field.value?.length && 'text-muted-foreground'
                    )
                  "
                >
                  <span v-if="field.value?.length"
                    >{{ field.value.length }} sets selected</span
                  >
                  <span v-else>Select node sets</span>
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
                  <CommandInput placeholder="Search node sets..." />
                  <CommandList>
                    <CommandEmpty>No node sets found.</CommandEmpty>
                    <CommandGroup>
                      <CommandItem
                        v-for="set in nodeSets"
                        :key="set"
                        :value="set"
                        @select="() => {
                                                const newValue = field.value || []
                                                const index = newValue.indexOf(set)
                                                if (index === -1) {
                                                    handleChange([...newValue, set])
                                                } else {
                                                    handleChange(newValue.filter((v: string) => v !== set))
                                                }
                                            }"
                      >
                        <Icon
                          :name="
                            field.value?.includes(set)
                              ? 'lucide:check'
                              : 'lucide:circle'
                          "
                          :class="
                            cn(
                              'mr-2 h-4 w-4',
                              field.value?.includes(set)
                                ? 'opacity-100'
                                : 'opacity-0'
                            )
                          "
                        />
                        {{ formatDisplayName(set.replace(/_/g, " ")) }}
                      </CommandItem>
                    </CommandGroup>
                  </CommandList>
                </Command>
              </PopoverContent>
            </Popover>
          </FormControl>
          <FormDescription>
            Select the node sets you want to enrich
          </FormDescription>
          <div v-auto-animate>
            <FormMessage />
          </div>
          <div
            v-if="field.value?.length > 0"
            class="flex flex-wrap gap-2 mt-3"
            v-auto-animate
          >
            <div
              v-for="set in field.value"
              :key="set"
              class="flex items-center gap-1 px-3 py-1 text-sm bg-secondary rounded-md"
            >
              <span>{{ formatDisplayName(set) }}</span>
              <button
                type="button"
                @click="() => {
                                handleChange(field.value.filter((v: string) => v !== set))
                            }"
                class="text-muted-foreground hover:text-foreground"
              >
                <Icon name="lucide:x" class="h-3 w-3" />
              </button>
            </div>
          </div>
        </FormItem>
      </FormField>

      <div class="flex gap-6">
        <FormField
          v-slot="{ componentField }"
          name="minGeneSetSize"
          class="flex-1"
        >
          <FormItem>
            <FormLabel>Minimum Gene Set Size</FormLabel>
            <FormControl>
              <Input type="number" step="1" v-bind="componentField" />
            </FormControl>
            <FormDescription>
              The minimum number of genes required in a set
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>

        <FormField
          v-slot="{ componentField }"
          name="maxGeneSetSize"
          class="flex-1"
        >
          <FormItem>
            <FormLabel>Maximum Gene Set Size</FormLabel>
            <FormControl>
              <Input type="number" step="1" v-bind="componentField" />
            </FormControl>
            <FormDescription>
              The maximum number of genes allowed in a set
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>
      </div>
      <div class="flex flex-row">
        <FormField
          v-slot="{ componentField }"
          name="padjustThreshold"
          class="flex flex-1"
        >
          <FormItem>
            <FormLabel>p-adj threshold</FormLabel>
            <FormControl>
              <Input type="number" step="0.01" v-bind="componentField" />
            </FormControl>
            <FormDescription>
              The p-value threshold for enrichment analysis
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>
      </div>
      <Separator class="my-4" />
      <FormField
        v-slot="{ value, handleChange }"
        name="downloadNodeEnrichmentFiles"
      >
        <FormItem class="flex flex-row items-start space-x-3 space-y-0">
          <FormControl>
            <Checkbox :checked="value" @update:checked="handleChange" />
          </FormControl>
          <div class="space-y-1 leading-none">
            <FormLabel>Download Node Enrichment Files</FormLabel>
            <FormDescription>
              Download the node enrichment analysis files after processing
            </FormDescription>
          </div>
        </FormItem>
      </FormField>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="!error && !pending && !noNodeSets"
        :show-skip="!error && !pending && !noNodeSets"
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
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
import { computed, onMounted, ref } from "vue";
import { useEnrichmentLibraries } from "@/components/networkVisualization/cytoscape/composables/useEnrichmentLibraries";
import { useLibraryFiles } from "@/components/networkVisualization/cytoscape/composables/useLibraryFiles";
import type { FormStep } from "@/types/stepTypes";
import { Skeleton } from "@/components/ui/skeleton";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import { cn } from "@/lib/utils";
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
import { Button } from "@/components/ui/button";
import { useNodeSets } from "@/components/networkVisualization/cytoscape/composables/useNodeSets";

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
  enrichmentLibraries,
  error: fetchError,
  pending,
  fetchEnrichmentLibraries,
} = useEnrichmentLibraries();
const noNodeSets = ref(false);
const nodeSets = ref<string[]>([]);
const localError = ref<{ message: string; title: string } | null>(null);
const getNodeSets = () => {
  nodeSets.value = []; // Reset the array first

  //Step 2
  if (props.form.values.geneExpression.enabled) {
    nodeSets.value.push("DEGs");
  }

  //Step 3
  if (props.form.values.getFrequentlyMutatedNodes) {
    nodeSets.value.push("Mutational_Frequency");
  }

  //Step 4
  if (props.form.values.fdaApprovedTherapies?.length > 0) {
    nodeSets.value.push("FDA_Approved");
  }

  //Step 5
  if (props.form.values.clinicalTrialPhases?.length > 0) {
    nodeSets.value.push("Clinical_Trials");
  }

  //Step 6
  if (props.form.values.expTherapies) {
    nodeSets.value.push("Experimental_Therapies");
  }

  //Step 7
  if (props.form.values.repairPathways?.length > 0) {
    nodeSets.value.push("Repair_Pathway");
  }

  //Step 8
  if (
    props.form.values.signatureGenes?.length > 0 ||
    props.form.values.panels?.length > 0
  ) {
    nodeSets.value.push("Cancer_Signature_Genes");
  }

  noNodeSets.value = nodeSets.value.length === 0;
};
onMounted(async () => {
  if (!props.form.values.cancerType) {
    localError.value = {
      title: "Cancer Type Required",
      message:
        "Please go back to step 1 and select a cancer type before proceeding",
    };
    return;
  }
  await fetchEnrichmentLibraries();
  getNodeSets();

  // If we already have a library selected, fetch its files
  if (selectedLibrary.value) {
    await fetchLibraryFiles(selectedLibrary.value);
  }
});

const handleNext = async () => {
  props.form.setFieldValue("nodeEnrichment", true);
  const results = await Promise.all([
    props.form.validateField("enrichmentLibraries"),
    props.form.validateField("enrichmentLibraryFiles"),
    props.form.validateField("minGeneSetSize"),
    props.form.validateField("maxGeneSetSize"),
    props.form.validateField("nodeSetsToBeEnriched"),
  ]);

  if (results.every((r) => r.valid)) {
    emit("next");
  }
};

const handleSkip = () => {
  props.form.setFieldValue("nodeEnrichment", false);
  props.form.setFieldValue("enrichmentLibraries", null);
  props.form.setFieldValue("enrichmentLibraryFiles", []);
  props.form.setFieldValue("minGeneSetSize", 5);
  props.form.setFieldValue("maxGeneSetSize", 500);
  props.form.setFieldValue("nodeSetsToBeEnriched", []);
  emit("skip");
};

// Computed properties for selected library and handling library change
const selectedLibrary = computed(() => props.form.values.enrichmentLibraries);
const {
  libraryFiles,
  error: libraryFilesError,
  pending: libraryFilesPending,
  fetchLibraryFiles,
} = useLibraryFiles(selectedLibrary);

// Handle library change
const handleLibraryChange = async (
  library: string,
  handleChange: (value: string) => void
) => {
  handleChange(library);
  // Reset library files when changing library
  props.form.setFieldValue("enrichmentLibraryFiles", []);
  await fetchLibraryFiles(library);
};

//const { nodeSets: allNodeSets, error: nodeSetsError, pending: nodeSetsPending, fetchNodeSets } = useNodeSets()

const error = computed(() => {
  if (localError.value) {
    return localError.value.message;
  }
  if (noNodeSets.value) {
    return "At least one node set must be selected from previous steps (Step 2: Differential Expression Analysis, Step 3: Mutational Frequency, Step 4: FDA Approved Therapies, Step 5: In-Trial Therapies, Step 6: Experimental Therapies, Step 7: Repair Pathways, Step 8: Signature Genes) to create the network.";
  }
  return fetchError.value || libraryFilesError.value || null;
});

const errorTitle = computed(() => {
  if (localError.value) {
    return localError.value.title;
  }
  if (noNodeSets.value) {
    return "No Node Sets Selected";
  }
  return "Server Error";
});

// Add display formatting function
const formatDisplayName = (name: string) => {
  return name.charAt(0).toUpperCase() + name.slice(1);
};
</script>
