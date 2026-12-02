import type { FormStep } from "@/types/stepTypes";

// Step metadata for the Create Network form.
// Copied verbatim from pages/createNetwork.vue so the flow view can reuse it
// without touching the classic page. If you edit step text, edit both places
// (or switch the classic page to import from here).
const baseFormSteps: FormStep[] = [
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

// Each page gets its own copy, because steps carry mutable UI state
// (visited / validated / skipped).
export const createFormSteps = (): FormStep[] =>
  JSON.parse(JSON.stringify(baseFormSteps));
