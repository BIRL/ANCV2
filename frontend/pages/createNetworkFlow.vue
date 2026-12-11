<script setup lang="ts">
/**
 * Create Network — flowchart view (beta).
 *
 * Runs in parallel with pages/createNetwork.vue and does not change it.
 * It reuses the same form schema, step components and request payload,
 * so the backend receives exactly what the classic form sends.
 *
 * Hidden unless NUXT_PUBLIC_ENABLE_FLOW_BUILDER=true.
 */
import { computed, ref, watch } from "vue";
import { toTypedSchema } from "@vee-validate/yup";
import { useForm } from "vee-validate";
import { useRuntimeConfig } from "nuxt/app";
import { useDegsProjects } from "@/components/networkVisualization/cytoscape/composables/useDegsProjects";
import { useBooleanModellingProjects } from "@/components/networkVisualization/cytoscape/composables/useBooleanModellingProjects";
import { useFDATherapies } from "@/components/networkVisualization/cytoscape/composables/useFDATherapies";
import { usePanels } from "@/components/networkVisualization/cytoscape/composables/usePanels";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetTitle,
} from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import CancerTypeStep from "@/components/network-form/steps/CancerTypeStep.vue";
import GeneExpressionStep from "@/components/network-form/steps/GeneExpressionStep.vue";
import MutationalFrequencyStep from "@/components/network-form/steps/MutationalFrequencyStep.vue";
import FdaApprovedTherapiesStep from "@/components/network-form/steps/FdaApprovedTherapiesStep.vue";
import ClinicalTrialsStep from "@/components/network-form/steps/ClinicalTrialsStep.vue";
import ExperimentalTherapiesStep from "@/components/network-form/steps/ExperimentalTherapiesStep.vue";
import RepairPathwaysStep from "@/components/network-form/steps/RepairPathwaysStep.vue";
import SignatureGenesStep from "@/components/network-form/steps/SignatureGenesStep.vue";
import NodeEnrichmentStep from "@/components/network-form/steps/NodeEnrichmentStep.vue";
import EdgeConnectivityStep from "@/components/network-form/steps/EdgeConnectivityStep.vue";
import BooleanModellingStep from "@/components/network-form/steps/BooleanModellingStep.vue";
import ContactInformationStep from "@/components/network-form/steps/ContactInformationStep.vue";
import ReviewStep from "@/components/network-form/steps/ReviewStep.vue";
import PipelineFlowCanvas from "@/components/network-flow/PipelineFlowCanvas.vue";
import ExpressionSourceSwitch, {
  type ExpressionSource,
} from "@/components/network-flow/ExpressionSourceSwitch.vue";
import CustomExpressionStep from "@/components/network-flow/steps/CustomExpressionStep.vue";
import CustomBooleanStep from "@/components/network-flow/steps/CustomBooleanStep.vue";
import { useCustomExpressionData } from "@/composables/useCustomExpressionData";
import {
  CUSTOM_DATA_BACKEND_READY,
  CUSTOM_DATA_ENDPOINT,
} from "@/constants/customExpressionData";
import { buildCustomDataSubmission } from "@/utilities/networkFlowSubmission";
import ViewToggle from "@/components/network-flow/ViewToggle.vue";
import {
  createNetworkFormSchema,
  type CreateNetworkFormType,
} from "@/schemas/createNetworkForm";
import { createFormSteps } from "@/constants/networkFormSteps";
import {
  SOURCE_STEPS,
  countActiveSources,
  getPipelineStep,
  getSubmitBlockers,
} from "@/constants/pipelineFlow";
import { transformNetworkFormData } from "@/utilities/networkFormPayload";
import type { FormStep } from "@/types/stepTypes";

// Feature flag: send people to the classic form when the flow view is off.
definePageMeta({
  middleware: [
    () => {
      const config = useRuntimeConfig();
      if (!config.public.enableFlowBuilder) {
        return navigateTo("/createNetwork", { replace: true });
      }
    },
  ],
});

const schema = toTypedSchema(createNetworkFormSchema);
const form = useForm<CreateNetworkFormType>({
  validationSchema: schema,
  keepValuesOnUnmount: true,
});

