import os
from typing import Optional, Tuple, List
import pandas as pd
from fastapi import HTTPException
from enums import CancerTypeEnum
from supabase_services import supabase_storage
from utilities.custom_exceptions import NoNodeFoundException, NotFoundException
from utils import clean_dataframe_spaces, read_and_clean_csv
from file_paths_enum import file_paths, SUPABASE_FOLDER_PATHS
from STEP_04_nodes_from_TSG_ONG_Panels.services.process_node_names import process_node_name


def read_panels_file_as_df() -> pd.DataFrame:
    """
    Reads and processes the cancer panels CSV file from storage.
    
    Returns:
        pd.DataFrame: DataFrame containing cancer panels data. Returns empty DataFrame if no data found.
        
    Raises:
        HTTPException: If file not found or other errors occur during processing.
    """
    try:
        # Get the folder path and filename
        panels_folder = SUPABASE_FOLDER_PATHS.TSG_ONG_DRIVER_PANELS_FILES.value
        panels_file_name = "Cancer_Panels_v1.csv"

        if not panels_file_name:
            raise HTTPException(status_code=404, detail="Cancer Panels file not found")

        # Construct full file path
        file_path = os.path.join(panels_folder, panels_file_name)
                
        # Read CSV file from storage into DataFrame        
        cancer_panels_df = supabase_storage.read_as_pd_df(
            bucket_name=SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            file_path=file_path
        )

        # Return empty DataFrame if no data found
        if cancer_panels_df.empty:
            return pd.DataFrame()
            
        #clean the dataframe
        cancer_panels_df = clean_dataframe_spaces(cancer_panels_df) 

        return cancer_panels_df
            
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error reading cancer panels file: {str(e)}"
        )


def process_panels_df_to_detailed(
    cancer_type: CancerTypeEnum, 
    df: pd.DataFrame, 
    company_names: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Process panels DataFrame to filter by cancer type and company name.
    
    Args:
        cancer_type (CancerTypeEnum): Enum specifying the cancer type to filter by
        df (pd.DataFrame): Input DataFrame containing cancer panels data
        company_names (Optional[List[str]]): List of company names to filter by. 
                                           If None, returns data for all companies.
        
    Returns:
        pd.DataFrame: DataFrame filtered by:
                     - Specified cancer type
                     - Specified companies (if provided)
        
    Raises:
        NoNodeFoundException: If no panels found for cancer type or companies
        Exception: If an error occurs while processing the panels data
    """
    try:
        # Drop unnamed columns from extra delimiters
        df = pd.DataFrame(df.loc[:, ~df.columns.str.contains('^Unnamed')])
        
        # Validate required columns exist
        required_columns = ['Cancer_Type', 'Cancer_Panel_Company', 'Node_List']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"Required columns missing from DataFrame: {', '.join(missing_columns)}")
        
        # Normalize spacing in Cancer_Type values
        df['Cancer_Type'] = df['Cancer_Type'].str.replace(r"\s*/\s*", "/", regex=True)
        
        # Get the cancer type value, handling both string and enum inputs
        cancer_type_value = cancer_type.value if hasattr(cancer_type, 'value') else str(cancer_type)
        
        # Filter for specified cancer type
        cancer_mask = df['Cancer_Type'].str.contains(cancer_type_value, case=False, na=False)
        filtered_df = pd.DataFrame(df[cancer_mask])
        
        if filtered_df.empty:
            raise ValueError(f"No panels found for the specified cancer type: {cancer_type_value}. "
                           f"Please check your input or select a different cancer type.")

        # Filter by company names if provided
        if company_names:
            company_mask = filtered_df['Cancer_Panel_Company'].isin(company_names)
            filtered_df = pd.DataFrame(filtered_df[company_mask])
            
            if filtered_df.empty:
                raise NoNodeFoundException(
                    detail=f"No panels found for the specified companies: {', '.join(company_names)}"
                )
                
        # Fill missing values in all columns
        filtered_df = filtered_df.fillna("No Information")

        if filtered_df.empty:
            raise NoNodeFoundException(
                detail=f"No cancer panels found for the selected criteria {cancer_type.value} - {company_names}"
            )
            
        return filtered_df

    except NoNodeFoundException as no_node_found_exception:
        raise no_node_found_exception
    except Exception as e:
        raise Exception(f"Error processing panels data: {str(e)}")


def create_summary_df(filtered_df: pd.DataFrame) -> pd.DataFrame:
    """
    Create summary DataFrame by processing node names and grouping sources.
    The original node lists are processed to extract individual nodes, but the input DataFrame is not modified.
    
    Args:
        filtered_df: Input DataFrame with original Node_List column
        
    Returns:
        pd.DataFrame: Summary DataFrame with processed nodes and combined sources
    """
    try:
        # Process each Node_List to get individual nodes
        all_nodes = []
        for _, row in filtered_df.iterrows():
            nodes = process_node_name(str(row['Node_List']))
            for node in nodes:
                all_nodes.append({
                    'Node_List': node,
                    'Cancer_Panel_Company': row['Cancer_Panel_Company']
                })
        
        if not all_nodes:
            raise NotFoundException(detail="No valid nodes found after processing")
        
        # Create DataFrame from processed nodes
        nodes_df = pd.DataFrame(all_nodes)
        
        # Group by Node_List and combine Cancer_Panel_Company values
        summary_df = (nodes_df.groupby('Node_List')
                     .agg({'Cancer_Panel_Company': lambda x: ', '.join(sorted(set(x)))})
                     .reset_index()
                     .rename(columns={'Cancer_Panel_Company': 'Source'})
                     .sort_values('Node_List'))
                     
        return summary_df
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating summary: {str(e)}")


def get_cancer_specific_panels(cancer_type: CancerTypeEnum, company_names: Optional[List[str]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Get cancer specific panels data and summary for a given cancer type.
    
    Args:
        cancer_type: Enum specifying the cancer type to filter by
        company_names: Optional list of company names to filter by. If None, returns data for all companies.
        
    Returns:
        Tuple containing:
        - filtered_df: DataFrame with original node lists, filtered by cancer type and company
        - summary_df: DataFrame with processed nodes and combined sources
    """
    try:
        df = read_panels_file_as_df()
        filtered_df = process_panels_df_to_detailed(cancer_type, df, company_names)
        summary_df = create_summary_df(filtered_df)
        return filtered_df, summary_df
        
    except NoNodeFoundException as no_node_found_exception:
        raise no_node_found_exception
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
