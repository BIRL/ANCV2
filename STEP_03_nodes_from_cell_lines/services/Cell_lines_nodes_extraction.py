from typing import List, Optional, Tuple
from fastapi import HTTPException
import pandas as pd
import os
from STEP_03_nodes_from_cell_lines.schemas.cellLine_nodes_ext_req_schema import CancerZScoreRequest
from file_paths_enum import file_paths, SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
from utilities.custom_exceptions import NoNodeFoundException, NotFoundException
from utils import clean_dataframe_spaces
import numpy as np
from enums import CancerTypeEnum
from decimal import Decimal


def read_cell_lines_file_as_df() -> pd.DataFrame:
    """
    Reads and processes the cell lines CSV file from Supabase storage.
    Returns a cleaned DataFrame. Raises HTTPException if file not found or error occurs.
    """
    try:
        # Get the folder path and filename
        cell_lines_folder = SUPABASE_FOLDER_PATHS.CELL_LINES_FILE.value
        cell_lines_file_name = "processed_gdsc_data.csv"

        if not cell_lines_file_name:
            raise HTTPException(status_code=404, detail="Cell lines data file not found")

        # Construct full file path
        file_path = os.path.join(cell_lines_folder, cell_lines_file_name)

        # Read CSV file from storage into DataFrame
        cell_lines_df = supabase_storage.read_as_pd_df(
            bucket_name=SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            file_path=file_path
        )

        # Return empty DataFrame if no data found
        if cell_lines_df.empty:
            return pd.DataFrame()

        # Clean the dataframe
        cell_lines_df = clean_dataframe_spaces(cell_lines_df)

        return cell_lines_df

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading cell lines file: {str(e)}"
        )


def get_detailed_df_by_cancer_type_and_zscore(
    df: pd.DataFrame, cancer_type: CancerTypeEnum, z_score: float
) -> pd.DataFrame:
    """
    Filters and processes the DataFrame for the given cancer type and z-score threshold.
    Returns the detailed DataFrame.
    Raises NotFoundException if no data found for the selected cancer type.
    """
    # Convert enum to string value for filtering
    cancer_type_str = cancer_type.value

    # Filter rows by z-score threshold
    filtered_df = df[df['Z-score'] <= z_score]

    # Split and explode cancer types (in case of multiple types per row)
    filtered_df = filtered_df.assign(
        **{'Cancer Type': filtered_df['Cancer Type'].str.split('/')}
    ).explode('Cancer Type', ignore_index=True)

    # Clean up whitespace in cancer type column
    filtered_df['Cancer Type'] = filtered_df['Cancer Type'].str.strip()

    # Filter for the specific cancer type
    filtered_df = filtered_df[filtered_df['Cancer Type'] == cancer_type_str]

    # Clean up dataframe and fill missing values
    filtered_df = clean_dataframe_spaces(filtered_df)
    filtered_df.fillna('Not Available', inplace=True)

    # Round z-score values for clarity
    if 'Z-score' in filtered_df.columns:
        filtered_df['Z-score'] = filtered_df['Z-score'].round(3)

    # Raise exception if no data found
    if filtered_df.empty:
        raise NoNodeFoundException(
            detail=f"No cell line data found for the selected cancer type {cancer_type.value} - {z_score}"
        )
    return filtered_df


def create_summary_df(detailed_df: pd.DataFrame) -> pd.DataFrame:
    """
    Creates a summary DataFrame with unique nodes and their sources from the detailed DataFrame.
    Returns a DataFrame with columns: Node List, Node Source.
    """
    # Define mapping of column names to node sources
    node_sources = {
        'Putative Target': 'GDSC',
        'Drug Targets TTD': 'TTD',
        'Drug Targets DrugBank': 'DrugBank',
        'Drug Targets PanDrugs': 'PanDrugs'
    }
    node_dict = {}
    # Iterate over each node source column
    for column, source in node_sources.items():
        if column in detailed_df.columns:
            # Split, clean, and collect unique nodes
            nodes = (detailed_df[column]
                    .dropna()
                    .str.split('[,;/:]', regex=True)
                    .explode()
                    .str.strip()
                    .unique())
            for node in nodes:
                if node and node != 'Not Available':
                    node_dict.setdefault(node, set()).add(source)
    # Build summary DataFrame from node dictionary
    summary_df = pd.DataFrame([
        {'Node List': node, 'Node Source': ', '.join(sorted(sources))}
        for node, sources in node_dict.items()
    ])
    return summary_df


def get_cell_line_nodes(cancer_type: CancerTypeEnum, z_score: float):
    """
    Orchestrates the process: reads file, filters for detailed df, creates summary df, and returns both.
    Returns:
        tuple: (detailed_df, summary_df)
    """
    try:
        # Read the cell lines data file from Supabase
        df = read_cell_lines_file_as_df()
        # Get the detailed DataFrame filtered by cancer type and z-score
        detailed_df = get_detailed_df_by_cancer_type_and_zscore(df, cancer_type, z_score)
        # Create the summary DataFrame from the detailed DataFrame
        summary_df = create_summary_df(detailed_df)
        return detailed_df, summary_df
    except NoNodeFoundException as no_node_found_exception:
        raise no_node_found_exception
    except Exception as e:
        raise e