const {
  degsProjects,
  error: degsError,
  pending: degsPending,
  fetchDegsProjects,
  cancelRequest: cancelDegsRequest,
} = useDegsProjects();
const {
  booleanModellingProjects,
  error: booleanError,
  pending: booleanPending,
  fetchBooleanModellingProjects,
  cancelRequest: cancelBooleanRequest,
} = useBooleanModellingProjects();
const {
  therapiesWithDrugs,
  error: fdaError,
  pending: fdaPending,
  fetchFDATherapiesWithDrugs,
  cancelRequest: cancelFdaRequest,
} = useFDATherapies();
const {
  panels: availablePanels,
  error: panelsError,
  pending: panelsLoading,
  fetchPanels,
  cancelRequest: cancelPanelsRequest,
} = usePanels();

const formSteps: FormStep[] = createFormSteps();

// ---- Expression data source: TCGA project or the user's own upload ----
const expressionSource = ref<ExpressionSource>("tcga");
const customData = useCustomExpressionData();

// Switching source invalidates whatever DEGs / Boolean modelling were set to,
// because a TCGA project and an upload are not interchangeable.
watch(expressionSource, () => {
  for (const [field, value] of Object.entries(getPipelineStep(2)?.offValues ?? {})) {
    form.setFieldValue(field as any, value as any);
  }
  form.setFieldValue("booleanModelling", false);
  form.setFieldValue("booleanModellingProject", "");
  form.setFieldValue("booleanModellingMethod", "");
  for (const n of [2, 11]) {
    const step = formStep(n);
    step.validated = false;
    step.skipped = false;
  }
});

// Extra rules that only apply to uploaded data.
const customBlockers = (values: CreateNetworkFormType): string[] => {
  if (expressionSource.value !== "custom") return [];
  const usesUpload = !!values.geneExpression?.enabled || !!values.booleanModelling;
  if (!usesUpload) return [];
  const blockers: string[] = [];
  if (!customData.isReady()) {
    blockers.push("Upload valid counts and metadata files (step 2).");
  }
  if (!CUSTOM_DATA_BACKEND_READY) {
    blockers.push(
      "Submitting uploaded data needs the backend upload endpoint, which isn't built yet."
    );
  }
  return blockers;
};
const formStep = (n: number) => formSteps.find((s) => s.number === n)!;

// ---- Which step is open in the side panel ----
const activeStep = ref<number | null>(null);
const panelOpen = computed({
  get: () => activeStep.value !== null,
  set: (open: boolean) => {
    if (!open) activeStep.value = null;
  },
});

// Lists for steps 2, 4, 8 and 11 are fetched once, when the cancer type is
// chosen. If that request failed, try again when the user opens the step,
// so a temporary backend error does not stick until the cancer type changes.
const retryFailedLists = (n: number) => {
  const cancerType = form.values.cancerType;
  if (!cancerType) return;
  if (n === 2 && degsError.value) fetchDegsProjects(cancerType);
  if (n === 4 && fdaError.value) fetchFDATherapiesWithDrugs(cancerType);
  if (n === 8 && panelsError.value) fetchPanels(cancerType);
  if (n === 11 && booleanError.value) fetchBooleanModellingProjects(cancerType);
};

const openStep = (n: number) => {
  if (submittedJob.value) return;
  retryFailedLists(n);
  const step = formSteps.find((s) => s.number === n);
  if (step) step.visited = true;
  activeStep.value = n;
};

const handleNext = () => {
  if (activeStep.value === null) return;
  const current = activeStep.value;
  const step = formStep(current);
  step.validated = true;
  step.skipped = false;
  // Move on to the next step, like the classic form. Close after the last one.
  if (current < formSteps.length) openStep(current + 1);
  else activeStep.value = null;
};

const handleSkip = () => {
  if (activeStep.value === null) return;
  const step = formStep(activeStep.value);
  step.validated = false;
  step.skipped = true;
  activeStep.value = null;
};

const handlePrev = () => {
  if (activeStep.value !== null && activeStep.value > 1) {
    openStep(activeStep.value - 1);
  }
};

