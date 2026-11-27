"""
Over-Representation Analysis (ORA) Pipeline
===========================================

This module performs enrichment analysis using a user-defined list of genes 
against pathway libraries (e.g., MSigDB, Enrichr). The workflow is as follows:

1. **Load Gene Libraries** from Supabase (TXT/GMT format).
2. **Extract Gene Sets**: Parse user-provided input to classify genes into categories
   (e.g., upregulated, downregulated, tumor suppressors).
3. **Read Background Set**: Load protein-coding genes to define the universe.
4. **ORA Execution**:
   - Compute overlap between input genes and pathway gene sets.
   - Filter pathways based on the number of **overlapping genes** (not full pathway size):
       * Only retain pathways where the overlap count falls within [`minGSSize`, `maxGSSize`].
   - Run hypergeometric tests for statistical significance.
   - Adjust p-values via `fdr_bh` or other methods.
   - Annotate results with enrichment metrics like RichFactor, Fold Enrichment, z-score, etc.
   - Filter results to remove irrelevant species (e.g., mouse, rat).
5. **Output Structured Results**:
   - Detailed enrichment table
   - Pathway-to-gene maps
   - Node summaries for visualization.

This code supports modular usage, Supabase integration, and is intended for gene
set enrichment on biological networks, omics data, or other gene collections.

The coding approach matches the clusterprofiler package.

"""

from fastapi import HTTPException
from typing import Dict, List, Set, Tuple, Optional, Any, Union
import pandas as pd
import numpy as np
from scipy.stats import hypergeom
from statsmodels.stats.multitest import multipletests
import os
from STEP_05_nodes_enrichment.services.enums import EnrichrFiles, Enrichment_Library_Types_Enum, MSigDBFiles
from file_paths_enum import file_paths, SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
import requests
from io import StringIO
import logging

from utilities.custom_exceptions import NotFoundException
from utilities.pipeline_telemetry import log_progress, pipeline_active, substep_timer

logger = logging.getLogger(__name__)

def build_annotations(library_url: str) -> Dict[str, Any]:
    """
    Build gene set annotations from a library file URL.
    
    Args:
        library_url: URL to the GMT or TXT library file
        
    Returns:
        Dictionary containing:
            - PATHID2EXTID: Mapping of pathway IDs to gene symbols
            - EXTID2PATHID: Mapping of gene symbols to pathway IDs
            - PATHID2NAME: Pathway names (currently unused)
    """
    try:
        # Download the file content from URL
        response = requests.get(library_url)
        response.raise_for_status()  # Raise an exception for bad status codes
        
        # Read the content into a StringIO object
        file_content = StringIO(response.text)
        
        annotations = {}
        PATHID2EXTID = {}
        EXTID2PATHID = {}

        # Process the file content line-by-line
        for line in file_content:
            try:
                # Strip any leading/trailing whitespace and split the line into fields using tab as delimiter
                fields = line.strip().split('\t')
                

                # Skip empty lines (safety check)
                if not fields:
                    continue

                # Extract the first column as the pathway ID
                pathway_id = fields[0]

                # Initialize a list to collect gene names for this pathway
                gene_names = []

                # Iterate over fields starting from the third column onward
                for gene in fields[2:]:
                    # If the field is empty, stop processing further fields in this line
                    if not gene:
                        break

                    # Split the cell value by comma and take the first part as gene name
                    # This ensures we ignore fold changes or scores after the comma
                    gene_name = gene.split(',')[0].strip()

                    # If the gene name exists (non-empty), add it to the list
                    if gene_name:
                        gene_names.append(gene_name)

                # After processing the line, store the list of gene names against the pathway ID
                annotations[pathway_id] = gene_names

            except Exception as line_error:
                # If any error occurs while processing a line, log and continue to next line
                logger.error(f"Error processing line in annotations: {line_error}")
                continue

        # Now you can use the `annotations` dictionary for your pathway annotation maps

        total_rows = len(annotations)  # Total number of rows in the file
        processed_count = 0  # Initialize processed row counter

        # Process each line
        for pathway_id, gene_symbols in annotations.items():
            try:
                if len(gene_symbols) >= 1:  # Ensure at least one gene is present
                    PATHID2EXTID[pathway_id] = gene_symbols
                    for gene in gene_symbols:
                        EXTID2PATHID.setdefault(gene, []).append(pathway_id)
                    processed_count += 1  # Increment the processed row counter
            except Exception as pathway_error:
                logger.error(f"Error processing pathway {pathway_id}: {pathway_error}")
                continue

        # Debugging statement to show processed rows
        logger.info(f"Processed {processed_count} out of {total_rows} rows.")

        annotations['PATHID2EXTID'] = PATHID2EXTID
        annotations['EXTID2PATHID'] = EXTID2PATHID
        annotations['PATHID2NAME'] = None

        logger.info(f"Successfully built annotations from {library_url}")
        logger.info(f"Number of pathways: {len(PATHID2EXTID)}")
        logger.info(f"Number of genes: {len(EXTID2PATHID)}")

        logger.info("Columns in DataFrame:", list(annotations.keys()))

        return annotations

    except requests.RequestException as e:
        logger.error(f"Error downloading file from {library_url}: {str(e)}")
        return {}
    except Exception as e:
        logger.error(f"Error building annotations from {library_url}: {str(e)}")
        return {}


