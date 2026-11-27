from fastapi import HTTPException
from typing import Dict, List, Set, Tuple, Optional, Any, Union
import pandas as pd
import numpy as np
from scipy.stats import hypergeom
from statsmodels.stats.multitest import multipletests
import os
from STEP_05_nodes_enrichment.services.enums import EnrichrFiles, Enrichment_Library_Types_Enum, MSigDBFiles
from file_paths_enum import file_paths, SUPABASE_FOLDER
from supabase_services import supabase_storage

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
        annotations = {}
        PATHID2EXTID = {}
        EXTID2PATHID = {}

        # Read the file content from URL using pandas
        df = pd.read_csv(library_url, 
                        sep='\t',
                        header=None,
                        encoding='utf-8',
                        storage_options={'User-Agent': 'Mozilla/5.0'},
                        on_bad_lines='skip')

        if df.empty:
            print(f"Empty file content from URL: {library_url}")
            return {}

        # Process each line
        for _, row in df.iterrows():
            if len(row) < 3:  # Skip lines with insufficient columns
                continue

            pathway_id = row[0]
            # For GMT files, genes start from index 2; for TXT files, from index 1
            gene_symbols = row[2:] if library_url.endswith('.gmt') else row[1:]
            
            # Remove NaN values and convert to list
            gene_symbols = [str(gene) for gene in gene_symbols if pd.notna(gene)]

            if gene_symbols:  # Only process if there are valid genes
                PATHID2EXTID[pathway_id] = gene_symbols
                for gene in gene_symbols:
                    EXTID2PATHID.setdefault(gene, []).append(pathway_id)

        annotations['PATHID2EXTID'] = PATHID2EXTID
        annotations['EXTID2PATHID'] = EXTID2PATHID
        annotations['PATHID2NAME'] = None

        print(f"Successfully built annotations from {library_url}")
        print(f"Number of pathways: {len(PATHID2EXTID)}")
        print(f"Number of genes: {len(EXTID2PATHID)}")

        return annotations

    except Exception as e:
        print(f"Error building annotations from {library_url}: {str(e)}")
        return {}


# Function to extract upregulated and downregulated genes based on "Source" column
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

        # Initialize gene sets using dict comprehension
        gene_sets = {
            category: set() for category in 
            ["upregulated", "downregulated", "tumor_suppressor", 
             "oncogene", "driver", "general"]
        }

        upregulated_genes = set()
        downregulated_genes = set()
        tumor_suppressor_genes = set()
        oncogenes = set()
        driver_genes = set()
        general_genes = set()

        # Check if the file is a cancer panel - commented this out because removed the panels gene set enrichment option from the enums and UI
        # if nodes_to_enrich_df[source_column].str.contains("cancer panel", case=False, regex=True).any():
        #     return None, "Enrichment analysis cannot be performed on mixed set of genes in cancer panels."
        
        # Log input data size
        print(f"Input data size: {len(nodes_to_enrich_df)} rows.")


        # Iterate over the DataFrame to classify genes based on the source information
        for _, row in nodes_to_enrich_df.iterrows():
            gene_name = row[gene_column]
            source = str(row[source_column]).lower()  # Convert source to lowercase for case-insensitive matching

            if pd.isna(gene_name) or pd.isna(source):
                continue

            # Check for DEGs mention in the source
            if "degs" in source:
                if "upregulated" in source:
                    upregulated_genes.add(gene_name)
                elif "downregulated" in source:
                    downregulated_genes.add(gene_name)
            
            # Check for tumor suppressor, oncogene, and driver mentions
            elif "tumor suppressor" in source.replace("_", " "):
                tumor_suppressor_genes.add(gene_name)
            elif "oncogene" in source.replace("_", " "):
                oncogenes.add(gene_name)
            elif "driver" in source.replace("_", " "):
                driver_genes.add(gene_name)
            else:
                # Any other source type is considered general genes
                general_genes.add(gene_name)

        # Log classified gene counts
        print(f"Upregulated genes: {len(upregulated_genes)}")
        print(f"Downregulated genes: {len(downregulated_genes)}")
        print(f"Tumor suppressor genes: {len(tumor_suppressor_genes)}")
        print(f"Oncogenes: {len(oncogenes)}")
        print(f"Driver genes: {len(driver_genes)}")



        # Return the extracted gene sets and a status message
        gene_sets["upregulated"] = upregulated_genes
        gene_sets["downregulated"] = downregulated_genes
        gene_sets["tumor_suppressor"] = tumor_suppressor_genes
        gene_sets["oncogene"] = oncogenes
        gene_sets["driver"] = driver_genes
        gene_sets["general"] = general_genes

        return gene_sets, "Success"
    except Exception as e:
        print(f"Error extracting gene sets: {e}")
        return None, f"Error extracting gene sets: {e}"


