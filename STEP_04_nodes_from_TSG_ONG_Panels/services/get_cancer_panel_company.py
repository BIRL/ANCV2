# Functions to retrieve and filter cancer panel companies based on cancer type

from fastapi import HTTPException
import pandas as pd
from typing import List
from enums import CancerTypeEnum
from utilities.custom_exceptions import NotFoundException
from STEP_04_nodes_from_TSG_ONG_Panels.services.get_cancer_specific_panels import read_panels_file_as_df


def filter_cancer_panels_by_cancer_type(df: pd.DataFrame, cancer_type: CancerTypeEnum) -> pd.DataFrame:
    """
    Filter cancer panels DataFrame by specified cancer type.
    
    This function filters a DataFrame of cancer panels to include only rows where the
    Cancer_Type column contains the specified cancer type. It handles case-insensitive
    matching and properly manages missing values.
    
    Args:
        df (pd.DataFrame): Input DataFrame containing cancer panel data.
                         Must have a 'Cancer_Type' column.
        cancer_type (CancerTypeEnum): The cancer type to filter by.
                                     Uses the enum value for consistent matching.
    
    Returns:
        pd.DataFrame: Filtered DataFrame containing only rows matching the specified cancer type.
                     Returns a copy to prevent modifying the original DataFrame.
    
    Raises:
        ValueError: If the required 'Cancer_Type' column is missing from the DataFrame.
        HTTPException (500): If an error occurs during the filtering process.
    """
    try:
        # Validate required column exists
        if 'Cancer_Type' not in df.columns:
            raise ValueError("Required column 'Cancer_Type' not found in DataFrame")
            
        # Filter by cancer type: check if the specified cancer type exists in the Cancer_Type column
        mask = df['Cancer_Type'].str.contains(cancer_type.value, case=False, na=False)
        filtered_df = pd.DataFrame(df[mask].copy())
        
        # Check if any matches were found
        if filtered_df.empty:
            raise NotFoundException(detail=f"No cancer panels found for cancer type: {cancer_type.value}")
            
        return filtered_df
        
    except NotFoundException as nf:
        raise nf
    except ValueError as ve:
        raise ve
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error filtering cancer panels by cancer type: {str(e)}"
        )


def get_cancer_panel_company(cancer_type: CancerTypeEnum) -> List[str]:
    """
    Retrieve unique cancer panel companies for a specific cancer type.
    
    This function reads the cancer panel data and returns a list of unique companies
    that provide panels for the specified cancer type. It handles data loading,
    filtering, and extraction of unique company names.
    
    Args:
        cancer_type (CancerTypeEnum): The cancer type to get panel companies for.
                                     Uses enum to ensure valid cancer type values.
    
    Returns:
        List[str]: List of unique company names that provide panels for the specified cancer type.
                  Empty list if no companies are found.
    
    Raises:
        NotFoundException: If no panels are found for the specified cancer type.
        HTTPException (500): If an error occurs during data processing or file reading.
    """
    try:
        # Get the cancer panel data
        cancer_panel_df = read_panels_file_as_df()
        
        # Validate DataFrame is not empty
        if cancer_panel_df.empty:
            raise NotFoundException(detail="No cancer panel data found")
            
        # Filter for specific cancer type
        filtered_df = filter_cancer_panels_by_cancer_type(cancer_panel_df, cancer_type)
        
        # Extract and validate company column
        if 'Cancer_Panel_Company' not in filtered_df.columns:
            raise ValueError("Required column 'Cancer_Panel_Company' not found in DataFrame")
            
        # Get unique companies
        unique_companies = filtered_df['Cancer_Panel_Company'].unique()
        
        # Convert to list and return
        return list(unique_companies)

    except NotFoundException as nf:
        raise nf
    except ValueError as ve:
        raise ve
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting cancer panel companies: {str(e)}"
        )