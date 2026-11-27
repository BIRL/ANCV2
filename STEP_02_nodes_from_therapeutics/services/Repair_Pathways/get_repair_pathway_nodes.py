import os
from fastapi import HTTPException
import pandas as pd
from typing import Dict, Tuple, Optional, List
from STEP_02_nodes_from_therapeutics.schemas.therapeutics_nodes_ext_req_schema import RepairRequest
from STEP_02_nodes_from_therapeutics.services.enums import RepairPathwayEnum
from file_paths_enum import file_paths, SUPABASE_FOLDER_PATHS   
from supabase_services import supabase_storage
from utilities.custom_exceptions import NoNodeFoundException, NotFoundException
from utils import clean_dataframe_spaces, remove_no_info_in_df


def process_node_name(node_name: str) -> List[str]:
    """
    Split node names with brackets into separate names.
    
    Args:
        node_name: String containing node name, possibly with bracketed alternative name
        
    Returns:
        List of node names (original and bracketed if present)
        
    Example:
        >>> process_node_name("BRCA1(FANCS)")
        ["BRCA1", "FANCS"]
        >>> process_node_name("TP53")
        ["TP53"]
    """
    try:
            
        if ('(' in node_name and ')' in node_name):
            main_name = node_name.split('(')[0].strip()
            bracketed_name = node_name.split('(')[1].replace(')', '').strip()
            return [main_name, bracketed_name]
        return [node_name]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing node name '{node_name}': {str(e)}")


def build_detailed_repair_df(filtered_df: pd.DataFrame) -> pd.DataFrame:
    """
    Expand and clean the 'Node List' column into a detailed DataFrame with one node per row.

    Args:
        filtered_df: DataFrame with columns ['Node List', 'Repair Pathway']

    Returns:
        pd.DataFrame with expanded node entries and columns:
            - Node List: Individual node names
            - Repair Pathway: Associated repair pathway
            
    Raises:
        HTTPException: If expansion fails or results in empty DataFrame
        ValueError: If input DataFrame is missing required columns
    """
    try:
        required_cols = ['Node List', 'Repair Pathway', 'Database Source']
        missing_cols = [col for col in required_cols if col not in filtered_df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")

        expanded_rows = []
        for _, row in filtered_df.iterrows():
            node_list = process_node_name(str(row['Node List']))
            for node in node_list:
                expanded_rows.append({
                    'Node List': str(node).strip(),
                    'Repair Pathway': str(row['Repair Pathway']).strip(),
                    'Database Source': str(row['Database Source']).strip()
                })

        detailed_df = pd.DataFrame(expanded_rows)
        if detailed_df.empty:
            raise NoNodeFoundException(detail="No repair pathway data after expansion")

        return detailed_df

    except NotFoundException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error building detailed repair DataFrame: {str(e)}")


def build_summary_repair_df(detailed_df: pd.DataFrame) -> pd.DataFrame:
    """
    Group the detailed DataFrame to summarize all pathways per node.

    Args:
        detailed_df: Detailed DataFrame with columns ['Node List', 'Repair Pathway']

    Returns:
        pd.DataFrame with columns:
            - Node List: Unique node identifiers
            - Source: Comma-separated string of all repair pathways for each node
            
    Raises:
        HTTPException: If grouping fails or input validation fails
        ValueError: If input DataFrame is missing required columns
    """
    try:
        required_cols = ['Node List', 'Repair Pathway']
        missing_cols = [col for col in required_cols if col not in detailed_df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")

        if detailed_df.empty:
            raise NotFoundException(detail="Input DataFrame is empty")

        summary_df = (
            detailed_df
            .groupby('Node List')['Repair Pathway']
            .agg(lambda x: ', '.join(sorted(set(x))))
            .reset_index()
            .rename(columns={'Repair Pathway': 'Source'})
            .sort_values('Node List')
        )
        
        if summary_df.empty:
            raise NotFoundException(detail="Grouping operation resulted in empty DataFrame")
            
        return summary_df

    except NotFoundException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error building summary repair DataFrame: {str(e)}")


def read_repair_pathway_file() -> pd.DataFrame:
    """
    Read and validate the repair pathway data file.
    
    Returns:
        pd.DataFrame: Raw repair pathway data
            
    Raises:
        HTTPException: If file not found or processing fails
        NotFoundException: If no data found
    """
    try:
        repair_pathways_folder = SUPABASE_FOLDER_PATHS.REPAIR_PATHWAYS_FILE.value
        repair_pathways_file_name = "Repair_Pathway_Nodes_v3.csv"

        if not repair_pathways_file_name:
            raise HTTPException(status_code=404, detail="Repair pathways data file not found")

        file_path = os.path.join(repair_pathways_folder, repair_pathways_file_name)

        repair_pathways_df = supabase_storage.read_as_pd_df(
            bucket_name=SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            file_path=file_path
        )

        if repair_pathways_df.empty:
            raise NotFoundException(detail="No repair pathway data found")
        
        # # Debug: Print unique values in the Repair Pathway column
        # print("Available repair pathways in file:", repair_pathways_df['Repair Pathway'].unique())
        
        return clean_dataframe_spaces(repair_pathways_df)

    except NotFoundException as e:
        raise e
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading repair pathway file: {str(e)}")


def process_repair_pathways(repair_pathways: Optional[List[RepairPathwayEnum]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Main function to process repair pathway data. This function orchestrates the entire workflow:
    1. Reads the repair pathway file
    2. Filters data based on selected pathways
    3. Creates detailed DataFrame with expanded nodes
    4. Creates summary DataFrame with grouped pathways
    
    Args:
        repair_pathways: Optional list of repair pathway enums to filter by
    
    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: (detailed_df, summary_df) where:
            - detailed_df: Full data with Node List and Repair Pathway
            - summary_df: Simplified view with Node List and combined pathways
            
    Raises:
        HTTPException: If processing fails at any step
        NotFoundException: If no data found for selected criteria
    """
    try:
        # Step 1: Read the repair pathway file
        repair_pathways_df = read_repair_pathway_file()
        
        # # Step 2: Filter by selected repair pathways if specified
        # if repair_pathways:
        #     # Debug: Print requested repair pathways
        #     print("Requested repair pathways:", [p.value for p in repair_pathways])
            
        #     repair_pathways_df = pd.DataFrame(repair_pathways_df[
        #         repair_pathways_df['Repair Pathway'].isin([p.value for p in repair_pathways])
        #     ])
            
        #     if repair_pathways_df.empty:
        #         raise NotFoundException(detail="No data found for selected repair pathways. Please check if the pathway names match exactly.")

        # Step 3: Create detailed DataFrame
        detailed_df = build_detailed_repair_df(repair_pathways_df)
        
        # Step 4: Create summary DataFrame
        summary_df = build_summary_repair_df(detailed_df)

        return detailed_df, summary_df

    except NotFoundException as e:
        raise e
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing repair pathway data: {str(e)}")