def extract_gene_sets(nodes_to_enrich_df):
    try:
        # Map column names to standardized names
        column_mappings = {
            "gene": ["Node List", "Node_List", "Gene Name"],
            "source": ["Source", "Node Source"]
        }
        
        gene_column = next((col for col in nodes_to_enrich_df.columns 
                            if col in column_mappings["gene"]), None)
        source_column = next((col for col in nodes_to_enrich_df.columns 
                              if col in column_mappings["source"]), None)

        if not all([gene_column, source_column]):
            missing = []
            if not gene_column:
                missing.append("gene")
            if not source_column:
                missing.append("source")
            return None, f"Missing required columns: {', '.join(missing)}"

        # Initialize gene sets
        upregulated_genes = set()
        downregulated_genes = set()
        frequently_mutated_genes = set()
        tumor_suppressor_genes = set()
        oncogenes = set()
        driver_genes = set()
        general_genes = set()

        for _, row in nodes_to_enrich_df.iterrows():
            try:
                gene_name = row[gene_column]
                source = str(row[source_column]).lower()

                if pd.isna(gene_name) or pd.isna(source):
                    continue

                matched = False

                # Guarded DEGs block (mutually exclusive within a row)
                if "degs" in source:
                    if "upregulated" in source:
                        upregulated_genes.add(gene_name)
                        matched = True
                    elif "downregulated" in source:
                        downregulated_genes.add(gene_name)
                        matched = True

                # Independent checks for other sets
                if "mutational frequency" in source.replace("_", " "):
                    frequently_mutated_genes.add(gene_name)
                    matched = True
                if "tumor suppressor" in source.replace("_", " "):
                    tumor_suppressor_genes.add(gene_name)
                    matched = True
                if "oncogene" in source.replace("_", " "):
                    oncogenes.add(gene_name)
                    matched = True
                if "driver" in source.replace("_", " "):
                    driver_genes.add(gene_name)
                    matched = True

                # General category fallback
                if not matched:
                    general_genes.add(gene_name)

            except Exception as e:
                logger.error(f"Error processing row: {e}")
                continue

        # Log final counts
        logger.info(f"Upregulated genes: {len(upregulated_genes)}")
        logger.info(f"Downregulated genes: {len(downregulated_genes)}")
        logger.info(f"Frequently mutated genes: {len(frequently_mutated_genes)}")
        logger.info(f"Tumor suppressor genes: {len(tumor_suppressor_genes)}")
        logger.info(f"Oncogenes: {len(oncogenes)}")
        logger.info(f"Driver genes: {len(driver_genes)}")
        logger.info(f"General genes: {len(general_genes)}")

        # Return all gene sets
        gene_sets = {
            "upregulated": upregulated_genes,
            "downregulated": downregulated_genes,
            "frequently_mutated": frequently_mutated_genes,
            "tumor_suppressor": tumor_suppressor_genes,
            "oncogene": oncogenes,
            "driver": driver_genes,
            "general": general_genes
        }

        return gene_sets, "Success"
    except Exception as e:
        logger.error(f"Error extracting gene sets: {e}")
        return None, f"Error extracting gene sets: {e}"



