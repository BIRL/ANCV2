import type { CreateNetworkFormType } from "@/schemas/createNetworkForm";

// Builds the request body for POST /Create-Network/network-create.
// Copied verbatim from transformFormData in pages/createNetwork.vue so both
// views send exactly the same payload to the backend.
export const transformNetworkFormData = (values: CreateNetworkFormType) => {
  const transformedData = {
    // Step 1: Cancer Type
    cancer_type: values.cancerType,

    // Step 2: Gene Expression Parameters
    gene_expression: values.geneExpression.enabled,
    degs_project: values.geneExpression.degsProject,
    min_log2_fold_change: values.geneExpression.minLog2FoldChange,
    max_log2_fold_change: values.geneExpression.maxLog2FoldChange,
    p_value: values.geneExpression.pValue,
    download_degs_files: values.geneExpression.downloadDEGsFiles,

    // Step 3: Mutational Frequency
    get_frequently_mutated_nodes: values.getFrequentlyMutatedNodes,
    download_frequently_mutated_nodes_files:
      values.downloadFrequentlyMutatedNodesFiles,

    // Step 4: FDA Approved Therapies
    fda_approved_therapies: values.fdaApprovedTherapies.map((therapy) => ({
      fda_therapy: therapy.therapy,
      related_drugs: therapy.relatedDrugs,
    })),
    download_fda_approved_therapies_files:
      values.downloadFdaApprovedTherapiesFiles,

    // Step 5: Clinical Trials
    clinical_trial_phases: values.clinicalTrialPhases,
    download_clinical_trial_files: values.downloadClinicalTrialsFiles,

    // Step 6: Experimental Therapies
    exp_therapies: values.expTherapies,
    exp_therapies_z_score: values.expTherapiesZScore,
    download_exp_therapies_files: values.downloadExpTherapiesFiles,

    // Step 7: Repair Pathways
    repair_pathways: values.repairPathways,
    download_repair_pathways_files: values.downloadRepairPathwaysFiles,

    // Step 8: Signature Genes
    signature_genes: values.signatureGenes,
    download_signature_genes_files: values.downloadSignatureGenesFiles,
    panels_enabled: values.panelsEnabled,
    panels: values.panels,

    // Legacy fields (not in current form)
    // get_panel_nodes: false,
    // download_panels_files: false,

    // Step 9: Node Enrichment
    node_enrichment: values.nodeEnrichment,
    node_sets_to_be_enriched: values.nodeSetsToBeEnriched,
    enrichment_libraries: values.enrichmentLibraries,
    enrichment_library_files: values.enrichmentLibraryFiles,
    min_gene_set_size: values.minGeneSetSize,
    max_gene_set_size: values.maxGeneSetSize,
    padjust_threshold: values.padjustThreshold,
    download_enrichment_files: values.downloadNodeEnrichmentFiles,

    // Step 10: Edge Connectivity
    edge_connectivity: values.edgeConnectivity,
    download_edge_connectivity_files: values.downloadEdgeConnectivityFiles,

    // Step 11: Boolean Modelling
    boolean_modelling: values.booleanModelling,
    boolean_modelling_project: values.booleanModellingProject,
    boolean_modelling_method: values.booleanModellingMethod,
    download_boolean_modelling_files: values.downloadBooleanModellingFiles,

    // Step 12: Contact Information
    user_email: values.userEmail,
  };

  return transformedData;
};
