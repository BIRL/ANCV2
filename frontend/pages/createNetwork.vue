<script setup lang="ts">
import { vAutoAnimate } from "@formkit/auto-animate/vue";
import { ref } from "vue";
import { toTypedSchema } from "@vee-validate/yup";
import { useForm } from "vee-validate";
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
import VerticalStepsList from "@/components/network-form/VerticalStepsList.vue";
import StepProgressBar from "@/components/network-form/StepProgressBar.vue";
import StepInformationPanel from "@/components/network-form/StepInformationPanel.vue";
import {
  createNetworkFormSchema,
  type CreateNetworkFormType,
} from "@/schemas/createNetworkForm";
import { useRuntimeConfig } from "nuxt/app";
import type { FormStep } from "@/types/stepTypes";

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

const formSteps: FormStep[] = [
  {
    number: 1,
    title: "Cancer Type Selection",
    description:
      "Select the type of cancer you want to analyze. Cancer types are acquired from Genomic Data Commons.",
    detailDescription:
      "AutoNetCan enables customized network construction for 28 cancer types. For a full list of cancer types, please refer to the <a href='https://portal.gdc.cancer.gov/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Genomic Data Commons (GDC) portal</a>.",
    whatThisStepDoes: [
      "Determines which gene expression datasets to use",
      "Sets the context for mutational analysis",
      "Influences therapy and drug recommendations",
      "Affects pathway and enrichment analysis",
    ],
    tips: ["Choose the most specific cancer type available for better results"],
    validated: false,
    skipped: false,
    visited: true,
    colors: {
      bg: "bg-red-50",
      border: "border-red-200",
      hoverBg: "hover:bg-red-100",
      hoverBorder: "hover:border-red-300",
      indicatorBg: "bg-red-100",
      indicatorBorder: "border-red-400",
      selectedBg: "bg-red-100",
      selectedBorder: "border-red-400",
    },
  },
  {
    number: 2,
    title: "Differential Gene Expression",
    description:
      "Identifies genes significantly altered between tumor and normal samples using RNA-Seq data from the Genomic Data Commons (GDC) portal.",
    detailDescription:
      "Users can fine-tune the node list by setting statistical thresholds such as p-value and log₂ fold change, enabling control over the stringency of differential expression filtering based on study requirements.<br> Link to <a href='https://portal.gdc.cancer.gov/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>GDC portal</a>.",
    whatThisStepDoes: [
      "Identifies up and down-regulated genes",
      "Uses statistical thresholds for significance",
      "Downloads DEG files for further analysis",
      "Provides fold change and p-value filtering",
    ],
    tips: [
      "Lower p-values indicate more significant results",
      "Consider biological relevance alongside statistical significance",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-orange-50",
      border: "border-orange-200",
      hoverBg: "hover:bg-orange-100",
      hoverBorder: "hover:border-orange-300",
      indicatorBg: "bg-orange-100",
      indicatorBorder: "border-orange-400",
      selectedBg: "bg-orange-100",
      selectedBorder: "border-orange-400",
    },
  },
  {
    number: 3,
    title: "Mutational Frequency",
    description:
      "Extracts high-frequency mutated genes specific to each cancer type from the Genomic Data Commons (GDC) portal.",
    detailDescription:
      "For the selected cancer type, AutoNetCan retrieves the full set of genes reported in the mutational frequency data from the <a href='https://portal.gdc.cancer.gov/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>GDC portal</a>, ensuring comprehensive coverage of mutation-driven alterations.",
    whatThisStepDoes: [
      "Identifies commonly mutated genes",
      "Helps find potential driver mutations",
      "Provides mutation frequency data",
      "Downloads mutation analysis files",
    ],
    tips: [
      "Focus on genes with high mutation frequencies",
      "Consider both coding and non-coding mutations",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-pink-50",
      border: "border-pink-200",
      hoverBg: "hover:bg-pink-100",
      hoverBorder: "hover:border-pink-300",
      indicatorBg: "bg-pink-100",
      indicatorBorder: "border-pink-400",
      selectedBg: "bg-pink-100",
      selectedBorder: "border-pink-400",
    },
  },
  {
    number: 4,
    title: "FDA Approved Therapies",
    description:
      "Adds drug targets linked to clinically approved treatments, including chemotherapy, targeted therapy, immunotherapy, hormonal therapy, and others.",
    detailDescription:
      "Select FDA-approved therapies and drugs that target genes identified in your analysis. This provides clinically relevant treatment options.<br>Therapies are curated from established sources such as the <a href='https://www.cancerresearchuk.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Cancer Research UK</a>, <a href='https://www.mycancergenome.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>My Cancer Genome</a>, <a href='https://www.anticancerfund.org/en' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Anticancer Fund</a>, and the <a href='https://www.cancer.gov/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>NIH–National Cancer Institute (NCI)</a>. Corresponding targets are identified using <a href='https://www.pandrugs.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>PanDrugs</a>, <a href='https://go.drugbank.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>DrugBank</a>, and the <a href='https://idrblab.net/ttd/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Therapeutic Target Database (TTD)</a>, ensuring reliable mapping of validated therapeutic targets.",
    whatThisStepDoes: [
      "Shows FDA-approved drugs for your cancer type",
      "Links drugs to target genes",
      "Downloads therapy information files",
    ],
    tips: [
      "Consider combination therapies for better outcomes",
      "“Other Category” refers to the therapies that are not classified in the other defined categories",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-indigo-50",
      border: "border-indigo-200",
      hoverBg: "hover:bg-indigo-100",
      hoverBorder: "hover:border-indigo-300",
      indicatorBg: "bg-indigo-100",
      indicatorBorder: "border-indigo-400",
      selectedBg: "bg-indigo-100",
      selectedBorder: "border-indigo-400",
    },
  },
  {
    number: 5,
    title: "Clinical Trials",
    description:
      "Incorporates targets of drugs currently under clinical investigation to capture emerging treatment strategies.",
    detailDescription:
      "Therapies are sourced from <a href='https://www.clinicaltrials.gov/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>ClinicalTrials.gov</a>, spanning a broad range of investigational agents. Their molecular targets are mapped using <a href='https://www.pandrugs.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>PanDrugs</a>, <a href='https://go.drugbank.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>DrugBank</a>, and the <a href='https://idrblab.net/ttd/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Therapeutic Target Database</a>, ensuring accurate and up-to-date linkage between trial-stage therapies and their corresponding gene targets.",
    whatThisStepDoes: [
      "Shows ongoing clinical trials",
      "Provides trial phase information",
      "Identifies investigational drugs",
      "Downloads trial data files",
    ],
    tips: [
      "Phase III trials are closest to approval",
      "Consider trial eligibility criteria",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-purple-50",
      border: "border-purple-200",
      hoverBg: "hover:bg-purple-100",
      hoverBorder: "hover:border-purple-300",
      indicatorBg: "bg-purple-100",
      indicatorBorder: "border-purple-400",
      selectedBg: "bg-purple-100",
      selectedBorder: "border-purple-400",
    },
  },
  {
    number: 6,
    title: "Experimental Therapies",
    description:
      "Captures targets of preclinical or early-phase compounds with potential therapeutic relevance.",
    detailDescription:
      "Drug data is sourced from the <a href='https://www.cancerrxgene.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Genomics of Drug Sensitivity in Cancer (GDSC)</a> database, which provides pharmacogenomic profiles across cancer cell lines. Molecular targets are mapped using <a href='https://www.pandrugs.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>PanDrugs</a>, <a href='https://go.drugbank.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>DrugBank</a>, and <a href='https://idrblab.net/ttd/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>TTD</a>, enabling integration into the network.",
    whatThisStepDoes: [
      "Shows experimental drug candidates",
      "Provides Z-score based ranking",
      "Identifies novel therapeutic targets",
      "Downloads experimental therapy data",
    ],
    tips: [
      "In GDSC, lower Z-scores indicate greater drug sensitivity. This step filters drugs with Z-scores equal to or below a user-defined threshold to prioritize promising compounds.",
      "These therapies may not be widely available yet",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-sky-50",
      border: "border-sky-200",
      hoverBg: "hover:bg-sky-100",
      hoverBorder: "hover:border-sky-300",
      indicatorBg: "bg-sky-100",
      indicatorBorder: "border-sky-400",
      selectedBg: "bg-sky-100",
      selectedBorder: "border-sky-400",
    },
  },
  {
    number: 7,
    title: "Repair Pathways",
    description:
      "Incorporates genes involved in major DNA repair mechanisms based on curated pathway annotations.",
    detailDescription:
      "Relevant pathways are sourced from <a href='https://repairtoire.genesilico.pl/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>RepaiRtoire</a> and <a href='https://reactome.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Reactome</a>, covering key mechanisms like homologous recombination, mismatch repair, base excision repair, and nucleotide excision repair. These genes are critical in cancer biology due to their role in maintaining genomic stability.<br><br>Integrating DNA repair components enables the identification of synthetic lethality targets and enhances the network's translational relevance for therapy development.",
    whatThisStepDoes: [
      "Identifies DNA repair pathway genes",
      "Shows pathway dysregulation",
      "Provides repair mechanism insights",
      "Downloads pathway analysis files",
    ],
    tips: [
      "Repair pathway defects can be therapeutic targets",
      "Consider synthetic lethality approaches",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-indigo-50",
      border: "border-indigo-200",
      hoverBg: "hover:bg-indigo-100",
      hoverBorder: "hover:border-indigo-300",
      indicatorBg: "bg-indigo-100",
      indicatorBorder: "border-indigo-400",
      selectedBg: "bg-indigo-100",
      selectedBorder: "border-indigo-400",
    },
  },
  {
    number: 8,
    title: "Signature Genes",
    description:
      "Adds tumor suppressors, oncogenes, driver genes, and curated cancer panel genes from subtype-specific databases to enhance cancer-type characterization.",
    detailDescription:
      "This step integrates cancer-relevant genes, including tumor suppressors, oncogenes, and drivers from <a href='https://pubmed.ncbi.nlm.nih.gov/31110280/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>CancerMine</a>, a literature-mined resource of gene–cancer associations. To increase clinical relevance, genes from commercial and academic cancer panels are also included, helping to capture subtype-specific molecular features and regulatory hubs.<br><br>Panel genes are aggregated from sources such as <a href='https://biogenex.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>BioGenex</a>, <a href='https://neogenomics.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>NeoGenomics</a>, <a href='https://www.mygenomics.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>myGenomics</a>, <a href='https://www.centogene.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Centogene</a>, <a href='https://pathology.jhu.edu/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Johns Hopkins Molecular Diagnostics</a>, <a href='https://sapac.illumina.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Illumina</a>, <a href='https://www.thermofisher.com/pk/en/home.html' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>ThermoFisher</a>, <a href='https://mft.nhs.uk/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Manchester NHS</a>, <a href='https://www.invitae.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Invitae</a>, <a href='https://genomics.ucsf.edu/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>UCSF Genetics</a>, <a href='https://www.idtdna.com/page' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>IDT</a>, and <a href='https://guardanthealth.com/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Guardant360</a>. These ensure incorporation of clinically validated markers, improving network interpretability and translational potential.",
    whatThisStepDoes: [
      "Identifies cancer-specific gene signatures",
      "Provides biomarker candidates",
      "Shows gene panel options",
      "Downloads signature gene files",
    ],
    tips: [
      "Signature genes can be used for diagnosis",
      "Consider tissue-specific signatures",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-cyan-50",
      border: "border-cyan-200",
      hoverBg: "hover:bg-cyan-100",
      hoverBorder: "hover:border-cyan-300",
      indicatorBg: "bg-cyan-100",
      indicatorBorder: "border-cyan-400",
      selectedBg: "bg-cyan-100",
      selectedBorder: "border-cyan-400",
    },
  },
  {
    number: 9,
    title: "Node Enrichment",
    description:
      "Performs over-representation analysis using curated libraries (MSigDB, Enrichr) to identify contextually relevant biological pathways and functional modules.",
    detailDescription:
      "This step applies Over-Representation Analysis (ORA) to the gene set derived from the constructed network to highlight significantly enriched biological processes, pathways, and molecular functions.<br><br><strong>Input:</strong><br>Genes from the finalized network.<br><br><strong>Enrichment Databases:</strong><br>• <a href='https://www.gsea-msigdb.org/gsea/msigdb' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>MSigDB</a>: 33 libraries, including hallmark pathways, transcription factors, and Gene Ontology terms.<br>• <a href='https://maayanlab.cloud/Enrichr/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Enrichr</a>: 172 libraries, covering drug signatures, kinase targets, and signaling pathways.<br><br><strong>Filtering Criteria:</strong><br>• Minimum gene overlap: 5<br>• Maximum gene overlap: 500<br>These thresholds exclude gene sets that are too specific or too broad, ensuring the enrichment results remain biologically meaningful and statistically robust.",
    whatThisStepDoes: [
      "Identifies enriched biological processes",
      "Shows pathway associations",
      "Provides statistical significance",
      "Downloads enrichment results",
    ],
    tips: [
      "Lower adjusted p-values indicate stronger enrichment",
      "Focus on biologically relevant processes",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-teal-50",
      border: "border-teal-200",
      hoverBg: "hover:bg-teal-100",
      hoverBorder: "hover:border-teal-300",
      indicatorBg: "bg-teal-100",
      indicatorBorder: "border-teal-400",
      selectedBg: "bg-teal-100",
      selectedBorder: "border-teal-400",
    },
  },
  {
    number: 10,
    title: "Edge Connectivity",
    description:
      "Establishes directed edges between nodes using experimentally validated interactions from curated sources like INDRA, SIGNOR, OmniPath, and TRRUST.",
    detailDescription:
      "This step constructs a biologically coherent network by creating directional connections (source → target) between nodes based on experimentally supported regulatory and signaling interactions.<br><br><strong>Interaction Databases Used:</strong><br>• <a href='https://www.indra.bio/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>INDRA</a> – Literature-mined mechanistic statements with evidence links<br>• <a href='https://signor.uniroma2.it/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>SIGNOR</a> – Expert-curated causal interactions in signaling pathways<br>• <a href='https://omnipathdb.org/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>OmniPath</a> – Integrates multiple pathway resources for regulatory biology<br>• <a href='https://www.grnpedia.org/trrust/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>TRRUST</a> – Focused on transcriptional regulation between TFs and target genes<br><br>By integrating these sources, AutoNetCan ensures the resulting network reflects real-world molecular relationships, forming a solid foundation for subsequent logical modeling and simulations.",
    whatThisStepDoes: [
      "Shows gene interaction patterns",
      "Identifies hub genes",
      "Provides network topology analysis",
      "Downloads connectivity data",
    ],
    tips: [
      "Hub genes are often important regulators",
      "High connectivity may indicate essential genes",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-emerald-50",
      border: "border-emerald-200",
      hoverBg: "hover:bg-emerald-100",
      hoverBorder: "hover:border-emerald-300",
      indicatorBg: "bg-emerald-100",
      indicatorBorder: "border-emerald-400",
      selectedBg: "bg-emerald-100",
      selectedBorder: "border-emerald-400",
    },
  },
  {
    number: 11,
    title: "Boolean Modelling",
    description:
      "Infers Boolean logic rules describing how each node is regulated based on upstream interactions and expression data.",
    detailDescription:
      "<strong>Modeling Options:</strong><br><strong>Method 1: Truth Table–Based Inference</strong><br>• RNA-Seq data is binarized into a truth table.<br>• Boolean rules are generated where the target output = 1, inferring possible logic gates.<br>• Can be applied when only directionality of interactions is known (no activation/inhibition info required).<br><a href='https://bmcsystbiol.biomedcentral.com/articles/10.1186/s12918-016-0341-9' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Reference</a><br><br><strong>Method 2: Expectation-Maximization (EM)–Based Inference</strong><br>• Uses a probabilistic EM framework to infer logic gates using both edge direction and interaction type (activation/inhibition).<br>• Requires regulatory edges with known interaction types.<br>• Limitation: Supports a maximum of 15 regulators per node; nodes exceeding this limit are flagged and skipped.<br><a href='https://pubmed.ncbi.nlm.nih.gov/36790055/' target='_blank' rel='noopener noreferrer' class='text-primary hover:underline'>Reference</a>",
    whatThisStepDoes: [
      "Creates logical network models",
      "Predicts gene interactions",
      "Downloads model files",
    ],
    tips: [
      "Choose appropriate modeling methods",
      "Consider model complexity vs. accuracy",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-slate-50",
      border: "border-slate-200",
      hoverBg: "hover:bg-slate-100",
      hoverBorder: "hover:border-slate-300",
      indicatorBg: "bg-slate-100",
      indicatorBorder: "border-slate-400",
      selectedBg: "bg-slate-100",
      selectedBorder: "border-slate-400",
    },
  },
  {
    number: 12,
    title: "Contact Information",
    description:
      "Once your network construction job is submitted, AutoNetCan provides timely updates and result access via email.",
    detailDescription:
      "Provide your contact information so we can send you the results of your network analysis and keep you updated on the progress.",
    whatThisStepDoes: [
      "Ensures you receive analysis results",
      "Provides progress updates",
      "Enables result sharing",
      "Maintains communication channel",
    ],
    tips: ["Use a valid email address", "Check your spam folder for updates"],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-blue-50",
      border: "border-blue-200",
      hoverBg: "hover:bg-blue-100",
      hoverBorder: "hover:border-blue-300",
      indicatorBg: "bg-blue-100",
      indicatorBorder: "border-blue-400",
      selectedBg: "bg-blue-100",
      selectedBorder: "border-blue-400",
    },
  },
  {
    number: 13,
    title: "Review & Submit",
    description:
      "Review the information you have provided and submit your network creation request.",
    detailDescription:
      "Review all your selections and configurations before submitting your network creation request. Make sure everything looks correct.",
    whatThisStepDoes: [
      "Review all step configurations",
      "Verify cancer type selection",
      "Check analysis parameters",
      "Confirm contact information",
    ],
    tips: [
      "Double-check all parameters before submitting",
      "You can go back to any step to make changes",
    ],
    validated: false,
    skipped: false,
    visited: false,
    colors: {
      bg: "bg-teal-50",
      border: "border-teal-200",
      hoverBg: "hover:bg-teal-100",
      hoverBorder: "hover:border-teal-300",
      indicatorBg: "bg-teal-100",
      indicatorBorder: "border-teal-400",
      selectedBg: "bg-teal-100",
      selectedBorder: "border-teal-400",
    },
  },
];