# Function to read the background gene set
def read_background_gene_set(): 
    """Read the background gene set from Supabase storage."""
    try:
        # Get base paths
        bucket_name = SUPABASE_FOLDER_PATHS.FILES_BUCKET.value
        enrichment_folder = SUPABASE_FOLDER_PATHS.ENRICHMENT_LIBRARY_FILES.value
        background_file_name = "protein_coding_genes.csv"

        # List files in the enrichment folder to find the background file
        background_files = supabase_storage.search_file_in_dir(
            bucket_name,
            enrichment_folder,
            "protein_coding_genes.csv"
        )

        if not background_files:
            raise HTTPException(
                status_code=404, 
                detail="No CSV files found in enrichment folder"
            )

        # Find the background file
        background_file = next(
            (f for f in background_files if f['name'] == background_file_name),
            None
        )

        if not background_file:
            raise HTTPException(
                status_code=404,
                detail=f"Background gene set file '{background_file_name}' not found"
            )

        # Construct the file path and get URL
        file_path = f"{enrichment_folder}/{background_file_name}"
        file_url = supabase_storage.get_public_url_for_file(
            bucket_name,
            file_path
        )

        # Read the file
        df = pd.read_csv(file_url, storage_options={'User-Agent': 'Mozilla/5.0'})
        background_genes = df["Gene Name"].tolist()
        
        logger.info(f"Loaded background gene set with {len(background_genes)} genes.")
        return background_genes

    except Exception as e:
        logger.error(f"Error reading background gene set: {e}")
        return []

def ora_analysis_formula(
    gene_list: Set[str], 
    annotations: Dict[str, Any], 
    minGSSize: int,  # Minimum overlap size
    maxGSSize: int,  # Maximum overlap size
    background_genes: List[str],
    p_adjust_method: str = 'fdr_bh'
) -> pd.DataFrame:
    """
    Perform Over-Representation Analysis (ORA) following standard methodology.
    
    Args:
        gene_list: Set of genes to analyze
        annotations: Gene set annotations dictionary
        minGSSize: Minimum number of input genes that must overlap with pathway
        maxGSSize: Maximum number of input genes that can overlap with pathway
        background_genes: List of background genes
        p_adjust_method: Method for multiple testing correction
            ('fdr_bh', 'bonferroni', etc.)
    
    Returns:
        DataFrame with columns:
        - PathwayID: Identifier of the pathway
        - GeneCount: Number of input genes in pathway
        - PathwaySize: Total genes in pathway
        - GeneRatio: Ratio of input genes in pathway
        - BgRatio: Ratio of background genes in pathway
        - OddsRatio: Odds ratio of enrichment
        - FoldEnrichment: Fold enrichment
        - log2FoldChange: Log2 fold change
        - pvalue: Unadjusted p-value
        - p.adjust: Adjusted p-value
        - zScore: Standardized enrichment score
        - ExpectedCount: Expected number of genes
        - OverlapPercentage: Percentage of pathway covered
        - GeneList: Overlapping genes
    """
    try:
        # Validate inputs
        if not gene_list or not annotations or not background_genes:
            logger.error("Missing required inputs for ORA analysis")
            return pd.DataFrame()

        # Map genes to pathways
        qExtID2TermID = {gene: annotations['EXTID2PATHID'].get(gene, []) 
                        for gene in gene_list}
        
        # Get all pathway IDs for the input genes
        qTermID = [term for terms in qExtID2TermID.values() for term in terms]
        logger.info(f"Number of mapped pathways (qTermID): {len(qTermID)}")

        # Get overlaps for each pathway
        termID2ExtID = {term: list(set(annotations['PATHID2EXTID'].get(term, [])).intersection(gene_list)) 
                       for term in set(qTermID)}
        
        # Filter based on overlap size (this is the key change)
        termID2ExtID = {k: v for k, v in termID2ExtID.items() 
                       if minGSSize <= len(v) <= maxGSSize}
        
        logger.info(f"Number of pathways after overlap size filtering: {len(termID2ExtID)}")

        if not termID2ExtID:
            logger.info("No valid gene sets found. Returning empty DataFrame.")
            return pd.DataFrame()

        # Calculate statistics only for pathways that pass overlap filter
        N = len(background_genes)
        n = len(gene_list)
        
        k = np.array([len(v) for v in termID2ExtID.values()])  # overlap sizes
        M = np.array([len(set(annotations['PATHID2EXTID'][term]).intersection(background_genes)) 
                     for term in termID2ExtID])  # total pathway sizes

        # Add odds ratio calculation
        odds_ratio = np.where(k * (N - M) > 0,
                            (k * (N - M)) / (M * (n - k)),
                            np.inf)

        # Compute p-values using hypergeometric test
        pvalues = [hypergeom.sf(k[i] - 1, N, M[i], n) for i in range(len(k))]
        p_adjusted = multipletests(pvalues, method='fdr_bh')[1]

        # Compute enrichment metrics
        GeneRatio = [f"{k[i]}/{n}" for i in range(len(k))]
        BgRatio = [f"{M[i]}/{N}" for i in range(len(M))]
        RichFactor = k / M
        FoldEnrichment = (k / M) * (N / n)

        # Compute z-scores
        mu = M * n / N
        sigma = np.sqrt(mu * (N - n) * (N - M) / (N * (N - 1)))
        zScore = (k - mu) / sigma

        # Create results DataFrame with all metrics
        results = pd.DataFrame({
            'PathwayID': list(termID2ExtID.keys()),
            'GeneCount': k,  # Number of input genes in pathway
            'PathwaySize': M,  # Total genes in pathway
            'BackgroundSize': N,
            'GeneRatio': GeneRatio,
            'BgRatio': BgRatio,
            'OddsRatio': odds_ratio,
            'RichFactor': RichFactor,
            'FoldEnrichment': FoldEnrichment,
            'zScore': zScore,
            'pvalue': pvalues,
            'p.adjust': p_adjusted,
            'GeneList': ["/".join(termID2ExtID[term]) for term in termID2ExtID]
        })

        # Filter results by adjusted p-value
        results = results[results['p.adjust'] <= 0.05]

        # Filter out mouse/rat pathways
        before_filtering = len(results)
        results = results[~results['PathwayID'].str.contains('mouse|rat|Mus musculus|Rattus norvegicus', case=False, na=False)]
        after_filtering = len(results)
        logger.info(f"Results removed due to mouse/rat filtering: {before_filtering - after_filtering}")

        logger.info(f"Final number of enriched pathways: {len(results)}")

        # Add percentage overlap
        results['OverlapPercentage'] = (results['GeneCount'] / results['PathwaySize'] * 100).round(2)

        return results

    except Exception as e:
        logger.error(f"Error in ORA analysis: {str(e)}")
        return pd.DataFrame()


