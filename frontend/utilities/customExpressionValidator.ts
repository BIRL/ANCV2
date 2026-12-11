import {
  CONDITION_ALIASES,
  MIN_SAMPLES_PER_CONDITION,
  BOOLEAN_MIN_TUMOR_SAMPLES_BLOCK,
  BOOLEAN_MIN_TUMOR_SAMPLES_WARN,
} from "@/constants/customExpressionData";

/**
 * Browser-side checks for an uploaded counts matrix + metadata table.
 * The backend must repeat these checks; this only gives users fast feedback
 * before a long pipeline run fails halfway through.
 */

export type GeneIdType = "ensembl" | "symbol" | "mixed";

export interface CustomDataReport {
  ok: boolean; // no errors (warnings allowed)
  errors: string[];
  warnings: string[];
  summary: {
    genes: number;
    samples: number;
    tumorSamples: number;
    normalSamples: number;
    geneIdType: GeneIdType;
    ensemblWithVersion: number;
  } | null;
  /** True when there are enough tumour samples to run Boolean modelling. */
  booleanAllowed: boolean;
}

// Same rules as custom_data.py: ENSEMBL_RE = ^ENSG\d+ and VERSION_RE = \.\d+$
const ENSEMBL_RE = /^ENSG\d+/i;
const VERSION_RE = /\.\d+$/;
const MAX_LISTED = 5;

const detectDelimiter = (headerLine: string) =>
  headerLine.split("\t").length > headerLine.split(",").length ? "\t" : ",";

const splitLine = (line: string, delimiter: string) =>
  line.split(delimiter).map((cell) => cell.trim().replace(/^"(.*)"$/, "$1"));

const nonEmptyLines = (text: string) =>
  text.replace(/^﻿/, "").split(/\r?\n/).filter((l) => l.trim() !== "");

const listSome = (items: string[]) =>
  items.slice(0, MAX_LISTED).join(", ") +
  (items.length > MAX_LISTED ? ` and ${items.length - MAX_LISTED} more` : "");

