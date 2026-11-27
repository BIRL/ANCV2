#function that creates a list of drugs for a given cancer type and therapy category

import pandas as pd
from STEP_02_nodes_from_therapeutics.services.Approved_drugs_and_Clinical_trials.therapeutically_targetable_nodes_extraction import (
    get_fda_approved_drugs,
    read_clinical_trial_drugs_file_as_df,
    PHASE_MAPPING
)
from enums import CancerTypeEnum
from STEP_02_nodes_from_therapeutics.services.enums import ClinicalTrialPhaseEnum
from typing import List


#not using this file for the time being - this was created to provide the options for all drugs included in the clincial trials for each cancer type at the front-end


def filter_clinical_trial_related_drugs_by_cancer_type(df: pd.DataFrame, cancer_type: CancerTypeEnum) -> pd.DataFrame:
    """
    Filter trial based drugs DataFrame by cancer type.
    
    Args:
        df (pd.DataFrame): DataFrame containing trial based drugs data
        cancer_type (CancerTypeEnum): The specific cancer type to filter by
        
    Returns:
        pd.DataFrame: Filtered DataFrame containing drugs approved for the specified cancer type
        
    Raises:
        Exception: If an error occurs during filtering
    """
    try:
        # Filter by cancer type: check if the specified cancer type exists in the Cancer Type column
        # Handle cases where multiple cancer types are separated by '/' or ', '
        mask = df['Cancer Type'].str.replace('/', ',').str.contains(cancer_type.value, na=False)
        return pd.DataFrame(df[mask].copy())
    except Exception as e:
        raise Exception(f"Error filtering clinical trial drugs by cancer type: {str(e)}")
    
def filter_clinical_trial_related_drugs_by_trial_phase(df: pd.DataFrame, trial_phase: ClinicalTrialPhaseEnum) -> pd.DataFrame:
    """
    Filter clinical trial drugs DataFrame by a specified trial phase.

    This function:
    - Splits comma-separated phases in each row
    - Matches the selected trial phase even if part of a list
    - Ensures PHASE1 and EARLY_PHASE1 are treated distinctly

    Args:
        df (pd.DataFrame): Clinical trial drug data
        trial_phase (ClinicalTrialPhaseEnum): Enum for the trial phase to filter (e.g., PHASE1, PHASE2)

    Returns:
        pd.DataFrame: Subset of rows containing the specified trial phase

    Raises:
        Exception: On failure of filtering logic

    Examples:
        - "PHASE1,PHASE2" ➝ included in both Phase 1 and Phase 2
        - "EARLY_PHASE1" ➝ only included when filtering for Early Phase 1, not Phase 1
    """
    try:
        # Translate enum value to standardized internal string
        phase_value = PHASE_MAPPING.get(trial_phase.value, trial_phase.value)

        # Define condition specifically for PHASE1 to exclude EARLY_PHASE1
        def check_phase1(x: str) -> bool:
            phases = [p.strip() for p in str(x).split(',') if p.strip()]
            return "PHASE1" in phases and "EARLY_PHASE1" not in phases

        # Define condition for all other trial phases
        def check_other_phase(x: str, target_phase: str) -> bool:
            phases = [p.strip() for p in str(x).split(',') if p.strip()]
            return target_phase in phases

        # Apply appropriate filtering condition
        if phase_value == "PHASE1":
            mask = df["Clinical Trial Phase"].apply(check_phase1)
        else:
            mask = df["Clinical Trial Phase"].apply(lambda x: check_other_phase(x, phase_value))

        # Return filtered DataFrame
        return pd.DataFrame(df[mask].copy())

    except Exception as e:
        raise Exception(f"Error filtering clinical trial drugs by trial phase: {str(e)}")


def get_trial_based_therapies_with_related_drugs(cancer_type: CancerTypeEnum) -> List[dict]:
    """
    Get trial based therapies with related drugs for a given cancer type.
    
    This function reads the clinical trial drugs data and filters it based on the specified
    cancer type, then categorizes drugs by trial phase to return a comprehensive list
    of therapies with their associated drug names.
    
    Args:
        cancer_type (CancerTypeEnum): The specific cancer type to filter by
        
    Returns:
        List[dict]: List of dictionaries containing therapy categories and their associated drug names.
                   Each dictionary has keys: "trial_phase" and "drug_names"
        
    Raises:
        Exception: If an error occurs while reading data or filtering drugs
    """
    try:
        # Initialize list to store therapies with their related drugs
        trial_based_therapies_with_related_drugs = []

        # Read the clinical trial drugs data from file
        df = read_clinical_trial_drugs_file_as_df()

        # Filter data frame for the specified cancer type
        filtered_df = filter_clinical_trial_related_drugs_by_cancer_type(df, cancer_type)

        # Iterate through all trial based phases and filter drugs for each phase
        for trial_phase in ClinicalTrialPhaseEnum:
            # Filter the cancer-specific drugs by trial phase
            trial_phase_filtered_df = filter_clinical_trial_related_drugs_by_trial_phase(filtered_df, trial_phase)

            # Check if any drugs exist for this trial phase
            if trial_phase_filtered_df.empty:
                # No drugs found for this trial phase
                trial_based_therapies_with_related_drugs.append({"trial_phase": trial_phase.value, "drug_names": []})
            else:
                # Extract unique drug names for this trial phase
                unique_drug_names = trial_phase_filtered_df['Drug Name'].unique().tolist()
                trial_based_therapies_with_related_drugs.append({"trial_phase": trial_phase.value, "drug_names": unique_drug_names})

        return trial_based_therapies_with_related_drugs
    except Exception as e:
        raise Exception(f"Error getting trial based therapies with related drugs: {str(e)}")