def get_library_urls(library_type: Enrichment_Library_Types_Enum, library_files: Union[str, List[str]]) -> List[str]:
    """
    Get validated URLs for library files from Supabase storage.
    
    Args:
        library_type: Type of library (MSigDB or Enrichr)
        library_files: Either a comma-separated string or list of library files
        
    Returns:
        List of validated file URLs from Supabase
    """
    try:
        # Process input files
        if isinstance(library_files, str):
            input_library_file_list = [f.strip() for f in library_files.split(',') if f.strip()]
        elif isinstance(library_files, list):
            input_library_file_list = [f.strip() for f in library_files]

        if not input_library_file_list:
            raise HTTPException(status_code=400, detail="No valid library files provided")

        # Get base paths and bucket name
        bucket_name = SUPABASE_FOLDER_PATHS.FILES_BUCKET.value
        base_folder = SUPABASE_FOLDER_PATHS.ENRICHMENT_LIBRARY_FILES.value

        # Set up library-specific paths and extensions
        if library_type == Enrichment_Library_Types_Enum.MSigDB:
            library_folder = f"{base_folder}/gene_set_libraries_MSigDB"
            file_extension = ".gmt"
        elif library_type == Enrichment_Library_Types_Enum.Enrichr:
            library_folder = f"{base_folder}/gene_set_libraries_Enrichr"
            file_extension = ".txt"

        logger.info(f"Searching in folder: {library_folder}")  # Debug print

        # Get all files in the library folder
        folder_files = supabase_storage.search_file_in_dir(
            bucket_name,
            library_folder,
            file_extension
        )

        if not folder_files:
            raise HTTPException(
                status_code=404,
                detail=f"No {file_extension} files found in {library_folder}"
            )

        # Create a map of filenames (keeping original case)
        available_files = {
            os.path.splitext(f['name'])[0]: f['name']
            for f in folder_files
        }

        # Get URLs for valid files
        validated_urls = []
        for base_name in input_library_file_list:
            try:
                base_name = base_name.strip()  # Just strip whitespace, keep case
                file_name = f"{base_name}{file_extension}"
                
                # Check if the file exists (case-sensitive)
                if base_name in available_files:
                    # Construct the full path in Supabase
                    file_path = f"{library_folder}/{available_files[base_name]}"
                    
                    # Get the public URL for the file
                    file_url = supabase_storage.get_public_url_for_file(
                        bucket_name,
                        file_path
                    )
                    
                    logger.info(f"Found file: {file_path}")  # Debug print
                    validated_urls.append(file_url)
                else:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Library file not found: {file_name}"
                    )
            except Exception as file_error:
                logger.error(f"Error processing file {base_name}: {file_error}")
                continue

        return validated_urls  # Returns list of all valid URLs

    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Error processing library files: {str(e)}")

