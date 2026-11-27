# Function that creates a list of drugs for a given cancer type and therapy category

import pandas as pd
from STEP_02_nodes_from_therapeutics.services.Approved_drugs_and_Clinical_trials.therapeutically_targetable_nodes_extraction import read_fda_approved_drugs_file_as_df
from enums import CancerTypeEnum
from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum
from typing import List, Dict

def filter_related_drugs_by_cancer_type(df: pd.DataFrame, cancer_type: CancerTypeEnum) -> pd.DataFrame:
    """
    Filter FDA approved drugs DataFrame by cancer type.
    
    Args:
        df (pd.DataFrame): DataFrame containing FDA approved drugs data
        cancer_type (CancerTypeEnum): The specific cancer type to filter by
        
    Returns:
        pd.DataFrame: Filtered DataFrame containing drugs approved for the specified cancer type
        
    Raises:
        Exception: If an error occurs during filtering
    """
    try:
        # Filter by cancer type in the new 'Cancer Type' column
        # Handle cases where multiple cancer types are separated by '/' or ', '
        mask = df['Cancer Type'].str.replace('/', ',').str.contains(cancer_type.value, na=False)
        return pd.DataFrame(df[mask].copy())
    except Exception as e:
        raise Exception(f"Error filtering FDA approved drugs by cancer type: {str(e)}")
    
def filter_related_drugs_by_therapy_category(df: pd.DataFrame, therapy_category: FDA_Therapy_Types_Enum) -> pd.DataFrame:
    """
    Filter FDA approved drugs DataFrame by therapy category.
    
    Args:
        df (pd.DataFrame): DataFrame containing FDA approved drugs data
        therapy_category (FDA_Therapy_Types_Enum): The therapy category to filter by
        
    Returns:
        pd.DataFrame: Filtered DataFrame containing drugs in the specified therapy category
        
    Raises:
        Exception: If an error occurs during filtering
    """
    try:
        if therapy_category.value == "Other Category":
            # For Unclassified, get drugs that don't match any other therapy category
            other_categories = [cat.value for cat in FDA_Therapy_Types_Enum if cat.value != "Other Category"]
            other_categories_pattern = '|'.join(other_categories)
            mask = ~df['Drug Category'].str.contains(other_categories_pattern, na=False)
        else:
            # For other categories, match the category value in the new 'Drug Category' column
            mask = df['Drug Category'].str.contains(therapy_category.value, na=False)
            
        return pd.DataFrame(df[mask].copy())
    except Exception as e:
        raise Exception(f"Error filtering FDA approved drugs by therapy category: {str(e)}")

def get_fda_therapies_with_related_drugs(cancer_type: CancerTypeEnum) -> List[Dict[str, any]]:
    """
    Get FDA therapies with related drugs for a given cancer type.
    
    This function reads the FDA approved drugs data and filters it based on the specified
    cancer type, then categorizes drugs by therapy type to return a comprehensive list
    of therapies with their associated drug names.
    
    Args:
        cancer_type (CancerTypeEnum): The specific cancer type to filter by
        
    Returns:
        List[dict]: List of dictionaries containing therapy categories and their associated drug names.
                   Each dictionary has keys: "therapy_category" and "drug_names"
        
    Raises:
        Exception: If an error occurs while reading data or filtering drugs
    """
    try:
        # Initialize list to store therapies with their related drugs
        therapies_with_related_drugs = []

        # Read the FDA approved drugs data from file
        df = read_fda_approved_drugs_file_as_df()

        # Filter only FDA approved drugs (FDA approval status = 'Y')
        df = df[df['FDA approval status'] == 'Y']

        # Filter data frame for the specified cancer type
        filtered_df = filter_related_drugs_by_cancer_type(df, cancer_type)

        # Iterate through all therapy categories and filter drugs for each category
        for therapy_category in FDA_Therapy_Types_Enum:
            # Filter the cancer-specific drugs by therapy category
            category_filtered_df = filter_related_drugs_by_therapy_category(filtered_df, therapy_category)

            # Check if any drugs exist for this therapy category
            if category_filtered_df.empty:
                # No drugs found for this therapy category
                therapies_with_related_drugs.append({
                    "therapy_category": therapy_category.value, 
                    "drug_names": []
                })
            else:
                # Extract unique drug names for this therapy category
                # Use the new 'Drug Name' column
                unique_drug_names = category_filtered_df['Drug Name'].unique().tolist()
                therapies_with_related_drugs.append({
                    "therapy_category": therapy_category.value, 
                    "drug_names": unique_drug_names
                })

        return therapies_with_related_drugs
    except Exception as e:
        raise Exception(f"Error getting FDA therapies with related drugs: {str(e)}")