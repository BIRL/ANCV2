<template>
  <!-- Step Card Header -->
  <BaseStepCard
    :form-step="props.formSteps"
    :title="formSteps.title"
    :description="formSteps.description"
  >
    <!-- Error Alert -->
    <ErrorAlert
      v-if="localError || error"
      :error="localError?.message || error?.message"
      :title="localError?.title || error?.title || 'Error'"
    />

    <!-- Loading Skeleton -->
    <div v-if="pending" class="flex flex-col gap-4">
      <div
        class="flex flex-row gap-1 items-center justify-center text-sm text-muted-foreground animate-pulse"
      >
        <Icon name="mingcute:loading-line" class="w-5 h-5 animate-spin" />
        Loading projects for differential expression analysis. Please wait...
      </div>
      <div v-for="i in 4" :key="i" class="flex flex-col gap-1">
        <Skeleton class="h-5 w-20" />
        <Skeleton class="h-10 w-full" />
      </div>
    </div>

    <!-- Form Fields -->
    <div v-if="!pending && !error" class="space-y-6" v-auto-animate>
      <!-- No Projects Available Message -->
      <div
        v-if="!pending && !error && degsProjects.length === 0"
        class="text-center py-8"
      >
        <div class="text-muted-foreground">
          <Icon name="lucide:info" class="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p>No projects available for the selected cancer type.</p>
          <p class="text-sm">
            Please try a different cancer type or contact support if this issue
            persists.
          </p>
        </div>
      </div>

      <!-- Form Fields Container -->
      <div v-if="!pending && degsProjects.length > 0" class="space-y-6">
        <!-- GDC Specific Projects -->
        <FormField
          v-slot="{ field, handleChange }"
          name="geneExpression.degsProject"
          validateOnChange
        >
          <FormItem>
            <FormLabel>GDC Specific Projects</FormLabel>
            <FormControl>
              <Popover v-model:open="isPopoverOpen">
                <PopoverTrigger as-child>
                  <Button
                    variant="outline"
                    :disabled="!!error"
                    :class="
                      cn(
                        'w-full justify-between font-normal',
                        !field.value && 'text-muted-foreground'
                      )
                    "
                  >
                    <span v-if="field.value">{{ field.value }}</span>
                    <span v-else>Select a GDC specific project</span>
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
                    <CommandInput placeholder="Search projects..." />
                    <CommandList>
                      <CommandEmpty>No projects found.</CommandEmpty>
                      <CommandGroup>
                        <CommandItem
                          v-for="project in degsProjects"
                          :key="project.project_id"
                          :value="project.project_id"
                          @select="
                            () => {
                              handleChange(project.project_id);
                              isPopoverOpen = false;
                            }
                          "
                        >
                          <Icon
                            :name="
                              field.value === project.project_id
                                ? 'lucide:check'
                                : 'lucide:circle'
                            "
                            :class="
                              cn(
                                'mr-2 h-4 w-4',
                                field.value === project.project_id
                                  ? 'opacity-100'
                                  : 'opacity-0'
                              )
                            "
                          />
                          <div class="flex flex-col">
                            <span>{{ project.project_id }}</span>
                            <span class="text-xs text-muted-foreground">
                              {{ project.tumor_samples }} tumor,
                              {{ project.normal_samples }}
                              normal samples
                            </span>
                          </div>
                        </CommandItem>
                      </CommandGroup>
                    </CommandList>
                  </Command>
                </PopoverContent>
              </Popover>
            </FormControl>
            <FormDescription>
              Select a GDC specific project for selected cancer type for
              differential expression analysis.
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>

        <!-- Minimum Log₂ Fold Change -->
        <FormField
          v-slot="{ componentField }"
          name="geneExpression.minLog2FoldChange"
          validateOnChange
        >
          <FormItem>
            <FormLabel>Minimum Log₂ Fold Change</FormLabel>
            <FormControl>
              <Input type="number" step="0.1" v-bind="componentField" />
            </FormControl>
            <FormDescription>
              The minimum log₂ fold change threshold for differential expression
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>

        <!-- Maximum Log₂ Fold Change -->
        <FormField
          v-slot="{ componentField }"
          name="geneExpression.maxLog2FoldChange"
          validateOnChange
        >
          <FormItem>
            <FormLabel>Maximum Log₂ Fold Change</FormLabel>
            <FormControl>
              <Input type="number" step="0.1" v-bind="componentField" />
            </FormControl>
            <FormDescription>
              The maximum log₂ fold change threshold for differential expression
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>

        <!-- p-value -->
        <FormField
          v-slot="{ componentField }"
          name="geneExpression.pValue"
          validateOnChange
        >
          <FormItem>
            <FormLabel>p-value</FormLabel>
            <FormControl>
              <Input type="number" step="0.01" v-bind="componentField" />
            </FormControl>
            <FormDescription>
              The statistical significance threshold
            </FormDescription>
            <div v-auto-animate>
              <FormMessage />
            </div>
          </FormItem>
        </FormField>

        <!-- Separator -->
        <Separator class="my-4" />

        <!-- Download Differential Expression Files -->
        <FormField
          v-slot="{ value, handleChange }"
          name="geneExpression.downloadDEGsFiles"
          validateOnChange
        >
          <FormItem class="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox :checked="value" @update:checked="handleChange" />
            </FormControl>
            <div class="space-y-1 leading-none">
              <FormLabel>Download Differential Expression Files</FormLabel>
              <FormDescription>
                Download the differential expression analysis files after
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
        :show-next="!pending && !error && degsProjects.length > 0"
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
import { Input } from "@/components/ui/input";
import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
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
import { cn } from "@/lib/utils";

import { Skeleton } from "@/components/ui/skeleton";
import ErrorAlert from "@/components/shared/ErrorAlert.vue";
import { ref } from "vue";
import type { DegsProject } from "@/components/networkVisualization/cytoscape/composables/useDegsProjects";
import StepNavigation from "../StepNavigation.vue";
import { validateMultipleFields } from "../untils";
import type { FormStep } from "@/types/stepTypes";

const isPopoverOpen = ref(false);
const localError = ref<{ message: string; title: string } | null>(null);

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  degsProjects: DegsProject[];
  pending: boolean;
  error: any;
  formSteps: FormStep;
}>();

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();

onMounted(() => {
  if (!props.form.values.cancerType) {
    localError.value = {
      message:
        "Please go back to step 1 and select a cancer type before proceeding",
      title: "Cancer Type Required",
    };
  }
});

const handleNext = async () => {
  // Set geneExpression.enabled to true
  await props.form.setFieldValue("geneExpression.enabled", true);

  // Validate multiple fields
  const isValid = await validateMultipleFields(props.form, [
    "geneExpression.degsProject",
    "geneExpression.minLog2FoldChange",
    "geneExpression.maxLog2FoldChange",
    "geneExpression.pValue",
  ]);

  if (isValid) {
    emit("next");
  }
};

const handleSkip = () => {
  // Set form fields to default values from schema
  props.form.setFieldValue("geneExpression.enabled", false);
  props.form.setFieldValue("geneExpression.degsProject", "");
  props.form.setFieldValue("geneExpression.minLog2FoldChange", -2.5);
  props.form.setFieldValue("geneExpression.maxLog2FoldChange", 2.5);
  props.form.setFieldValue("geneExpression.pValue", 0.05);
  props.form.setFieldValue("geneExpression.downloadDEGsFiles", true);

  emit("skip");
};
</script>
