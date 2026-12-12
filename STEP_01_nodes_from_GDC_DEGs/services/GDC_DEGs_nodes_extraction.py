import os
import pandas as pd
import glob
from typing import List, Tuple
import logging
from enums import CancerTypeEnum
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.degs_analysis_helper_functions import filter_degs_data, generate_summary_statistics
from STEP_01_nodes_from_GDC_DEGs.services.Custom_Data.custom_upload_service import is_custom_project, custom_degs
from utilities.custom_exceptions import NoNodeFoundException

# Function to get the path to the input folder based on the cancer type
def get_input_folder_path(cancer_type_enum: CancerTypeEnum) -> str:
    """
    Get the folder path based on the cancer type enum.

    Args:
    - cancer_type_enum (CancerTypeEnum): Enum representing the cancer type.

    Returns:
    - input_folder (str): Folder path for the given cancer type, or None if the folder does not exist.

    The function constructs the path to the folder where processed data files for the given cancer type are stored.
    If the folder does not exist, it logs a warning and returns None.
    """
    base_input_dir = "STEP_01_nodes_from_GDC_DEGs/processed_data_files"  # Base directory for processed data files
    folder_name = cancer_type_enum.value  # Folder name based on the cancer type enum value

    input_folder = os.path.join(base_input_dir, folder_name)  # Construct the full path to the folder

    logging.info(f"Looking for input folder: {input_folder}")

    # Check if the folder exists
    if not os.path.exists(input_folder):
        logging.warning(f"Input folder for cancer type {cancer_type_enum.value} is missing.")
        return None

    return input_folder

# Function to process a DESeq2 results file and filter significant gene regulations
def process_degs_file(file_path: str, min_log2fc: float, max_log2fc: float, pvalue_threshold: float, project_id: str) -> pd.DataFrame:
    """
    Process a DESeq2 results file, applying filtering criteria for log2 fold change and p-value.

    Args:
    - file_path (str): Path to the DESeq2 results CSV file.
    - min_log2fc (float): Minimum log2 fold change threshold for filtering.
    - max_log2fc (float): Maximum log2 fold change threshold for filtering.
    - pvalue_threshold (float): P-value threshold for filtering.
    - project_id (str): Identifier for the project associated with the DEGs file.

    Returns:
    - detailed_df (pd.DataFrame): DataFrame containing filtered genes with significant regulations (upregulated or downregulated).

    The function reads a DESeq2 results file, filters genes based on log2 fold change and p-value thresholds,
    and creates a 'Gene Regulation' column indicating whether each gene is 'Upregulated', 'Downregulated', or 'Not Significant'.
    It returns only those genes that are considered significantly upregulated or downregulated.
    """
    # Ensure the file is a CSV file
    if not file_path.endswith('.csv'):
        logging.warning(f"File {file_path} is not a CSV file. Skipping...")
        return pd.DataFrame()

    # Read the CSV file into a DataFrame
    df = pd.read_csv(file_path)

    # Set the first column name to 'Gene Name' (assuming the first column contains gene names)
    df.columns.values[0] = 'Gene Name'

    # Determine gene regulation based on log2 fold change and p-value
    df['Gene Regulation'] = df.apply(
        lambda row: 'Upregulated' if row['log2FoldChange'] >= max_log2fc and row['padj'] < pvalue_threshold
        else ('Downregulated' if row['log2FoldChange'] <= min_log2fc and row['padj'] < pvalue_threshold else 'Not Significant'),
        axis=1
    )

    # Add a column for the project ID
    df['Project ID'] = project_id

    # Filter out genes that are not significantly upregulated or downregulated
    detailed_df = df[df['Gene Regulation'].isin(['Upregulated', 'Downregulated'])]

    return detailed_df

# Function to generate the combined detailed and summary DataFrames for the processed DEGs files
def generate_processed_DEGs_result_df(
        cancer_type: CancerTypeEnum, 
        project_ids: List[str],
        min_log2FoldChange: float, 
        max_log2FoldChange: float, 
        pvalue: float
        ) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate detailed and summary DataFrames based on the DEGs request.

    Args:
        cancer_type (CancerTypeEnum): The type of cancer to process
        project_ids (List[str]): List of project IDs to filter
        min_log2FoldChange (float): Minimum log2 fold change threshold
        max_log2FoldChange (float): Maximum log2 fold change threshold
        pvalue (float): P-value threshold for significance

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: A tuple containing:
            - detailed_df: Detailed DataFrame with all DEGs information
            - summary_df: Summary DataFrame with statistics
    """
    try:
        # Get the processed DEGs file path for the specified cancer type
        #processed_degs_folder_path = get_processed_degs_folder_path(cancer_type)

        # Projects named "custom:<upload_id>" are user uploads; the rest are TCGA
        custom_ids = [p for p in (project_ids or []) if is_custom_project(p)]
        gdc_ids = [p for p in (project_ids or []) if not is_custom_project(p)]

        frames = []
        if gdc_ids or not custom_ids:
            try:
                # Read and filter the DEGs data
                frames.append(filter_degs_data(
                    cancer_type,
                    gdc_ids,
                    min_log2FoldChange,
                    max_log2FoldChange,
                    pvalue
                ))
            except NoNodeFoundException:
                if not custom_ids:
                    raise
        if custom_ids:
            frames.append(custom_degs(custom_ids, min_log2FoldChange, max_log2FoldChange, pvalue))

        detailed_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

        # Generate summary statistics
        summary_df = generate_summary_statistics(detailed_df)

        return detailed_df, summary_df

    except Exception as e:
        raise Exception(f"Error generating processed DEGs result: {str(e)}")
