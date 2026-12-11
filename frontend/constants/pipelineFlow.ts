import type { CreateNetworkFormType } from "@/schemas/createNetworkForm";

/**
 * Pipeline schema for the flowchart ("flow") view of Create Network.
 *
 * This is the single place that says how the steps relate:
 *  - which steps can be switched off (skippable),
 *  - which form values mean a step is "on",
 *  - which values switch it off again (mirrors each step component's handleSkip),
 *  - where the step sits on the canvas.
 *
 * Step numbers match the existing FormStep numbers and step components,
 * so the flow view reuses the classic form's components and payload unchanged.
 */

export type PipelineStepKind =
  | "input" // where the data comes from
  | "source" // node sources (steps 2-8), merged into one node set
  | "refine" // optional refinement of the node set (enrichment)
  | "core" // always runs
  | "finish"; // contact + review

export interface PipelineStepDef {
  number: number;
  kind: PipelineStepKind;
  /** Short label for the canvas (the full title comes from FormStep). */
  shortTitle: string;
  skippable: boolean;
  /** True when the form values say this step will run. */
  isOn: (values: CreateNetworkFormType) => boolean;
  /** Form values that switch the step off. Copied from each step's handleSkip. */
  offValues?: Record<string, unknown>;
  /** Canvas position. Source steps are positioned inside the source group. */
  position: { x: number; y: number };
}

export const SOURCE_GROUP_ID = "node-sources";
export const SOURCE_GROUP_POSITION = { x: 290, y: 0 };
export const SOURCE_GROUP_SIZE = { width: 290, height: 650 };

const sourceY = (index: number) => 56 + index * 82;

export const PIPELINE_STEPS: PipelineStepDef[] = [
  {
    number: 1,
    kind: "input",
    shortTitle: "Cancer type",
    skippable: false,
    isOn: (v) => !!v.cancerType,
    position: { x: 0, y: 283 },
  },
  {
    number: 2,
    kind: "source",
    shortTitle: "Differential expression (DEGs)",
    skippable: true,
    isOn: (v) => !!v.geneExpression?.enabled && !!v.geneExpression?.degsProject,
    offValues: {
      "geneExpression.enabled": false,
      "geneExpression.degsProject": "",
      "geneExpression.minLog2FoldChange": -2.5,
      "geneExpression.maxLog2FoldChange": 2.5,
      "geneExpression.pValue": 0.05,
      "geneExpression.downloadDEGsFiles": true,
    },
    position: { x: 20, y: sourceY(0) },
  },
  {
    number: 3,
    kind: "source",
    shortTitle: "Mutational frequency",
    skippable: true,
    isOn: (v) => !!v.getFrequentlyMutatedNodes,
    offValues: {
      getFrequentlyMutatedNodes: false,
      downloadFrequentlyMutatedNodesFiles: false,
    },
    position: { x: 20, y: sourceY(1) },
  },
  {
    number: 4,
    kind: "source",
    shortTitle: "FDA-approved therapies",
    skippable: true,
    isOn: (v) => (v.fdaApprovedTherapies?.length ?? 0) > 0,
    offValues: {
      fdaApprovedTherapies: [],
      downloadFdaApprovedTherapiesFiles: false,
    },
    position: { x: 20, y: sourceY(2) },
  },
  {
    number: 5,
    kind: "source",
    shortTitle: "Clinical trials",
    skippable: true,
    isOn: (v) => (v.clinicalTrialPhases?.length ?? 0) > 0,
    offValues: {
      clinicalTrialPhases: [],
      downloadClinicalTrialsFiles: false,
    },
    position: { x: 20, y: sourceY(3) },
  },
  {
    number: 6,
    kind: "source",
    shortTitle: "Experimental therapies",
    skippable: true,
    isOn: (v) => !!v.expTherapies,
    offValues: {
      expTherapies: false,
      expTherapiesZScore: -2.5,
      downloadExpTherapiesFiles: true,
    },
    position: { x: 20, y: sourceY(4) },
  },
  {
    number: 7,
    kind: "source",
    shortTitle: "Repair pathways",
    skippable: true,
    isOn: (v) => (v.repairPathways?.length ?? 0) > 0,
    offValues: {
      repairPathways: [],
      downloadRepairPathwaysFiles: false,
    },
    position: { x: 20, y: sourceY(5) },
  },
  {
    number: 8,
    kind: "source",
    shortTitle: "Signature genes",
    skippable: true,
    isOn: (v) =>
      (v.signatureGenes?.length ?? 0) > 0 || (v.panels?.length ?? 0) > 0,
    offValues: {
      signatureGenes: [],
      panelsEnabled: false,
      panels: [],
      downloadSignatureGenesFiles: true,
    },
    position: { x: 20, y: sourceY(6) },
  },
  {
    number: 9,
    kind: "refine",
    shortTitle: "Node enrichment",
    skippable: true,
    isOn: (v) =>
      !!v.nodeEnrichment &&
      !!v.enrichmentLibraries &&
      (v.enrichmentLibraryFiles?.length ?? 0) > 0 &&
      (v.nodeSetsToBeEnriched?.length ?? 0) > 0,
    offValues: {
      nodeEnrichment: false,
      enrichmentLibraries: null,
      enrichmentLibraryFiles: [],
      minGeneSetSize: 5,
      maxGeneSetSize: 500,
      nodeSetsToBeEnriched: [],
    },
    position: { x: 650, y: 100 },
  },
  {
    number: 10,
    kind: "core",
    shortTitle: "Edge connectivity",
    skippable: false,
    isOn: (v) => !!v.edgeConnectivity,
    position: { x: 920, y: 283 },
  },
  {
    number: 11,
    kind: "core",
    shortTitle: "Boolean modelling",
    skippable: false,
    isOn: (v) =>
      !!v.booleanModelling &&
      !!v.booleanModellingProject &&
      !!v.booleanModellingMethod,
    position: { x: 1170, y: 283 },
  },
  {
    number: 12,
    kind: "finish",
    shortTitle: "Contact information",
    skippable: false,
    isOn: (v) => !!v.userEmail,
    position: { x: 1420, y: 283 },
  },
  {
    number: 13,
    kind: "finish",
    shortTitle: "Review & submit",
    skippable: false,
    isOn: () => false,
    position: { x: 1670, y: 283 },
  },
];

export const SOURCE_STEPS = PIPELINE_STEPS.filter((s) => s.kind === "source");

export const getPipelineStep = (number: number) =>
  PIPELINE_STEPS.find((s) => s.number === number);

/** Number of node sources (steps 2-8) that are switched on. */
export const countActiveSources = (values: CreateNetworkFormType) =>
  SOURCE_STEPS.filter((s) => s.isOn(values)).length;

/**
 * Everything that must be true before the request can be submitted.
 * The classic form only checks the node-source rule inside the Node
 * Enrichment step, so it can be bypassed by skipping enrichment.
 * The flow view checks it here, for every path.
 */
export const getSubmitBlockers = (values: CreateNetworkFormType): string[] => {
  const blockers: string[] = [];
  if (!values.cancerType) blockers.push("Select a cancer type.");
  if (countActiveSources(values) === 0)
    blockers.push("Turn on at least one node source (steps 2-8).");
  if (!values.edgeConnectivity) blockers.push("Edge connectivity must be on.");
  if (!getPipelineStep(11)?.isOn(values))
    blockers.push("Configure Boolean modelling (step 11).");
  if (!values.userEmail) blockers.push("Add a contact email (step 12).");
  return blockers;
};