// Add dialog state for form submission
const showSubmitDialog = ref(false);
const submissionStatus = ref<"success" | "error" | null>(null);
const errorMessage = ref("");
// Add loading state for form submission
const isSubmitting = ref(false);

// Add the transformFormData function
const transformFormData = (values: CreateNetworkFormType) => {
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

// Update the onSubmit function
const onSubmit = form.handleSubmit(async (values) => {
  try {
    isSubmitting.value = true;

    const transformedData = transformFormData(values);

    const config = useRuntimeConfig();

    const response = await fetch(
      `${config.public.NUXT_PUBLIC_API_HOST}/Create-Network/network-create`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          accept: "*/*",
        },
        body: JSON.stringify(transformedData),
      }
    );

    if (!response.ok) {
      throw new Error(`Request failed with status: ${response.status}`);
    }

    submissionStatus.value = "success";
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

const handleSubmitDialogClose = () => {
  showSubmitDialog.value = false;
  form.resetForm();
  resetSteps();
  currentStep.value = formSteps[0];

  submissionStatus.value = null;
  errorMessage.value = "";
};

const currentStep = ref<FormStep>(formSteps[0]);

const resetSteps = () => {
  for (const step of formSteps) {
    if (step.number === 1) {
      step.visited = true;
    } else {
      step.visited = false;
    }
    step.validated = false;
    step.skipped = false;
  }
};

// Update the nextStep function
const handleNextStep = () => {
  // Mark current step as validated
  const currentStepObj = formSteps.find(
    (step) => step.number === currentStep.value.number
  );
  if (currentStepObj) {
    currentStepObj.validated = true;
    currentStepObj.skipped = false;
  }

  // Update to next step
  if (currentStep.value.number < formSteps.length) {
    const nextStepNumber = currentStep.value.number + 1;
    const nextStep = formSteps.find((step) => step.number === nextStepNumber);
    if (nextStep) {
      nextStep.visited = true;
      // Create a new object reference to ensure reactivity
      currentStep.value = { ...nextStep };
    }
  }
};

const handlePreviousStep = () => {
  // Update to previous step
  if (currentStep.value.number > 1) {
    const prevStepNumber = currentStep.value.number - 1;
    const prevStep = formSteps.find((step) => step.number === prevStepNumber);
    if (prevStep) {
      // Create a new object reference to ensure reactivity
      currentStep.value = { ...prevStep };
    }
  }

  // Remove current step from validatedSteps and skippedSteps
  const currentStepObj = formSteps.find(
    (step) => step.number === currentStep.value.number
  );
  if (currentStepObj) {
    currentStepObj.validated = false;
    currentStepObj.skipped = false;
  }
};

const handleSkipStep = () => {
  // Mark current step as visited and skipped
  const currentStepObj = formSteps.find(
    (step) => step.number === currentStep.value.number
  );
  if (currentStepObj) {
    currentStepObj.visited = true;
    currentStepObj.skipped = true;
  }

  // Update to next step
  if (currentStep.value.number < formSteps.length) {
    const nextStepNumber = currentStep.value.number + 1;
    const nextStep = formSteps.find((step) => step.number === nextStepNumber);
    if (nextStep) {
      nextStep.visited = true;
      // Create a new object reference to ensure reactivity
      currentStep.value = { ...nextStep };
    }
  }
};

const changeCurrentStep = (newStepNumber: number) => {
  // Find the step and mark it as visited first
  const step = formSteps.find((s) => s.number === newStepNumber);
  if (step) {
    step.visited = true;
    // Update current step with a new object reference to ensure reactivity
    currentStep.value = { ...step };
  }
};

watch(
  () => form.values.cancerType,
  async (newValue, oldValue) => {
    form.resetForm();
    form.setFieldValue("cancerType", newValue);

    if (newValue) {
      // Cancel any existing requests first
      cancelDegsRequest();
      cancelBooleanRequest();
      cancelFdaRequest();
      cancelPanelsRequest();

      //DEGs
      //reset degsProject
      form.setFieldValue("geneExpression.degsProject", "");
      //reset degsProjects list
      fetchDegsProjects(newValue);

      //Boolean Modelling
      //reset booleanModellingProject
      form.setFieldValue("booleanModellingProject", "");
      //reset booleanModellingProjects list
      fetchBooleanModellingProjects(newValue);

      //FDA Therapies
      //reset fdaApprovedTherapies
      form.setFieldValue("fdaApprovedTherapies", []);
      //reset therapiesWithDrugs list
      fetchFDATherapiesWithDrugs(newValue);

      //Panels
      //reset panels
      form.setFieldValue("panels", []);
      //reset panels list
      fetchPanels(newValue);
    }
  }
);
</script>

<template>
  <div class="min-h-screen flex flex-col pb-4">
    <div class="flex-1 mt-8 sm:mt-12">
      <div class="container mx-auto h-full flex flex-col p-4 sm:p-6 lg:p-8">
        <h1 class="text-2xl sm:text-3xl font-bold mb-2 sm:mb-4">
          Create Network
        </h1>
        <!-- Flowchart view switch: renders nothing unless NUXT_PUBLIC_ENABLE_FLOW_BUILDER=true -->
        <NetworkFlowViewToggle current="classic" class="mb-4 self-start" />

        <!-- Progress Bar - Spans across both sections -->
        <StepProgressBar
          :current-step="currentStep"
          :total-steps="formSteps.length"
          :form-steps="formSteps"
        />

        <!-- Main Container with Responsive Layout -->
        <div class="flex flex-col xl:grid xl:grid-cols-12 gap-4 flex-1">
          <!-- Vertical Steps List - Only shown on extra large screens -->
          <VerticalStepsList
            :steps="formSteps"
            :current-step="currentStep"
            @step-click="changeCurrentStep"
            class="hidden xl:block xl:col-span-3 h-full overflow-y-auto"
          />

          <!-- Form Container -->
          <div class="xl:col-span-6 flex flex-col flex-1 min-h-0">
            <form
              @submit="onSubmit"
              class="flex flex-col h-full lg:h-[calc(100vh-15rem)]"
            >
              <!-- Form Steps Container -->
              <div class="flex-1 overflow-y-auto" v-auto-animate>
                <CancerTypeStep
                  v-if="currentStep.number === 1"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 1)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <GeneExpressionStep
                  v-if="currentStep.number === 2"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 2)[0]"
                  :degs-projects="degsProjects"
                  :pending="degsPending"
                  :error="degsError"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <MutationalFrequencyStep
                  v-if="currentStep.number === 3"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 3)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <FdaApprovedTherapiesStep
                  v-if="currentStep.number === 4"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 4)[0]"
                  :therapies-with-drugs="therapiesWithDrugs"
                  :pending="fdaPending"
                  :error="fdaError"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <ClinicalTrialsStep
                  v-if="currentStep.number === 5"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 5)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <ExperimentalTherapiesStep
                  v-if="currentStep.number === 6"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 6)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <RepairPathwaysStep
                  v-if="currentStep.number === 7"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 7)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <SignatureGenesStep
                  v-if="currentStep.number === 8"
                  :form="form"
                  :available-panels="availablePanels"
                  :panels-loading="panelsLoading"
                  :panels-error="panelsError"
                  :form-steps="formSteps.filter((step) => step.number === 8)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <NodeEnrichmentStep
                  v-if="currentStep.number === 9"
                  :form="form"
                  :form-steps="formSteps.filter((step) => step.number === 9)[0]"
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <EdgeConnectivityStep
                  v-if="currentStep.number === 10"
                  :form="form"
                  :form-steps="
                    formSteps.filter((step) => step.number === 10)[0]
                  "
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <BooleanModellingStep
                  v-if="currentStep.number === 11"
                  :form="form"
                  :boolean-modelling-project="booleanModellingProjects"
                  :projects-pending="booleanPending"
                  :projects-error="booleanError"
                  :form-steps="
                    formSteps.filter((step) => step.number === 11)[0]
                  "
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <ContactInformationStep
                  v-if="currentStep.number === 12"
                  :form="form"
                  :form-steps="
                    formSteps.filter((step) => step.number === 12)[0]
                  "
                  @prev="handlePreviousStep"
                  @next="handleNextStep"
                  @skip="handleSkipStep"
                />
                <ReviewStep
                  v-if="currentStep.number === 13"
                  :form-values="form.values"
                  :is-submitting="isSubmitting"
                  :steps="formSteps"
                  :form-steps="
                    formSteps.filter((step) => step.number === 13)[0]
                  "
                  @prev="handlePreviousStep"
                />
              </div>
            </form>
          </div>

          <!-- Step Information Panel - Only shown on extra large screens -->
          <div
            class="hidden xl:block xl:col-span-3 h-[calc(100vh-15rem)] overflow-y-auto"
          >
            <StepInformationPanel
              :current-step="currentStep"
              :step-colors="currentStep.colors"
            />
          </div>

          <!-- Mobile/Tablet Step Information - Collapsible card on smaller screens -->
          <div class="xl:hidden">
            <details class="bg-white border border-gray-200 rounded-lg">
              <summary
                class="px-4 py-3 bg-gray-50 rounded-t-lg cursor-pointer hover:bg-gray-100 font-medium text-gray-900"
              >
                Step Information
              </summary>
              <div class="p-4">
                <StepInformationPanel
                  :current-step="currentStep"
                  :step-colors="currentStep.colors"
                />
              </div>
            </details>
          </div>
        </div>
      </div>
    </div>

    <!-- Add Dialog component at the end of the template -->
    <Dialog
      :open="showSubmitDialog"
      @update:open="showSubmitDialog = false"
      @close="handleSubmitDialogClose"
    >
      <DialogContent
        @interact-outside="handleSubmitDialogClose"
        class="max-w-md mx-4 sm:max-w-lg sm:mx-auto"
      >
        <DialogHeader>
          <DialogTitle class="text-lg sm:text-xl">
            {{
              submissionStatus === "success"
                ? "Request Submitted Successfully"
                : "Submission Error"
            }}
          </DialogTitle>
          <DialogDescription class="pt-4 space-y-2 text-sm sm:text-base">
            <template v-if="submissionStatus === 'success'">
              <p>Thank you for submitting your network generation request.</p>
              <p>
                We will send updates and results to your email address: <br />
                <span class="font-medium break-all">{{
                  form.values.userEmail
                }}</span>
              </p>
              <p>
                You can close this window and we'll notify you once your network
                is ready.
              </p>
            </template>
            <template v-else>
              <p class="text-red-500">
                There was an error submitting your request:
              </p>
              <p class="font-medium break-words">{{ errorMessage }}</p>
              <p class="mt-4">
                Please try again or contact support if the problem persists.
              </p>
            </template>
          </DialogDescription>
        </DialogHeader>
        <div
          class="mt-4 flex flex-col sm:flex-row gap-2 sm:gap-0 sm:justify-end"
        >
          <button
            @click="handleSubmitDialogClose"
            class="w-full sm:w-auto px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-500"
          >
            Close
          </button>
          <button
            v-if="submissionStatus === 'error'"
            @click="() => onSubmit()"
            class="w-full sm:w-auto sm:ml-3 px-4 py-2 text-sm font-medium text-white bg-primary rounded-md hover:bg-primary/90 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary"
            :disabled="isSubmitting"
          >
            {{ isSubmitting ? "Retrying..." : "Retry Submission" }}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  </div>
</template>
