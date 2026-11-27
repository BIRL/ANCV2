<template>
  <BaseStepCard
    :form-step="props.formSteps"
    :title="props.formSteps.title"
    :description="props.formSteps.description"
  >
    <ErrorAlert v-if="error" :error="error.message" :title="error.title" />
    <div v-if="pending" class="flex flex-col gap-1 mt-4">
      <div
        class="flex flex-row gap-1 items-center justify-center text-sm text-muted-foreground animate-pulse"
      >
        <Icon name="mingcute:loading-line" class="w-5 h-5 animate-spin" />
        Loading projects for logical rules modeling. Please wait...
      </div>
      <div v-for="i in 4" :key="i" class="flex flex-col gap-1">
        <Skeleton class="h-5 w-20" />
        <Skeleton class="h-10 w-full" />
      </div>
    </div>

    <div v-if="!pending && !error" class="flex flex-col gap-y-4" v-auto-animate>
      <FormField
        v-if="!pending && !error && props.booleanModellingProject"
        v-slot="{ componentField }"
        name="booleanModellingProject"
      >
        <FormItem>
          <FormLabel>Select a GDC specific project</FormLabel>

          <FormControl>
            <Select v-bind="componentField">
              <SelectTrigger>
                <SelectValue placeholder="Select a project" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem
                  v-for="project in booleanModellingProject"
                  :key="project.project_id"
                  :value="project.project_id"
                >
                  {{ project.project_id }}
                  <span class="text-xs text-muted-foreground">
                    {{ project.tumor_samples }} tumor samples
                  </span>
                </SelectItem>
              </SelectContent>
            </Select>
            <FormDescription>
              <span v-if="degsProject" class="flex flex-row items-start gap-1">
                <Icon name="lucide:info" class="w-5 h-5 text-blue-500" />
                Since you have selected a project in gene expression data, same
                project is automatically selected.
              </span>
              <span v-else>
                Select a GDC specific project for selected cancer type for
                logical rules modeling.
              </span>
            </FormDescription>
          </FormControl>
          <div v-auto-animate class="mt-2">
            <FormMessage />
          </div>
        </FormItem>
      </FormField>

      <FormField name="booleanModellingMethod" v-slot="{ componentField }">
        <FormItem class="space-y-4">
          <div>
            <FormLabel>Select Logical Rules Modeling Method</FormLabel>
            <FormDescription> Select one modeling method </FormDescription>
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
                  <div class="space-y-1 leading-none">
                    <FormLabel>{{ method }}</FormLabel>
                    <FormDescription
                      v-if="method === 'Expectation Maximization'"
                    >
                      <span class="flex flex-row items-center gap-1">
                        <Icon
                          name="stash:exclamation-triangle"
                          class="w-5 h-5 text-yellow-500"
                        />
                        Only works when there are fewer than 15 source nodes per
                        target node
                      </span>
                      <span class="pt-1 flex flex-row items-start gap-1">
                        <Icon
                          name="lucide:info"
                          class="w-5 h-5 text-blue-500"
                        />
                        Incase of contradictory edges, the algorithm will select
                        the edge with the highest frequency of evidences.
                      </span>
                    </FormDescription>
                  </div>
                </FormItem>
              </div>
            </RadioGroup>
          </FormControl>
          <div v-auto-animate class="mt-2">
            <FormMessage />
          </div>
        </FormItem>
      </FormField>

      <div v-auto-animate>
        <Separator
          v-if="props.form.values.booleanModellingMethod"
          class="my-4"
        />
        <FormField
          v-if="props.form.values.booleanModellingMethod"
          v-slot="{ value, handleChange }"
          name="downloadBooleanModellingFiles"
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download Logical Rules Modeling Files</FormLabel>
              <FormDescription>
                Download the logical rules modeling analysis files after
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
import { Separator } from "@/components/ui/separator";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormDescription,
  FormMessage,
} from "@/components/ui/form";
import { useForm } from "vee-validate";
import { vAutoAnimate } from "@formkit/auto-animate/vue";
import { computed, onMounted, watch } from "vue";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import { Skeleton } from "@/components/ui/skeleton";
import { useBooleanModellingMethods } from "@/components/networkVisualization/cytoscape/composables/useBooleanModellingMethods";
import { Button } from "@/components/ui/button";
import type { BooleanProject } from "@/components/networkVisualization/cytoscape/composables/useBooleanModellingProjects";
import type { ErrorDetails } from "@/types/errors";
import type { FormStep } from "@/types/stepTypes";
import StepNavigation from "../StepNavigation.vue";

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  formSteps: FormStep;
  booleanModellingProject: BooleanProject[];
  projectsPending: boolean;
  projectsError: ErrorDetails | null;
}>();