export function validateCustomExpressionData(
  countsText: string,
  metadataText: string
): CustomDataReport {
  const errors: string[] = [];
  const warnings: string[] = [];
  const fail = (): CustomDataReport => ({
    ok: false,
    errors,
    warnings,
    summary: null,
    booleanAllowed: false,
  });

  // ---------- Metadata ----------
  const metaLines = nonEmptyLines(metadataText);
  if (metaLines.length < 2) {
    errors.push("The metadata file is empty or has only a header row.");
    return fail();
  }
  const metaDelim = detectDelimiter(metaLines[0]);
  const metaHeader = splitLine(metaLines[0], metaDelim).map((h) => h.toLowerCase());
  const sampleCol = metaHeader.indexOf("sample_id");
  const conditionCol = metaHeader.indexOf("condition");
  if (sampleCol === -1 || conditionCol === -1) {
    errors.push(
      'The metadata file needs the columns "sample_id" and "condition". Use the metadata template.'
    );
    return fail();
  }

  const conditionBySample = new Map<string, "tumor" | "normal">();
  const allMetaSamples = new Set<string>(); // includes rows with a bad condition
  const badConditions = new Set<string>();
  const duplicateMetaSamples: string[] = [];
  for (const line of metaLines.slice(1)) {
    const cells = splitLine(line, metaDelim);
    const sample = cells[sampleCol] ?? "";
    const rawCondition = (cells[conditionCol] ?? "").toLowerCase();
    if (!sample) continue;
    if (allMetaSamples.has(sample)) duplicateMetaSamples.push(sample);
    allMetaSamples.add(sample);
    const condition = CONDITION_ALIASES[rawCondition];
    if (!condition) {
      badConditions.add(cells[conditionCol] || "(empty)");
      continue;
    }
    conditionBySample.set(sample, condition);
  }
  if (badConditions.size > 0) {
    errors.push(
      `Condition must be "tumor" or "normal". Found: ${listSome([...badConditions])}.`
    );
  }
  if (duplicateMetaSamples.length > 0) {
    errors.push(`Sample IDs appear twice in the metadata: ${listSome(duplicateMetaSamples)}.`);
  }

  // ---------- Counts ----------
  const countLines = nonEmptyLines(countsText);
  if (countLines.length < 2) {
    errors.push("The counts file is empty or has only a header row.");
    return fail();
  }
  const countDelim = detectDelimiter(countLines[0]);
  const countHeader = splitLine(countLines[0], countDelim);
  const countSamples = countHeader.slice(1);
  if (countSamples.length === 0) {
    errors.push("The counts file has no sample columns.");
    return fail();
  }

  const dupCountSamples = countSamples.filter((s, i) => countSamples.indexOf(s) !== i);
  if (dupCountSamples.length > 0) {
    errors.push(`Sample columns appear twice in the counts file: ${listSome(dupCountSamples)}.`);
  }

  // Samples must match exactly between the two files.
  const missingInMeta = countSamples.filter((s) => !allMetaSamples.has(s));
  const metaSamples = [...allMetaSamples];
  const missingInCounts = metaSamples.filter((s) => !countSamples.includes(s));
  if (missingInMeta.length > 0) {
    errors.push(`These count columns have no row in the metadata: ${listSome(missingInMeta)}.`);
  }
  if (missingInCounts.length > 0) {
    errors.push(`These metadata samples have no column in the counts file: ${listSome(missingInCounts)}.`);
  }

  let ensemblCount = 0;
  let ensemblWithVersion = 0;
  let symbolCount = 0;
  const seenGenes = new Set<string>();
  const duplicateGenes: string[] = [];
  let badRows = 0;
  let negativeValues = 0;
  let nonIntegerValues = 0;
  let nonNumericValues = 0;
  const sampleTotals = new Array(countSamples.length).fill(0);

  for (const line of countLines.slice(1)) {
    const cells = splitLine(line, countDelim);
    if (cells.length !== countHeader.length) {
      badRows++;
      continue;
    }
    const rawId = cells[0];
    // The backend drops empty IDs and STAR summary rows such as N_unmapped.
    if (rawId === "" || rawId.startsWith("N_")) continue;
    if (ENSEMBL_RE.test(rawId)) {
      ensemblCount++;
      if (rawId.includes(".")) ensemblWithVersion++;
    } else {
      symbolCount++;
    }
    // Compare genes without Ensembl version numbers.
    const geneKey = ENSEMBL_RE.test(rawId) ? rawId.replace(VERSION_RE, "").toUpperCase() : rawId;
    if (seenGenes.has(geneKey)) duplicateGenes.push(rawId);
    seenGenes.add(geneKey);

    for (let i = 1; i < cells.length; i++) {
      const value = Number(cells[i]);
      if (cells[i] === "" || Number.isNaN(value)) {
        nonNumericValues++;
        continue;
      }
      if (value < 0) negativeValues++;
      if (!Number.isInteger(value)) nonIntegerValues++;
      sampleTotals[i - 1] += value;
    }
  }

  const genes = seenGenes.size;
  if (badRows > 0) {
    errors.push(`${badRows} row(s) in the counts file have a different number of columns than the header.`);
  }
  if (nonNumericValues > 0) {
    errors.push(`${nonNumericValues} count value(s) are empty or not numbers.`);
  }
  if (negativeValues > 0) {
    errors.push(`${negativeValues} count value(s) are negative. Raw counts cannot be negative.`);
  }
  if (nonIntegerValues > 0) {
    errors.push(
      `${nonIntegerValues} count value(s) are not whole numbers. DESeq2 needs raw integer counts, not TPM, FPKM or log values.`
    );
  }
  if (duplicateGenes.length > 0) {
    warnings.push(
      `${duplicateGenes.length} gene(s) appear more than once (after removing Ensembl versions), e.g. ${listSome(duplicateGenes)}. Their counts will be added together.`
    );
  }
  const emptySamples = countSamples.filter((_, i) => sampleTotals[i] === 0);
  if (emptySamples.length > 0) {
    errors.push(`These samples have zero counts for every gene: ${listSome(emptySamples)}.`);
  }

  // Same thresholds as custom_data.py: more than 90% Ensembl IDs counts as
  // Ensembl, fewer than 10% as symbols, anything in between is rejected.
  const ensemblShare = ensemblCount / Math.max(1, ensemblCount + symbolCount);
  const geneIdType: GeneIdType =
    ensemblShare > 0.9 ? "ensembl" : ensemblShare < 0.1 ? "symbol" : "mixed";
  if (geneIdType === "mixed") {
    errors.push(
      `The gene_id column mixes Ensembl IDs (${ensemblCount}) and gene symbols (${symbolCount}). Use one kind for all rows.`
    );
  }
  if (genes < 1000) {
    warnings.push(
      `Only ${genes} genes found. A full RNA-seq count matrix usually has 20,000 or more. Make sure you uploaded all genes, not a pre-filtered list.`
    );
  }

  // ---------- Sample sizes ----------
  const inBoth = countSamples.filter((s) => conditionBySample.has(s));
  const tumorSamples = inBoth.filter((s) => conditionBySample.get(s) === "tumor").length;
  const normalSamples = inBoth.filter((s) => conditionBySample.get(s) === "normal").length;

  if (tumorSamples < MIN_SAMPLES_PER_CONDITION || normalSamples < MIN_SAMPLES_PER_CONDITION) {
    errors.push(
      `DESeq2 needs at least ${MIN_SAMPLES_PER_CONDITION} tumor and ${MIN_SAMPLES_PER_CONDITION} normal samples. Found ${tumorSamples} tumor and ${normalSamples} normal.`
    );
  }

  // Boolean modelling is a required step, so too few tumor samples makes the
  // whole upload unusable, not just the Boolean step.
  const booleanAllowed = tumorSamples >= BOOLEAN_MIN_TUMOR_SAMPLES_BLOCK;
  if (!booleanAllowed) {
    errors.push(
      `Boolean modelling is a required step and needs at least ${BOOLEAN_MIN_TUMOR_SAMPLES_BLOCK} tumor samples. This data has ${tumorSamples}.`
    );
  } else if (tumorSamples < BOOLEAN_MIN_TUMOR_SAMPLES_WARN) {
    warnings.push(
      `Boolean rules learned from ${tumorSamples} tumor samples may be unreliable. ${BOOLEAN_MIN_TUMOR_SAMPLES_WARN} or more is recommended.`
    );
  }

  return {
    ok: errors.length === 0,
    errors,
    warnings,
    summary: {
      genes,
      samples: countSamples.length,
      tumorSamples,
      normalSamples,
      geneIdType,
      ensemblWithVersion,
    },
    booleanAllowed: errors.length === 0 && booleanAllowed,
  };
}