# Function to read the background gene set
def read_background_gene_set(): 
    """Read the background gene set from Supabase storage."""
    try:
        # Get base paths
        bucket_name = SUPABASE_FOLDER.files_bucket.value
        enrichment_folder = SUPABASE_FOLDER.Enrichment_library_files.value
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
        
        print(f"Loaded background gene set with {len(background_genes)} genes.")
        return background_genes

    except Exception as e:
        print(f"Error reading background gene set: {e}")
        return []

def ora_analysis(
    gene_list: Set[str], 
    annotations: Dict[str, Any], 
    minGSSize: int, 
    maxGSSize: int, 
    background_genes: List[str]
) -> pd.DataFrame:
    """
    Perform Over-Representation Analysis (ORA) on a gene list.
    
    Args:
        gene_list: Set of genes to analyze
        annotations: Gene set annotations dictionary
        minGSSize: Minimum gene set size to consider
        maxGSSize: Maximum gene set size to consider
        background_genes: List of background genes
        
    Returns:
        DataFrame containing enrichment analysis results with metrics:
        - PathwayID, GeneCount, PathwaySize, BackgroundSize
        - GeneRatio, BgRatio, RichFactor, FoldEnrichment
        - zScore, pvalue, p.adjust, GeneList
    """
    try:
        if not gene_list or not annotations or not background_genes:
            print("Missing required inputs for ORA analysis")
            return pd.DataFrame()

        # Map each gene in `gene_list` to its associated pathways
        qExtID2TermID = {gene: annotations['EXTID2PATHID'].get(gene, []) for gene in gene_list}
        
        # Get all pathway IDs for the input genes
        qTermID = [term for terms in qExtID2TermID.values() for term in terms]
        print(f"Number of mapped pathways (qTermID): {len(qTermID)}")

        if not qTermID:
            print("No gene can be mapped to pathways. Returning empty DataFrame.")
            return pd.DataFrame()

        # Map each pathway ID to its associated genes
        termID2ExtID = {term: annotations['PATHID2EXTID'].get(term, []) for term in set(qTermID)}

        # Filter genes to retain only those in `gene_list`
        termID2ExtID = {k: list(set(v).intersection(set(gene_list))) for k, v in termID2ExtID.items()}

        # Filter pathways based on size criteria
        termID2ExtID = {k: v for k, v in termID2ExtID.items() if minGSSize <= len(v) <= maxGSSize}
        print(f"Number of valid gene sets after size filtering: {len(termID2ExtID)}")

        if not termID2ExtID:
            print("No valid gene sets found. Returning empty DataFrame.")
            return pd.DataFrame()

        # Define the background gene set
        extID = background_genes
        N = len(extID)  # Total number of genes in background
        n = len(gene_list)  # Number of genes in input list
        print(f"Background size (N): {N}, Input gene list size (n): {n}")

        # Compute overlap statistics
        k = np.array([len(termID2ExtID[term]) for term in termID2ExtID])  # Overlap sizes
        M = np.array([len(set(annotations['PATHID2EXTID'][term]).intersection(extID)) for term in termID2ExtID])  # Pathway sizes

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
            'GeneCount': k,
            'PathwaySize': M,
            'BackgroundSize': N,
            'GeneRatio': GeneRatio,
            'BgRatio': BgRatio,
            'RichFactor': RichFactor,
            'FoldEnrichment': FoldEnrichment,
            'zScore': zScore,
            'pvalue': pvalues,
            'p.adjust': p_adjusted,
            'GeneList': ["/".join(termID2ExtID[term]) for term in termID2ExtID]
        })

        # Filter results by significance
        print(f"Initial number of results before significance filtering: {len(results)}")
        results = results[results['p.adjust'] < 0.05]
        print(f"Number of significant results after p-value filtering: {len(results)}")

        # Filter out mouse/rat pathways
        before_filtering = len(results)
        results = results[~results['PathwayID'].str.contains('mouse|rat|Mus musculus|Rattus norvegicus', case=False, na=False)]
        after_filtering = len(results)
        print(f"Results removed due to mouse/rat filtering: {before_filtering - after_filtering}")

        return results

    except Exception as e:
        print(f"Error during ORA analysis: {e}")
        return pd.DataFrame()


