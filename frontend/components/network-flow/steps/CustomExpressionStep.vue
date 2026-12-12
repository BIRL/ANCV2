<template>
  <BaseStepCard
    :form-step="formSteps"
    title="Differential Gene Expression (your data)"
    description="Run DESeq2 on your own RNA-seq counts, tumor vs normal, instead of a TCGA project."
  >
    <CustomDataUploader :data="data" />

    <div v-if="data.state.report?.ok" class="space-y-6 border-t pt-6">
      <FormField v-slot="{ componentField }" name="geneExpression.minLog2FoldChange" validateOnChange>
        <FormItem>
          <FormLabel>Minimum Log₂ Fold Change</FormLabel>
          <FormControl>
            <Input type="number" step="0.1" v-bind="componentField" />
          </FormControl>
          <FormDescription>Genes below this value count as down-regulated.</FormDescription>
          <FormMessage />
        </FormItem>
      </FormField>
      <FormField v-slot="{ componentField }" name="geneExpression.maxLog2FoldChange" validateOnChange>
        <FormItem>
          <FormLabel>Maximum Log₂ Fold Change</FormLabel>
          <FormControl>
            <Input type="number" step="0.1" v-bind="componentField" />
          </FormControl>
          <FormDescription>Genes above this value count as up-regulated.</FormDescription>
          <FormMessage />
        </FormItem>
      </FormField>
      <FormField v-slot="{ componentField }" name="geneExpression.pValue" validateOnChange>
        <FormItem>
          <FormLabel>P-Value</FormLabel>
          <FormControl>
            <Input type="number" step="0.01" v-bind="componentField" />
          </FormControl>
          <FormDescription>Significance threshold for differential expression.</FormDescription>
          <FormMessage />
        </FormItem>
      </FormField>
      <FormField v-slot="{ value, handleChange }" name="geneExpression.downloadDEGsFiles">
        <FormItem class="flex flex-row items-start space-x-3 space-y-0">
          <FormControl>
            <Checkbox :checked="value" @update:checked="handleChange" />
          </FormControl>
          <div class="space-y-1 leading-none">
            <FormLabel>Download DEG files</FormLabel>
            <FormDescription>Download the DESeq2 results after processing.</FormDescription>
          </div>
        </FormItem>
      </FormField>
    </div>

    <template #footer>
      <StepNavigation
        :show-next="!!data.state.report?.ok && !data.state.uploading"
        :show-skip="true"
        :show-prev="true"
        @prev="emit('prev')"
        @next="handleNext"
        @skip="handleSkip"
      />
    </template>
  </BaseStepCard>
</template>

<script setup lang="ts">
import { useForm } from "vee-validate";
import BaseStepCard from "@/components/network-form/BaseStepCard.vue";
import StepNavigation from "@/components/network-form/StepNavigation.vue";
import { validateMultipleFields } from "@/components/network-form/untils";
import CustomDataUploader from "../CustomDataUploader.vue";
import { Input } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/checkbox";
import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import type { CustomExpressionData } from "@/composables/useCustomExpressionData";
import type { FormStep } from "@/types/stepTypes";

const props = defineProps<{
  form: ReturnType<typeof useForm>;
  formSteps: FormStep;
  data: CustomExpressionData;
}>();

const emit = defineEmits<{
  (e: "prev"): void;
  (e: "next"): void;
  (e: "skip"): void;
}>();

const handleNext = async () => {
  if (!props.data.isReady()) return;
  // Upload now, so the server's check (gene mapping, labels) is shown while
  // the user is still on this step. Same files again = no second upload.
  const upload = await props.data.ensureUploaded();
  if (!upload) return; // errors are shown by CustomDataUploader

  // The server's project id goes where a TCGA project id normally goes.
  props.form.setFieldValue("geneExpression.enabled", true);
  props.form.setFieldValue("geneExpression.degsProject", upload.project_id);
  const valid = await validateMultipleFields(props.form, [
    "geneExpression.degsProject",
    "geneExpression.minLog2FoldChange",
    "geneExpression.maxLog2FoldChange",
    "geneExpression.pValue",
  ]);
  if (valid) emit("next");
};

// Same values as GeneExpressionStep's Skip. The uploaded files are kept,
// because Boolean modelling can still use them.
const handleSkip = () => {
  props.form.setFieldValue("geneExpression.enabled", false);
  props.form.setFieldValue("geneExpression.degsProject", "");
  props.form.setFieldValue("geneExpression.minLog2FoldChange", -2.5);
  props.form.setFieldValue("geneExpression.maxLog2FoldChange", 2.5);
  props.form.setFieldValue("geneExpression.pValue", 0.05);
  props.form.setFieldValue("geneExpression.downloadDEGsFiles", true);
  emit("skip");
};
</script>