//create a state to check if the degsProject is set
const degsProject = ref("");
const localError = ref<{ message: string; title: string } | null>(null);

// Logical rules modeling needs across-sample variance, which is impossible with a single sample
const MIN_TUMOR_SAMPLES = 2;
const singleSampleMessage = `Logical rules modeling is not possible with single-sample projects. Please select a project with at least ${MIN_TUMOR_SAMPLES} tumor samples.`;

const selectedProjectSamples = computed(() => {
  const selectedId = props.form.values.booleanModellingProject;
  if (!selectedId) return null;
  const project = props.booleanModellingProject?.find(
    (p) => p.project_id === selectedId
  );
  return project ? project.tumor_samples : null;
});

const hasSingleSampleProject = computed(
  () =>
    selectedProjectSamples.value !== null &&
    selectedProjectSamples.value < MIN_TUMOR_SAMPLES
);

// Surface the single-sample restriction inline whenever the selection changes
watch(
  () => props.form.values.booleanModellingProject,
  (selectedId) => {
    if (!selectedId) return;
    if (hasSingleSampleProject.value) {
      props.form.setFieldError("booleanModellingProject", singleSampleMessage);
    } else {
      props.form.setFieldError("booleanModellingProject", undefined);
    }
  }
);

onMounted(async () => {
  if (!props.form.values.cancerType) {
    localError.value = {
      title: "Cancer Type Required",
      message:
        "Please go back to step 1 and select a cancer type before proceeding",
    };
    return;
  }
  if (!props.form.values.edgeConnectivity) {
    methodsError.value = {
      title: "Edge Connectivity Required",
      message:
        "Edge connectivity must be enabled in the previous step before configuring boolean modelling.",
    };
    return;
  }
  if (props.form.values.geneExpression.enabled) {
    //remove Project_ from the degsProject
    degsProject.value = props.form.values.geneExpression.degsProject.replace(
      "Project_",
      ""
    );
    props.form.setFieldValue("booleanModellingProject", degsProject.value);
  }
});

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();

const error = computed(() => {
  if (localError.value) return localError.value;
  if (methodsError.value) return methodsError.value;
  if (props.projectsError) return props.projectsError;
  return null;
});

const pending = computed(() => {
  return methodsPending.value || props.projectsPending;
});

const {
  modellingMethods,
  error: methodsError,
  pending: methodsPending,
  fetchModellingMethods,
  cancelRequest: cancelMethodsRequest,
} = useBooleanModellingMethods();

// Watch for when projects become available and fetch methods
watch(
  () => props.booleanModellingProject,
  async (newProjects) => {
    if (
      newProjects &&
      newProjects.length > 0 &&
      (!modellingMethods.value || modellingMethods.value.length === 0)
    ) {
      await fetchModellingMethods();
    }
  },
  { immediate: true }
);

const handlePrev = () => {
  cancelMethodsRequest();
  emit("prev");
};

const handleNext = async () => {
  // Set booleanModelling to true BEFORE validation so the conditional validation works
  props.form.setFieldValue("booleanModelling", true);

  // Validate only the fields for this step
  const results = await Promise.all([
    props.form.validateField("booleanModellingProject"),
    props.form.validateField("booleanModellingMethod"),
  ]);

  // yup has no access to per-project sample counts, so enforce the single-sample rule here
  if (hasSingleSampleProject.value) {
    props.form.setFieldError("booleanModellingProject", singleSampleMessage);
    return;
  }

  if (results.every((r) => r.valid)) {
    cancelMethodsRequest();
    emit("next");
  }
};

const handleSkip = () => {
  props.form.setFieldValue("booleanModelling", false);
  props.form.setFieldValue("booleanModellingProject", "");
  props.form.setFieldValue("booleanModellingMethod", "");
  props.form.setFieldValue("downloadBooleanModellingFiles", false);

  cancelMethodsRequest();
  emit("skip");
};
</script>