def process_and_validate_library_files(
    library_type: Enrichment_Library_Types_Enum, 
    library_files: Union[str, List[str]]
) -> List[str]:
    """
    Process and validate library files from Supabase storage.
    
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
        elif isinstance(library_files, (list, tuple)):
            input_library_file_list = [f.strip() for f in library_files if f and f.strip()]

        if not input_library_file_list:
            raise HTTPException(status_code=400, detail="No valid library files provided")

        # Get base paths and bucket name
        bucket_name = SUPABASE_FOLDER.files_bucket.value
        base_folder = SUPABASE_FOLDER.Enrichment_library_files.value

        # Set up library-specific paths and extensions
        if library_type == Enrichment_Library_Types_Enum.MSigDB:
            library_folder = f"{base_folder}/gene_set_libraries_MSigDB"
            file_extension = ".gmt"
        elif library_type == Enrichment_Library_Types_Enum.Enrichr:
            library_folder = f"{base_folder}/gene_set_libraries_Enrichr"
            file_extension = ".txt"

        print(f"Searching in folder: {library_folder}")  # Debug print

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

        validated_urls = []
        for base_name in input_library_file_list:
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
                
                print(f"Found file: {file_path}")  # Debug print
                validated_urls.append(file_url)
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Library file not found: {file_name}"
                )

        return validated_urls

    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Error processing library files: {str(e)}")

def process_single_library(
    library_url: str,  # Changed from file_path to library_url
    nodes_to_enrich_df: pd.DataFrame,
    minGSSize: int,
    maxGSSize: int
) -> Optional[pd.DataFrame]:
    """Process a single library file and return enrichment results."""
    library_source = os.path.splitext(os.path.basename(library_url))[0]
    
    annotations = build_annotations(library_url)  # This function needs to be updated to handle URLs
    if not annotations:
        return None
        
    gene_sets, status = extract_gene_sets(nodes_to_enrich_df)
    if not gene_sets or status != "Success":
        return None
        
    file_results = []
    for gene_set_name, gene_list in gene_sets.items():
        if not gene_list:
            continue
            
        results = ora_analysis(
            gene_list, 
            annotations, 
            minGSSize, 
            maxGSSize, 
            read_background_gene_set()
        )
        
        if not results.empty:
            results['GeneSet'] = gene_set_name.capitalize()
            results['Library Source'] = library_source
            file_results.append(results)
            
    return pd.concat(file_results, ignore_index=True) if file_results else None


def generate_library_results(
    detailed_df: pd.DataFrame,
    library_type: Enrichment_Library_Types_Enum,
    library_source: str
) -> Dict[str, pd.DataFrame]:
    """Generate detailed results for a specific library."""
    pathway_gene_map = build_pathway_gene_map(library_type, [library_source])
    
    detailed_pathway_info_df = generate_pathway_info_from_enriched_df(
        detailed_df,
        pathway_gene_map
    )
    
    summary_enrichment_df = generate_unique_node_list_df(detailed_pathway_info_df)
    
    return {
        'detailed_enrichment': detailed_df,
        'pathway_info': detailed_pathway_info_df,
        'summary': summary_enrichment_df
    }

def run_ora_analysis(
    nodes_to_enrich_df: pd.DataFrame,
    library_type: Enrichment_Library_Types_Enum,
    library_files: Union[str, List[str]],
    minGSSize: int,
    maxGSSize: int,
    padjust_threshold: float = 0.05
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, pd.DataFrame], Dict[str, pd.DataFrame]]:
    """Run Over-Representation Analysis (ORA) for multiple library files."""
    try:
        # Get validated URLs for all library files
        validated_urls = process_and_validate_library_files(library_type, library_files)
        
        # Initialize result dictionaries
        detailed_enrichment_dfs = {}
        pathway_info_dfs = {}
        summary_dfs = {}
        
        # Process each library URL
        for library_files_url in validated_urls:
            # Process single library file using the URL directly
            results_df = process_single_library(
                library_url=library_files_url,
                nodes_to_enrich_df=nodes_to_enrich_df,
                minGSSize=minGSSize,
                maxGSSize=maxGSSize
            )
            
            if results_df is not None:
                library_name = os.path.splitext(os.path.basename(library_files_url))[0]
                
                # Generate library results
                library_results = generate_library_results(
                    detailed_df=results_df,
                    library_type=library_type,
                    library_source=library_name
                )
                
                # Store results
                detailed_enrichment_dfs[library_name] = library_results['detailed_enrichment']
                pathway_info_dfs[library_name] = library_results['pathway_info']
                summary_dfs[library_name] = library_results['summary']
        
        if not detailed_enrichment_dfs:
            raise HTTPException(
                status_code=404,
                detail="No significant enrichment found for any selected file."
            )
            
        return detailed_enrichment_dfs, pathway_info_dfs, summary_dfs

    except Exception as e:
        print(f"Error in ORA analysis: {str(e)}")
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
        # Get validated URLs using existing function
        validated_urls = process_and_validate_library_files(library_type, selected_files)
        
        # Process each validated URL
        for file_url in validated_urls:
            print(f"Processing file: {file_url}")
            
            # Read file content directly from URL
            df = pd.read_csv(file_url, 
                           sep='\t',
                           header=None,
                           encoding='utf-8',
                           storage_options={'User-Agent': 'Mozilla/5.0'},
                           on_bad_lines='skip')
            
            # Process each line in the file
            for _, row in df.iterrows():
                if len(row) < 3:
                    continue

                pathway_id = row[0]
                # For GMT files (MSigDB), genes start from index 2; for TXT files (Enrichr), from index 1
                genes = row[2:] if library_type == Enrichment_Library_Types_Enum.MSigDB else row[1:]
                
                # Remove NaN values and convert to list
                genes = [str(gene) for gene in genes if pd.notna(gene)]

                if pathway_id in pathway_gene_map:
                    pathway_gene_map[pathway_id].extend(genes)
                else:
                    pathway_gene_map[pathway_id] = genes

        # Remove duplicates from gene lists
        for pathway_id in pathway_gene_map:
            pathway_gene_map[pathway_id] = list(set(pathway_gene_map[pathway_id]))

        return pathway_gene_map

    except Exception as e:
        print(f"Error building pathway gene map: {e}")
        return {}



def generate_pathway_info_from_enriched_df(detailed_df, pathway_gene_map):
    try:
        summary_rows = []

        for _, row in detailed_df.iterrows():
            pathway_id = row['PathwayID']
            library_source = row['Library Source']
            complete_gene_list = pathway_gene_map.get(pathway_id, [])
            
            # FIX: Ensure complete_gene_list is correctly populated
            # if not complete_gene_list:
            #     print(f"⚠️ Warning: No genes found for {pathway_id}. Check pathway_gene_map.")


            summary_row = [pathway_id, library_source] + complete_gene_list
            summary_rows.append(summary_row)

        if not summary_rows:
            print("No data found for summary DataFrame. Returning empty DataFrame.")
            return pd.DataFrame()

        max_genes = max(len(row[2:]) for row in summary_rows)
        summary_columns = ['PathwayID', 'Library Source'] + [f'Gene_{i+1}' for i in range(max_genes)]
        summary_df = pd.DataFrame(summary_rows, columns=summary_columns)

        return summary_df
    except Exception as e:
        print(f"Error generating summary DataFrame: {e}")
        return pd.DataFrame()


def generate_unique_node_list_df(summary_df):
    try:
        unique_nodes = {}

        for _, row in summary_df.iterrows():
            library_source = row['Library Source']
            gene_list = row[2:].dropna().tolist()

            for gene in gene_list:
                if gene in unique_nodes:
                    if library_source not in unique_nodes[gene]:
                        unique_nodes[gene].append(library_source)
                else:
                    unique_nodes[gene] = [library_source]

        if not unique_nodes:
            print("No unique nodes found. Returning empty DataFrame.")
            return pd.DataFrame()

        unique_node_list = [(gene, ', '.join(sources)) for gene, sources in unique_nodes.items()]
        summary_df_for_unique_nodes = pd.DataFrame(unique_node_list, columns=['Node List', 'Node Source'])

        return summary_df_for_unique_nodes
    except Exception as e:
        print(f"Error generating unique node list DataFrame: {e}")
        return pd.DataFrame()