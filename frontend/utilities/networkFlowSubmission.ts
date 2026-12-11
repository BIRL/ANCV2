import type { CreateNetworkFormType } from "@/schemas/createNetworkForm";
import type { CustomExpressionData } from "@/composables/useCustomExpressionData";
import { transformNetworkFormData } from "@/utilities/networkFormPayload";

/**
 * Request body for a job that uses uploaded expression data.
 * Sent as multipart/form-data to CUSTOM_DATA_ENDPOINT:
 *   payload        JSON: the normal create-network payload plus
 *                  expression_source and custom_data (below)
 *   counts_file    the user's counts file, unchanged
 *   metadata_file  the user's metadata file, unchanged
 * degs_project / boolean_modelling_project are CUSTOM_UPLOAD in this case.
 * See docs/custom-expression-data.md.
 */
export const buildCustomDataSubmission = (
  values: CreateNetworkFormType,
  data: CustomExpressionData
): FormData => {
  const { countsFile, metadataFile, report } = data.state;
  if (!countsFile || !metadataFile || !report?.summary) {
    throw new Error("Uploaded files are missing or have not been checked.");
  }

  const payload = {
    ...transformNetworkFormData(values),
    expression_source: "custom",
    custom_data: {
      counts_file_name: countsFile.name,
      metadata_file_name: metadataFile.name,
      gene_id_type: report.summary.geneIdType,
      genes: report.summary.genes,
      tumor_samples: report.summary.tumorSamples,
      normal_samples: report.summary.normalSamples,
      used_for_degs: !!values.geneExpression?.enabled,
      used_for_boolean_modelling: !!values.booleanModelling,
    },
  };

  const body = new FormData();
  body.append("payload", JSON.stringify(payload));
  body.append("counts_file", countsFile);
  body.append("metadata_file", metadataFile);
  return body;
};