def process_single_library(
    library_url: str,
    nodes_to_enrich_df: pd.DataFrame,
    minGSSize: int,
    maxGSSize: int,
    padjust_threshold: float = 0.05
) -> Optional[pd.DataFrame]:
    """Process a single library file and return enrichment results."""
    try:
        library_source = os.path.splitext(os.path.basename(library_url))[0]

        with substep_timer("load_library", label=f"Loading enrichment library {library_source}"):
            annotations = build_annotations(library_url)
        if not annotations:
            return None

        gene_sets, status = extract_gene_sets(nodes_to_enrich_df)
        if not gene_sets or status != "Success":
            return None
            
        file_results = []
        
        for gene_set_name, gene_list in gene_sets.items():
            if not gene_list:           # empty set ⇒ nothing to test
                continue
            ...

            # ─────────────────────────────────────
            if not gene_list:           # empty set ⇒ nothing to test
                continue

            try:
                with substep_timer(
                    "hypergeom",
                    label=f"Running ORA for {gene_set_name} ({library_source})",
                ):
                    results = ora_analysis_formula(
                        gene_list,
                        annotations,
                        minGSSize,
                        maxGSSize,
                        read_background_gene_set(),
                        p_adjust_method='fdr_bh',
                    )
                
                if not results.empty:
                    results['GeneSet'] = gene_set_name.capitalize()
                    results['Library Source'] = library_source
                    # Convert p.adjust to float before comparison
                    results['p.adjust'] = results['p.adjust'].astype(float)
                    # Filter by threshold
                    results = results[results['p.adjust'] <= padjust_threshold]
                    # Format p.adjust for display after filtering
                    results['p.adjust'] = results['p.adjust'].apply(lambda x: f"{x:.4f}")
                    file_results.append(results)
            except Exception as gene_set_error:
                logger.error(f"Error processing gene set {gene_set_name}: {gene_set_error}")
                continue
                
        if file_results:
            return pd.concat(file_results, ignore_index=True), annotations
        else:
            return None, annotations

    except Exception as e:
        logger.error(f"Error in process_single_library: {str(e)}")
        return None


