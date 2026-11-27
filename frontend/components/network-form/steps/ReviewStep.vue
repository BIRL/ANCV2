<template>
  <!-- Step Card Header -->
  <BaseStepCard
    :form-step="props.formSteps"
    :title="props.formSteps.title"
    :description="props.formSteps.description"
  >
    <!-- Loading Skeleton -->
    <div v-if="props.isSubmitting" class="flex flex-col gap-4">
      <div
        class="flex flex-row gap-1 items-center justify-center text-sm text-muted-foreground animate-pulse"
      >
        <Icon name="mingcute:loading-line" class="w-5 h-5 animate-spin" />
        Sending request to create network. Please wait...
      </div>
      <div v-for="i in 4" :key="i" class="flex flex-col gap-1">
        <Skeleton class="h-5 w-20" />
        <Skeleton class="h-10 w-full" />
      </div>
    </div>

    <!-- Step 1 Cancer Type -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-red-400 text-red-700 bg-red-100 font-medium text-xs"
        >
          1
        </span>
        <h3 class="text-sm font-medium text-red-800">Cancer Type Selection</h3>
      </div>

      <div v-if="props.formValues.cancerType" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Type of Cancer</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">{{
                props.formValues.cancerType
              }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    </div>

    <!-- Step 2 Gene Expression -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-orange-400 text-orange-700 bg-orange-100 font-medium text-xs"
        >
          2
        </span>
        <h3 class="text-sm font-medium text-orange-800">
          Gene Expression Parameters
        </h3>
      </div>
      <div v-if="props.formValues.geneExpression.enabled" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >GDC Specific Projects</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">{{
                props.formValues.geneExpression.degsProject
              }}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Minimum Log₂ Fold Change</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">{{
                props.formValues.geneExpression.minLog2FoldChange
              }}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Maximum Log₂ Fold Change</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">{{
                props.formValues.geneExpression.maxLog2FoldChange
              }}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >P-Value</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">{{
                props.formValues.geneExpression.pValue
              }}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download DEGs Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">{{
                props.formValues.geneExpression.downloadDEGsFiles ? "Yes" : "No"
              }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 3 Mutational Frequency -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-pink-400 text-pink-700 bg-pink-100 font-medium text-xs"
        >
          3
        </span>
        <h3 class="text-sm font-medium text-pink-800">Mutational Frequency</h3>
      </div>
      <div v-if="props.formValues.getFrequentlyMutatedNodes" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enabled</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">Yes</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadFrequentlyMutatedNodesFiles
                    ? "Yes"
                    : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 4 FDA Approved Therapies -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-indigo-400 text-indigo-700 bg-indigo-100 font-medium text-xs"
        >
          4
        </span>
        <h3 class="text-sm font-medium text-indigo-800">
          FDA Approved Therapies
        </h3>
      </div>
      <div
        v-if="props.formValues.fdaApprovedTherapies.length > 0"
        class="px-3 pb-3"
      >
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow
              v-for="(therapy, index) in props.formValues.fdaApprovedTherapies"
              :key="index"
            >
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                ><strong>{{ therapy.therapy }}</strong>
              </TableCell>
              <TableCell class="text-xs py-1 px-2 border-none">
                <strong>Related Drugs:</strong>
                {{ therapy.relatedDrugs?.join(", ") || "None" }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadFdaApprovedTherapiesFiles
                    ? "Yes"
                    : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 5 Clinical Trials -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-purple-400 text-purple-700 bg-purple-100 font-medium text-xs"
        >
          5
        </span>
        <h3 class="text-sm font-medium text-purple-800">Clinical Trials</h3>
      </div>
      <div
        v-if="props.formValues.clinicalTrialPhases.length > 0"
        class="px-3 pb-3"
      >
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Selected Phases</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.clinicalTrialPhases.join(", ") }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadClinicalTrialsFiles ? "Yes" : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 6 Experimental Therapies -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-sky-400 text-sky-700 bg-sky-100 font-medium text-xs"
        >
          6
        </span>
        <h3 class="text-sm font-medium text-sky-800">Experimental Therapies</h3>
      </div>
      <div v-if="props.formValues.expTherapies" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enabled</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">Yes</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Z-Score Threshold</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.expTherapiesZScore }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.downloadExpTherapiesFiles ? "Yes" : "No" }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 7 Repair Pathways -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-indigo-400 text-indigo-700 bg-indigo-100 font-medium text-xs"
        >
          7
        </span>
        <h3 class="text-sm font-medium text-indigo-800">Repair Pathways</h3>
      </div>
      <div v-if="props.formValues.repairPathways.length > 0" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Selected Pathways</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.repairPathways.join(", ") }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadRepairPathwaysFiles ? "Yes" : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 8 Signature Genes -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-cyan-400 text-cyan-700 bg-cyan-100 font-medium text-xs"
        >
          8
        </span>
        <h3 class="text-sm font-medium text-cyan-800">Signature Genes</h3>
      </div>
      <div
        v-if="
          props.formValues.signatureGenes.length > 0 ||
          props.formValues.panelsEnabled
        "
        class="px-3 pb-3"
      >
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow v-if="props.formValues.signatureGenes.length > 0">
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Selected Genes</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.signatureGenes.join(", ") }}
              </TableCell>
            </TableRow>
            <TableRow v-if="props.formValues.panelsEnabled">
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Selected Panels</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.panels.join(", ") }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadSignatureGenesFiles ? "Yes" : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 9 Node Enrichment -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-teal-400 text-teal-700 bg-teal-100 font-medium text-xs"
        >
          9
        </span>
        <h3 class="text-sm font-medium text-teal-800">Node Enrichment</h3>
      </div>
      <div v-if="props.formValues.nodeEnrichment" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enabled</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">Yes</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enrichment Library</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.enrichmentLibraries }}
              </TableCell>
            </TableRow>
            <TableRow v-if="props.formValues.enrichmentLibraryFiles.length > 0">
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enrichment Library Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.enrichmentLibraryFiles.join(", ") }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Min Gene Set Size</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.minGeneSetSize }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Max Gene Set Size</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.maxGeneSetSize }}
              </TableCell>
            </TableRow>

            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >P-Adjust Threshold</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.padjustThreshold }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadNodeEnrichmentFiles ? "Yes" : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 10 Edge Connectivity -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-emerald-400 text-emerald-700 bg-emerald-100 font-medium text-xs"
        >
          10
        </span>
        <h3 class="text-sm font-medium text-emerald-800">Edge Connectivity</h3>
      </div>
      <div v-if="props.formValues.edgeConnectivity" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enabled</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">Yes</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadEdgeConnectivityFiles ? "Yes" : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 11 Boolean Modelling -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-green-400 text-green-700 bg-green-100 font-medium text-xs"
        >
          11
        </span>
        <h3 class="text-sm font-medium text-green-800">Boolean Modelling</h3>
      </div>
      <div v-if="props.formValues.booleanModelling" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Enabled</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">Yes</TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Project</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.booleanModellingProject }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Method</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.booleanModellingMethod }}
              </TableCell>
            </TableRow>
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Download Files</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{
                  props.formValues.downloadBooleanModellingFiles ? "Yes" : "No"
                }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Step skipped</div>
      </div>
    </div>

    <!-- Step 12 Contact Information -->
    <div class="mb-2">
      <div class="p-3 flex items-center">
        <span
          class="w-6 h-6 rounded-full flex items-center justify-center mr-3 border-2 border-blue-400 text-blue-700 bg-blue-100 font-medium text-xs"
        >
          12
        </span>
        <h3 class="text-sm font-medium text-blue-800">Contact Information</h3>
      </div>
      <div v-if="props.formValues.userEmail" class="px-3 pb-3">
        <Table class="border-none">
          <TableBody
            class="[&_tr:nth-child(even)]:bg-gray-50 [&_tr]:border-none"
          >
            <TableRow>
              <TableCell class="font-medium w-1/3 text-xs py-1 px-2 border-none"
                >Email Address</TableCell
              >
              <TableCell class="text-xs py-1 px-2 border-none">
                {{ props.formValues.userEmail }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div v-else class="px-3 pb-3">
        <div class="text-sm text-gray-500 italic">Not specified</div>
      </div>
    </div>

    <!-- Scroll Bar -->
    <ScrollBar />

    <template #footer>
      <div class="flex justify-between">
        <Button
          variant="outline"
          type="button"
          @click="$emit('prev')"
          :disabled="props.isSubmitting"
        >
          <Icon name="mingcute:left-line" /> Previous
        </Button>
        <Button type="submit" :disabled="props.isSubmitting">
          Create Network
          <Icon
            v-if="props.isSubmitting"
            name="mingcute:loading-line"
            class="w-5 h-5 animate-spin"
          />
          <Icon v-else name="mingcute:right-line" />
        </Button>
      </div>
    </template>
  </BaseStepCard>
</template>

<script setup lang="ts">
import BaseStepCard from "../BaseStepCard.vue";
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";

import type { CreateNetworkFormType } from "@/schemas/createNetworkForm";
import type { FormStep } from "@/types/stepTypes";

// Components - temporarily commented out due to import issues
// import StepStatusLegend from "./components/StepStatusLegend.vue";
// import ReviewStepItem from "./components/ReviewStepItem.vue";

// Minimal interface for step configuration
interface StepConfig {
  number: number;
  title: string;
  type: "simple" | "complex" | "array" | "multiArray";
  field?: string;
  fields?: string[];
  subFields?: Array<{
    key: string;
    label: string;
    type: string;
  }>;
  fallbackText?: string;
  disabledText?: string;
  emptyText?: string;
}

const props = defineProps<{
  formValues: CreateNetworkFormType;
  formSteps: FormStep;
  isSubmitting: boolean;
  validatedSteps?: number[];
  skippedSteps?: number[];
}>();

const emit = defineEmits<{
  (e: "prev"): void;
}>();
</script>
