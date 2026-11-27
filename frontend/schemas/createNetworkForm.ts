import * as yup from 'yup'

export const createNetworkFormSchema = yup.object({
  // Step 1: Cancer Type
  cancerType: yup.string()
    .required("Please select a cancer type").default(''),

  // Step 2: Gene Expression Parameters
  geneExpression: yup.object({
    enabled: yup.boolean().default(false),
    degsProject: yup.string()
      .when('enabled', {
        is: true,
        then: (schema) => schema.required("Please select a project"),
        otherwise: (schema) => schema.optional()
      })
      .default(''),
    minLog2FoldChange: yup.number()
      .typeError("Please enter a valid number")
      .when('enabled', {
        is: true,
        then: (schema) => schema.required("Minimum Log₂ Fold Change is required"),
        otherwise: (schema) => schema.optional()
      })
      .min(-10, "Value must be between -10 and 10")
      .max(10, "Value must be between -10 and 10")
      .test('minNotGreaterThanMax', 'Minimum Log₂ Fold Change cannot be greater than Maximum Log₂ Fold Change', function (value) {
        const { maxLog2FoldChange } = this.parent;
        return !value || !maxLog2FoldChange || value <= maxLog2FoldChange;
      })
      .default(-2.5),
    maxLog2FoldChange: yup.number()
      .typeError("Please enter a valid number")
      .when('enabled', {
        is: true,
        then: (schema) => schema.required("Maximum Log₂ Fold Change is required"),
        otherwise: (schema) => schema.optional()
      })
      .min(-10, "Value must be between -10 and 10")
      .max(10, "Value must be between -10 and 10")
      .test('maxNotLessThanMin', 'Maximum Log₂ Fold Change cannot be less than Minimum Log₂ Fold Change', function (value) {
        const { minLog2FoldChange } = this.parent;
        return !value || !minLog2FoldChange || value >= minLog2FoldChange;
      })
      .default(2.5),
    pValue: yup.number()
      .typeError("Please enter a valid number")
      .when('enabled', {
        is: true,
        then: (schema) => schema.required("P-Value is required"),
        otherwise: (schema) => schema.optional()
      })
      .min(0, "Value must be between 0 and 1")
      .max(1, "Value must be between 0 and 1")
      .default(0.05),
    downloadDEGsFiles: yup.boolean().default(true),
  }).default({
    enabled: false,
    degsProject: '',
    minLog2FoldChange: -2.5,
    maxLog2FoldChange: 2.5,
    pValue: 0.05,
    downloadDEGsFiles: true,
  }),

  // Step 3: Mutational Frequency
  getFrequentlyMutatedNodes: yup.boolean().default(false),
  downloadFrequentlyMutatedNodesFiles: yup.boolean().default(true),

  // Step 4: FDA Approved Therapies
  fdaApprovedTherapies: yup.array().of(
    yup.object({
      therapy: yup.string().required(),
      relatedDrugs: yup.array().of(yup.string()).min(1, 'At least one drug must be selected for this therapy')
    })
  ).test('at-least-one-therapy-with-drugs', 'At least one therapy must have drugs selected', function (value) {
    if (!value || value.length === 0) return true; // Allow empty array (skip case)
    return value.some(therapy => therapy.relatedDrugs && therapy.relatedDrugs.length > 0);
  }).test('no-therapies-without-drugs', 'Selected therapies must have available drugs', function (value) {
    if (!value || value.length === 0) return true; // Allow empty array (skip case)
    // This validation will be handled in the component since we need access to therapiesWithDrugs data
    return true;
  }).default([]),
  downloadFdaApprovedTherapiesFiles: yup.boolean().default(true),

  // Step 5: Clinical Trials
  clinicalTrialPhases: yup.array().of(yup.string()).default([]),
  downloadClinicalTrialsFiles: yup.boolean().default(true),

  // Step 6: Experimental Therapies
  expTherapies: yup.boolean().default(false),
  expTherapiesZScore: yup.number()
    .typeError("Please enter a valid number")
    .min(-99, "Z-Score must be between -99 and 99")
    .max(99, "Z-Score must be between -99 and 99")
    .default(-2.5),
  downloadExpTherapiesFiles: yup.boolean().default(true),

  // Step 7: Repair Pathways
  repairPathways: yup.array().of(yup.string()).default([]),
  downloadRepairPathwaysFiles: yup.boolean().default(true),

  // Step 8: Signature Genes
  signatureGenes: yup.array().of(yup.string()).default([]),
  panelsEnabled: yup.boolean().default(false),
  panels: yup.array().of(yup.string())
    .when('panelsEnabled', {
      is: true,
      then: (schema) => schema.required("Please select at least one panel").min(1, "Please select at least one panel"),
      otherwise: (schema) => schema
    })
    .default([]),
  downloadSignatureGenesFiles: yup.boolean().default(true),

  // Step 9: Node Enrichment
  nodeEnrichment: yup.boolean().default(false),
  enrichmentLibraries: yup.string()
    .when('nodeEnrichment', {
      is: true,
      then: (schema) => schema.required("Please select a database"),
      otherwise: (schema) => schema.optional().nullable()
    })
    .default(null),
  enrichmentLibraryFiles: yup.array()
    .of(yup.string())
    .when('nodeEnrichment', {
      is: true,
      then: (schema) => schema.required("Please select a enrichment library file").min(1, "Please select at least one enrichment library file"),
      otherwise: (schema) => schema
    })
    .default([]),
  nodeSetsToBeEnriched: yup.array()
    .of(yup.string())
    .when('nodeEnrichment', {
      is: true,
      then: (schema) => schema.required("Please select at least one node set to enrich").min(1, "Please select at least one node set to enrich"),
      otherwise: (schema) => schema
    })
    .default([]),
  minGeneSetSize: yup.number()
    .typeError("Please enter a valid number")
    .when('nodeEnrichment', {
      is: true,
      then: (schema) => schema.required("Minimum gene size is required"),
      otherwise: (schema) => schema
    })
    .min(1, "Minimum size must be at least 1")
    .max(500, "Maximum size must be at most 500")
    .test('minNotGreaterThanMax', 'Minimum size cannot be greater than maximum size', function (value) {
      const { maxGeneSetSize } = this.parent;
      return !value || !maxGeneSetSize || value <= maxGeneSetSize;
    })
    .default(5),
  maxGeneSetSize: yup.number()
    .typeError("Please enter a valid number")
    .when('nodeEnrichment', {
      is: true,
      then: (schema) => schema.required("Maximum gene size is required"),
      otherwise: (schema) => schema
    })
    .min(1, "Minimum size must be at least 1")
    .max(500, "Maximum size must be at most 500")
    .test('maxNotLessThanMin', 'Maximum size cannot be less than minimum size', function (value) {
      const { minGeneSetSize } = this.parent;
      return !value || !minGeneSetSize || value >= minGeneSetSize;
    })
    .default(500),
  padjustThreshold: yup.number()
    .typeError("Please enter a valid number")
    .when('nodeEnrichment', {
      is: true,
      then: (schema) => schema.required("P-Value is required"),
      otherwise: (schema) => schema
    })
    .min(0, "Value must be between 0 and 1")
    .max(1, "Value must be between 0 and 1")
    .default(0.05),
  downloadNodeEnrichmentFiles: yup.boolean().default(true),

  // Step 10: Edge Connectivity
  edgeConnectivity: yup.boolean().default(true),
  downloadEdgeConnectivityFiles: yup.boolean().default(true),

  // Step 11: Boolean Modelling
  booleanModelling: yup.boolean().default(false),
  booleanModellingProject: yup.string()
    .when('booleanModelling', {
      is: true,
      then: (schema) => schema.required("Please select a boolean modelling project"),
      otherwise: (schema) => schema
    })
    .default(''),
  booleanModellingMethod: yup.string()
    .when('booleanModelling', {
      is: true,
      then: (schema) => schema.required('Please select a boolean modelling method'),
      otherwise: (schema) => schema
    })
    .default(''),
  downloadBooleanModellingFiles: yup.boolean().default(true),

  // Step 12: Contact Information
  userEmail: yup.string()
    .required("Email is required")
    .email("Please enter a valid email address")
    .default(''),

});

// Add type export
export type CreateNetworkFormType = yup.InferType<typeof createNetworkFormSchema>; 
