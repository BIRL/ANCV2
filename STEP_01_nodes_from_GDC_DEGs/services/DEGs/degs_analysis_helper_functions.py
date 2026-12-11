import os
import pandas as pd
import glob
import logging
from typing import Dict, Set, List
from enums import CancerTypeEnum
from STEP_01_nodes_from_GDC_DEGs.services.file_paths import file_paths  
from file_paths_enum import SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
from utilities.custom_exceptions import NoNodeFoundException
import time

# def get_processed_degs_file_path(cancer_type: CancerTypeEnum) -> str:
#     """
#     Get the path to the processed DEGs files for the given cancer type and project.
    
#     Args:
#         cancer_type_enum (CancerTypeEnum): The type of cancer to process
#         project_id (str): The project ID
    
#     Returns:
#         str: Path to the processed DEGs files directory
#     """
#     base_input_dir = "02a_GDC_Processed_DEGs_Files"
#     folder_name = cancer_type.value

#     input_folder_path = os.path.join(base_input_dir, folder_name)

#     if not os.path.exists(input_folder_path):
#         raise Exception(f"Input folder for cancer type {cancer_type.value} is missing.")

#     return input_folder_path
def _read_csv_with_retry(url, attempts=5, first_wait=2):
    """Read a CSV from a URL, retrying on network errors (waits 2, 4, 8, 16 s)."""
    for attempt in range(1, attempts + 1):
        try:
            return pd.read_csv(url, storage_options={'User-Agent': 'Mozilla/5.0'})
        except Exception as e:
            if attempt == attempts:
                raise
            wait = first_wait * 2 ** (attempt - 1)
            logging.warning(f"Reading {url} failed (attempt {attempt}/{attempts}): {e}. Retrying in {wait}s")
            time.sleep(wait)

def filter_degs_data(
    cancer_type: CancerTypeEnum,
    project_ids: List[str],
    min_log2FoldChange: float,
    max_log2FoldChange: float,
    pvalue: float
) -> pd.DataFrame:
    """
    Filter DEGs data based on the given thresholds and project IDs.
    
    Args:
        cancer_type (CancerTypeEnum): The type of cancer to process
        project_ids (List[str]): List of project IDs to filter
        min_log2FoldChange (float): Minimum log2 fold change threshold
        max_log2FoldChange (float): Maximum log2 fold change threshold
        pvalue (float): P-value threshold for significance
    
    Returns:
        pd.DataFrame: Filtered DataFrame containing significant DEGs
    
    Raises:
        NoNodeFoundException: If no DEGs are found for the selected criteria
    """
    all_detailed_dfs = []
    gene_sources: Dict[str, Set[str]] = {}

    logging.info(f"Starting DEGs analysis for cancer type: {cancer_type.value}")
    logging.info(f"Filtering for projects: {project_ids}")

    # Get the path to the processed DEGs files for the given cancer type
    cancer_type_DEGs_folder_path = os.path.join(SUPABASE_FOLDER_PATHS.GDC_PROCESSED_FILES_BASE_DIR.value, cancer_type.value)
    logging.info(f"Looking in folder: {cancer_type_DEGs_folder_path}")

    projects_in_cancer_type_DEGs_folder = supabase_storage.list_all_files_in_a_directory(
        SUPABASE_FOLDER_PATHS.FILES_BUCKET.value, 
        cancer_type_DEGs_folder_path
    )
    logging.info(f"Found {len(projects_in_cancer_type_DEGs_folder)} projects in directory")

    # Filter projects based on provided project_ids
    if project_ids:
        projects_in_cancer_type_DEGs_folder = [
            project for project in projects_in_cancer_type_DEGs_folder 
            if project['name'] in project_ids
        ]
        logging.info(f"Filtered to {len(projects_in_cancer_type_DEGs_folder)} requested projects")

    # Iterate over each project folder
    for project_folder in projects_in_cancer_type_DEGs_folder:
        logging.info(f"Processing project: {project_folder['name']}")
        
        project_dir = os.path.join(cancer_type_DEGs_folder_path, project_folder['name'])
        logging.info(f"Looking for DeSeq2 results in: {project_dir}")

        try:
            deseq2_results_files = supabase_storage.search_file_in_dir(
                SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
                project_dir,
                "DeSeq2_results.csv"
            )
            
            if not deseq2_results_files:
                logging.warning(f"No DeSeq2 results found for project {project_folder['name']}")
                continue
                
            deseq2_results_file = deseq2_results_files[0]
            deseq2_results_file_path = os.path.join(project_dir, deseq2_results_file['name'])
            deseq2_results_file_url = supabase_storage.get_public_url_for_file(
                SUPABASE_FOLDER_PATHS.FILES_BUCKET.value, 
                deseq2_results_file_path
            )
            
            logging.info(f"Reading CSV from URL: {deseq2_results_file_url}")
            df = _read_csv_with_retry(deseq2_results_file_url)
            #df = pd.read_csv(deseq2_results_file_url, storage_options={'User-Agent':'Mozilla/5.0'})
            df.columns.values[0] = 'Gene Name'
            
            # Determine gene regulation
            df['Gene Regulation'] = df.apply(
                lambda row: 'Upregulated' if row['log2FoldChange'] >= max_log2FoldChange and row['padj'] < pvalue
                else ('Downregulated' if row['log2FoldChange'] <= min_log2FoldChange and row['padj'] < pvalue 
                else 'Not Significant'),
                axis=1
            )
            
            df['Project ID'] = project_folder['name']
            detailed_df = df[df['Gene Regulation'].isin(['Upregulated', 'Downregulated'])]
            
            if not detailed_df.empty:
                logging.info(f"Found {len(detailed_df)} significant DEGs in project {project_folder['name']}")
                all_detailed_dfs.append(detailed_df)
                
                # Update gene sources
                for _, row in detailed_df.iterrows():
                    gene_name = row['Gene Name']
                    regulation_status = row['Gene Regulation']
                    source = f"GDC_DEGs_{regulation_status}_{project_folder['name']}"
                    
                    if gene_name not in gene_sources:
                        gene_sources[gene_name] = set()
                    gene_sources[gene_name].add(source)
            else:
                logging.info(f"No significant DEGs found in project {project_folder['name']}")

        except Exception as e:
            logging.error(f"Error processing project {project_folder['name']}: {str(e)}")
            continue
    
    if all_detailed_dfs:
        result_df = pd.concat(all_detailed_dfs, ignore_index=True)
        logging.info(f"Analysis complete. Total DEGs found: {len(result_df)}")
        return result_df
    else:
        logging.warning("No significant DEGs found in any project")
        raise NoNodeFoundException(
            detail=f"No DEGs found for the selected criteria {cancer_type.value} - {project_ids} - {min_log2FoldChange} - {max_log2FoldChange} - {pvalue}"
        )