// Switching a node off on the canvas applies the same values as that
// step's own "Skip" button.
const turnOffStep = (n: number) => {
  if (submittedJob.value) return;
  const def = getPipelineStep(n);
  if (!def?.skippable || !def.offValues) return;
  for (const [field, value] of Object.entries(def.offValues)) {
    form.setFieldValue(field as any, value as any);
  }
  const step = formStep(n);
  step.validated = false;
  step.skipped = true;
};

// ---- Summary for the header ----
const activeSources = computed(() => countActiveSources(form.values));
const blockers = computed(() => [
  ...getSubmitBlockers(form.values),
  ...customBlockers(form.values),
]);
const enrichmentOn = computed(() => !!getPipelineStep(9)?.isOn(form.values));

// ---- Submission (same endpoint and payload as the classic form) ----
// After a successful submit we keep the graph as a read-only record of what
// was sent, instead of wiping it like the classic form does.
const submittedJob = ref<{ cancerType: string; email: string; at: Date } | null>(
  null
);
const showSubmitDialog = ref(false);
const submissionStatus = ref<"success" | "error" | null>(null);
const errorMessage = ref("");
const isSubmitting = ref(false);

const onSubmit = form.handleSubmit(async (values) => {
  const currentBlockers = [...getSubmitBlockers(values), ...customBlockers(values)];
  if (currentBlockers.length > 0) {
    submissionStatus.value = "error";
    errorMessage.value = currentBlockers.join(" ");
    showSubmitDialog.value = true;
    return;
  }

  try {
    isSubmitting.value = true;
    const config = useRuntimeConfig();
    const usesUpload =
      expressionSource.value === "custom" &&
      (!!values.geneExpression?.enabled || !!values.booleanModelling);
    const response = usesUpload
      ? // Multipart: the browser sets the Content-Type boundary itself.
        await fetch(`${config.public.NUXT_PUBLIC_API_HOST}${CUSTOM_DATA_ENDPOINT}`, {
          method: "POST",
          headers: { accept: "*/*" },
          body: buildCustomDataSubmission(values, customData),
        })
      : await fetch(
          `${config.public.NUXT_PUBLIC_API_HOST}/Create-Network/network-create`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json", accept: "*/*" },
            body: JSON.stringify(transformNetworkFormData(values)),
          }
        );
    if (!response.ok) {
      throw new Error(`Request failed with status: ${response.status}`);
    }
    submissionStatus.value = "success";
    submittedJob.value = {
      cancerType: values.cancerType,
      email: values.userEmail,
      at: new Date(),
    };
    activeStep.value = null;
    showSubmitDialog.value = true;
  } catch (error) {
    console.error("Submission error:", error);
    submissionStatus.value = "error";
    errorMessage.value =
      error instanceof Error ? error.message : "An unexpected error occurred";
    showSubmitDialog.value = true;
  } finally {
    isSubmitting.value = false;
  }
});

const resetSteps = () => {
  for (const step of formSteps) {
    step.visited = step.number === 1;
    step.validated = false;
    step.skipped = false;
  }
};

const handleSubmitDialogClose = () => {
  showSubmitDialog.value = false;
  submissionStatus.value = null;
  errorMessage.value = "";
};

const startNewNetwork = () => {
  submittedJob.value = null;
  customData.reset();
  expressionSource.value = "tcga";
  form.resetForm();
  resetSteps();
  activeStep.value = null;
};

// ---- Cancer type change: same behaviour as the classic form ----
watch(
  () => form.values.cancerType,
  async (newValue) => {
    form.resetForm();
    form.setFieldValue("cancerType", newValue);
    resetSteps();

    if (newValue) {
      cancelDegsRequest();
      cancelBooleanRequest();
      cancelFdaRequest();
      cancelPanelsRequest();

      form.setFieldValue("geneExpression.degsProject", "");
      fetchDegsProjects(newValue);

      form.setFieldValue("booleanModellingProject", "");
      fetchBooleanModellingProjects(newValue);

      form.setFieldValue("fdaApprovedTherapies", []);
      fetchFDATherapiesWithDrugs(newValue);

      form.setFieldValue("panels", []);
      fetchPanels(newValue);
    }
  }
);
</script>

<template>
  <div class="min-h-screen flex flex-col pb-4">
    <div class="flex-1 mt-8 sm:mt-12">
      <div class="container mx-auto h-full flex flex-col gap-4 p-4 sm:p-6 lg:p-8">
        <!-- Header -->
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 class="text-2xl sm:text-3xl font-bold">Create Network</h1>
            <p class="text-sm text-muted-foreground">
              Click a step to configure it. Switch optional steps on or off, and
              the path updates.
            </p>
          </div>
          <ViewToggle current="flow" />
        </div>

        <!-- Status bar -->
        <div
          class="flex flex-wrap items-center justify-between gap-3 rounded-lg border bg-white px-4 py-3 shadow-sm"
        >
          <div class="flex flex-wrap items-center gap-x-6 gap-y-1 text-sm">
            <span>
              Cancer type:
              <strong>{{ form.values.cancerType || "not selected" }}</strong>
            </span>
            <span>
              Node sources on:
              <strong>{{ activeSources }} / {{ SOURCE_STEPS.length }}</strong>
            </span>
            <span>
              Expression data:
              <strong>{{ expressionSource === "custom" ? "your upload" : "TCGA" }}</strong>
            </span>
            <span>
              Node enrichment:
              <strong>{{ enrichmentOn ? "on" : "off" }}</strong>
            </span>
          </div>
          <Button v-if="submittedJob" type="button" variant="outline" @click="startNewNetwork">
            Start a new network
          </Button>
          <Button v-else type="button" @click="openStep(13)">
            Review &amp; submit
          </Button>
        </div>

        <div
          v-if="submittedJob"
          class="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-800"
        >
          <span class="font-medium">Submitted.</span>
          This is the pipeline you sent for {{ submittedJob.cancerType }} at
          {{ submittedJob.at.toLocaleTimeString() }}. Results will be emailed to
          {{ submittedJob.email }}. The graph is read-only now.
        </div>
        <div
          v-else-if="blockers.length > 0"
          class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-sm text-amber-800"
        >
          <span class="font-medium">Before you can submit:</span>
          {{ blockers.join(" ") }}
        </div>

        <!-- Canvas -->
        <div
          class="relative h-[calc(100vh-22rem)] min-h-[480px] rounded-lg border bg-slate-50/60"
        >
          <ClientOnly>
            <PipelineFlowCanvas
              :values="form.values"
              :active-step="activeStep"
              :submitted="!!submittedJob"
              @open-step="openStep"
              @turn-off="turnOffStep"
            />
            <template #fallback>
              <div class="flex h-full items-center justify-center text-sm text-muted-foreground">
                Loading pipeline…
              </div>
            </template>
          </ClientOnly>

          <!-- Legend -->
          <div
            class="absolute bottom-3 left-3 flex gap-4 rounded-md border bg-white/90 px-3 py-2 text-xs shadow-sm"
          >
            <span class="flex items-center gap-1.5">
              <span class="h-3 w-3 rounded border-2 border-emerald-400 bg-white"></span>On
            </span>
            <span class="flex items-center gap-1.5">
              <span class="h-3 w-3 rounded border-2 border-dashed border-gray-300 bg-gray-50"></span>Off
            </span>
            <span class="flex items-center gap-1.5">
              <span class="h-3 w-3 rounded border-2 border-amber-400 bg-white"></span>Needs setup
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Step settings panel (reuses the classic step components) -->
    <Sheet v-model:open="panelOpen">
      <SheetContent side="right" class="w-full sm:max-w-2xl p-0">
        <SheetTitle class="sr-only">
          {{ activeStep ? formStep(activeStep).title : "Step settings" }}
        </SheetTitle>
        <SheetDescription class="sr-only">
          Configure this pipeline step.
        </SheetDescription>
        <form
          v-if="activeStep !== null"
          class="flex h-full flex-col gap-3 p-4 pt-12"
          @submit="onSubmit"
        >
          <ExpressionSourceSwitch
            v-if="activeStep === 2 || activeStep === 11"
            v-model="expressionSource"
            class="shrink-0"
          />
          <div class="min-h-0 flex-1">
          <CancerTypeStep
            v-if="activeStep === 1"
            :form="form"
            :form-steps="formStep(1)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <CustomExpressionStep
            v-if="activeStep === 2 && expressionSource === 'custom'"
            :form="form"
            :form-steps="formStep(2)"
            :data="customData"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <GeneExpressionStep
            v-if="activeStep === 2 && expressionSource === 'tcga'"
            :form="form"
            :form-steps="formStep(2)"
            :degs-projects="degsProjects"
            :pending="degsPending"
            :error="degsError"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <MutationalFrequencyStep
            v-if="activeStep === 3"
            :form="form"
            :form-steps="formStep(3)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <FdaApprovedTherapiesStep
            v-if="activeStep === 4"
            :form="form"
            :form-steps="formStep(4)"
            :therapies-with-drugs="therapiesWithDrugs"
            :pending="fdaPending"
            :error="fdaError"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <ClinicalTrialsStep
            v-if="activeStep === 5"
            :form="form"
            :form-steps="formStep(5)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <ExperimentalTherapiesStep
            v-if="activeStep === 6"
            :form="form"
            :form-steps="formStep(6)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <RepairPathwaysStep
            v-if="activeStep === 7"
            :form="form"
            :form-steps="formStep(7)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <SignatureGenesStep
            v-if="activeStep === 8"
            :form="form"
            :available-panels="availablePanels"
            :panels-loading="panelsLoading"
            :panels-error="panelsError"
            :form-steps="formStep(8)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <NodeEnrichmentStep
            v-if="activeStep === 9"
            :form="form"
            :form-steps="formStep(9)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <EdgeConnectivityStep
            v-if="activeStep === 10"
            :form="form"
            :form-steps="formStep(10)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <CustomBooleanStep
            v-if="activeStep === 11 && expressionSource === 'custom'"
            :form="form"
            :form-steps="formStep(11)"
            :data="customData"
            @prev="handlePrev"
            @next="handleNext"
          />
          <BooleanModellingStep
            v-if="activeStep === 11 && expressionSource === 'tcga'"
            :form="form"
            :boolean-modelling-project="booleanModellingProjects"
            :projects-pending="booleanPending"
            :projects-error="booleanError"
            :form-steps="formStep(11)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <ContactInformationStep
            v-if="activeStep === 12"
            :form="form"
            :form-steps="formStep(12)"
            @prev="handlePrev"
            @next="handleNext"
            @skip="handleSkip"
          />
          <ReviewStep
            v-if="activeStep === 13"
            :form-values="form.values"
            :is-submitting="isSubmitting"
            :steps="formSteps"
            :form-steps="formStep(13)"
            @prev="handlePrev"
          />
          </div>
        </form>
      </SheetContent>
    </Sheet>

    <!-- Submission result -->
    <Dialog
      :open="showSubmitDialog"
      @update:open="(open: boolean) => { if (!open) handleSubmitDialogClose(); }"
    >
      <DialogContent class="max-w-md mx-4 sm:max-w-lg sm:mx-auto">
        <DialogHeader>
          <DialogTitle class="text-lg sm:text-xl">
            {{
              submissionStatus === "success"
                ? "Request Submitted Successfully"
                : "Cannot Submit Yet"
            }}
          </DialogTitle>
          <DialogDescription class="pt-4 space-y-2 text-sm sm:text-base">
            <template v-if="submissionStatus === 'success'">
              <p>Thank you for submitting your network generation request.</p>
              <p>
                We will send updates and results to your email address: <br />
                <span class="font-medium break-all">{{ form.values.userEmail }}</span>
              </p>
            </template>
            <template v-else>
              <p class="font-medium break-words">{{ errorMessage }}</p>
            </template>
          </DialogDescription>
        </DialogHeader>
        <div class="mt-4 flex justify-end">
          <Button type="button" variant="outline" @click="handleSubmitDialogClose">
            Close
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  </div>
</template>