def generate_library_results(
    detailed_df: pd.DataFrame,
    annotations: Dict[str, Any]  # 👈 New param
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate detailed results for a specific library."""
    try:
        pathway_gene_map = annotations.get("PATHID2EXTID", {})
        
        detailed_pathway_info_df = generate_pathway_info_from_enriched_df(
            detailed_df,
            pathway_gene_map
        )
        
        summary_enrichment_df = generate_unique_node_list_df(detailed_pathway_info_df)
        
        return (
            detailed_df,
            detailed_pathway_info_df,
            summary_enrichment_df
        )
    except Exception as e:
        logger.error(f"Error generating library results: {str(e)}")
        raise Exception(f"Error generating library results: {str(e)}")

def run_ora_analysis(
    nodes_to_enrich_df: pd.DataFrame,
    library_type: Enrichment_Library_Types_Enum,
    library_files: List[str],
    minGSSize: int,
    maxGSSize: int,
    padjust_threshold: float = 0.05
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Run Over-Representation Analysis (ORA) for multiple library files.
    
    Args:
        nodes_to_enrich_df: DataFrame containing nodes to analyze
        library_type: Type of library (MSigDB or Enrichr)
        library_files: Library files to use
        minGSSize: Minimum gene set size
        maxGSSize: Maximum gene set size
        padjust_threshold: Threshold for adjusted p-value filtering (default: 0.05)
    """
    try:
        # Get validated URLs using centralized function
        #library_files = [f for f in library_files]
        validated_urls = get_library_urls(library_type, library_files)
        
        # Initialize result dictionaries
        lib_enrichment_results = []
        
        # Process each library URL
        for library_files_url in validated_urls:
            library_name = os.path.splitext(os.path.basename(library_files_url))[0]
            try:
                with substep_timer(label=f"Processing enrichment library {library_name}"):
                    results_df, annotations = process_single_library(
                        library_url=library_files_url,
                        nodes_to_enrich_df=nodes_to_enrich_df,
                        minGSSize=minGSSize,
                        maxGSSize=maxGSSize,
                        padjust_threshold=padjust_threshold,
                    )

                if results_df is not None:
                    detailed_result, pathway_result, summary_result = generate_library_results(
                        detailed_df=results_df,
                        annotations=annotations
                    )

                    results = {
                        'library_name': library_name,
                        'detailed_enrichment': detailed_result,
                        'pathway_info': pathway_result,
                        'summary': summary_result
                    }
                    lib_enrichment_results.append(results)
                else:
                    logger.info(f"No significant enrichment found for {library_name}")
                    results = {
                        'library_name': library_name,
                        'detailed_enrichment': pd.DataFrame(),
                        'pathway_info': pd.DataFrame(),
                        'summary': pd.DataFrame()
                    }
                    lib_enrichment_results.append(results)

            except Exception as url_error:
                logger.error(f"Error processing library URL {library_files_url}: {str(url_error)}")
                continue
        
        if not lib_enrichment_results:
            raise NotFoundException(
                detail="No significant enrichment found for any selected file."
            )
            
        return lib_enrichment_results

    except NotFoundException as not_found_exception:
        raise not_found_exception
    except Exception as e:
        logger.error(f"Error in ORA analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error in ORA analysis: {str(e)}"
        )


def build_pathway_gene_map(library_type: Enrichment_Library_Types_Enum, selected_files: List[str]) -> Dict[str, List[str]]:
    """
    Build mapping of PathwayID to gene lists for selected files using Supabase storage.
    
    Args:
        library_type: Type of library (MSigDB or Enrichr)
        selected_files: List of file names (without extensions)
    
    Returns:
        Dictionary mapping pathway IDs to their gene lists
    """
    
    pathway_gene_map = {}
    try:
        # Get validated URLs using centralized function
        validated_urls = get_library_urls(library_type, selected_files)
        
        # Process each validated URL
        for file_url in validated_urls:
            try:
                annotations = build_annotations(file_url)
                if not annotations:
                    continue
                    
                for pathway_id, genes in annotations['PATHID2EXTID'].items():
                    if pathway_id in pathway_gene_map:
                        pathway_gene_map[pathway_id].extend(genes)
                    else:
                        pathway_gene_map[pathway_id] = genes.copy()
            except Exception as url_error:
                logger.error(f"Error processing URL {file_url}: {str(url_error)}")
                continue
                    
        # Remove duplicates
        for pathway_id in pathway_gene_map:
            pathway_gene_map[pathway_id] = list(set(pathway_gene_map[pathway_id]))
            
        return pathway_gene_map
        
    except Exception as e:
        logger.error(f"Error building pathway gene map: {str(e)}")
        return {}



def generate_pathway_info_from_enriched_df(detailed_df, pathway_gene_map):
    try:
        summary_rows = []

        for _, row in detailed_df.iterrows():
            try:
                pathway_id = row['PathwayID']
                library_source = row['Library Source']
                complete_gene_list = pathway_gene_map.get(pathway_id, [])
                
                summary_row = [pathway_id, library_source] + complete_gene_list
                summary_rows.append(summary_row)
            except Exception as row_error:
                logger.error(f"Error processing row for pathway info: {str(row_error)}")
                continue

        if not summary_rows:
            logger.info("No data found for summary DataFrame.")
            return pd.DataFrame()

        max_genes = max(len(row[2:]) for row in summary_rows)
        summary_columns = ['PathwayID', 'Library Source'] + [f'Gene_{i+1}' for i in range(max_genes)]
        summary_df = pd.DataFrame(summary_rows, columns=summary_columns)

        return summary_df
    except Exception as e:
        logger.error(f"Error generating summary DataFrame: {str(e)}")
        return pd.DataFrame()


def generate_unique_node_list_df(summary_df):
    try:
        unique_nodes = {}

        for _, row in summary_df.iterrows():
            try:
                library_source = row['Library Source']
                gene_list = row[2:].dropna().tolist()

                for gene in gene_list:
                    if gene in unique_nodes:
                        if library_source not in unique_nodes[gene]:
                            unique_nodes[gene].append(library_source)
                    else:
                        unique_nodes[gene] = [library_source]
            except Exception as row_error:
                logger.error(f"Error processing row for unique nodes: {str(row_error)}")
                continue

        if not unique_nodes:
            logger.info("No unique nodes found.")
            return pd.DataFrame()

        unique_node_list = [(gene, ', '.join(sources)) for gene, sources in unique_nodes.items()]
        summary_df_for_unique_nodes = pd.DataFrame(unique_node_list, columns=['Node List', 'Node Source'])

        return summary_df_for_unique_nodes
    except Exception as e:
        logger.error(f"Error generating unique node list DataFrame: {str(e)}")
        return pd.DataFrame()