def generate_summary_statistics(detailed_df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate summary statistics from the detailed DataFrame.
    
    Args:
        detailed_df (pd.DataFrame): DataFrame containing detailed DEGs information
    
    Returns:
        pd.DataFrame: Summary DataFrame with statistics
    """
    if detailed_df.empty:
        return pd.DataFrame()

    # Create dictionary to store gene sources
    gene_sources: Dict[str, Set[str]] = {}
    
    for _, row in detailed_df.iterrows():
        gene_name = row['Gene Name']
        regulation_status = row['Gene Regulation']
        project_id = row['Project ID']
        source = f"GDC_DEGs_{regulation_status}_{project_id}"
        
        if gene_name not in gene_sources:
            gene_sources[gene_name] = set()
        gene_sources[gene_name].add(source)
    
    # Create summary DataFrame
    summary_data = {
        "Gene Name": list(gene_sources.keys()),
        "Source": [", ".join(sources) for sources in gene_sources.values()]
    }
    
    return pd.DataFrame(summary_data) 




def is_valid_sample_type(sample_type_str, cancer_type, sample_type="both"):
    """
    Check if the 'Sample Type' string is valid for processing.
    
    Args:
    - sample_type_str (str): The 'Sample Type' string to be checked
    - cancer_type (CancerTypeEnum): The type of cancer being processed
    - sample_type (str): "tumor", "normal", or "both"
    """
    if not isinstance(sample_type_str, str):
        return False

    sample_types = [x.strip() for x in sample_type_str.split(",")]

    if cancer_type == CancerTypeEnum.bone_marrow_and_blood:
        # Define valid types for bone marrow and blood
        valid_tumor_types = [
            "Primary Blood Derived Cancer - Bone Marrow",
            "Primary Blood Derived Cancer - Peripheral Blood"
        ]
        valid_normal_types = [
            "Bone Marrow Normal",
            "Blood Derived Normal"
        ]
    else:
        valid_tumor_types = ["Primary Tumor"]
        valid_normal_types = ["Solid Tissue Normal"]

    # Return based on the sample_type argument
    if sample_type == "tumor":
        valid_types = valid_tumor_types
    elif sample_type == "normal":
        valid_types = valid_normal_types
    else:
        valid_types = valid_tumor_types + valid_normal_types

    # Return True if all sample types are in the valid types
    return all(st in valid_types for st in sample_types)

def check_normal_samples(normal_samples, project_id, min_normal_samples=1):
    """Check if the number of normal samples is sufficient."""
    if len(normal_samples) < min_normal_samples:
        return False, normal_samples
    return True, normal_samples

def check_tumor_samples(tumor_samples, project_id, min_tumor_samples=1):
    """Check if the number of tumor samples is sufficient."""
    if len(tumor_samples) < min_tumor_samples:
        print(f"Skipping project {project_id} as it has less than {min_tumor_samples} tumor samples.")
        return False
    return True

def get_sample_pairs(group_df, cancer_type):
    """
    Group samples into bone marrow and blood pairs for bone_marrow_and_blood cancer type.
    
    Args:
    - group_df (DataFrame): DataFrame containing samples for a project
    - cancer_type (CancerTypeEnum): The type of cancer
    
    Returns:
    - dict: Dictionary containing sample pairs for bone marrow and blood
    """
    if cancer_type != CancerTypeEnum.bone_marrow_and_blood:
        return None
        
    # Initialize containers for each type
    bone_marrow_samples = {
        'tumor': group_df[group_df['Sample Type'] == "Primary Blood Derived Cancer - Bone Marrow"],
        'normal': group_df[group_df['Sample Type'] == "Bone Marrow Normal"]
    }
    
    blood_samples = {
        'tumor': group_df[group_df['Sample Type'] == "Primary Blood Derived Cancer - Peripheral Blood"],
        'normal': group_df[group_df['Sample Type'] == "Blood Derived Normal"]
    }
    
    return {
        'bone_marrow': bone_marrow_samples,
        'blood': blood_samples
    }
