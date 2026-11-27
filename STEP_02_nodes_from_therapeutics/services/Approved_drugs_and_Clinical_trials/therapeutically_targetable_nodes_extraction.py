from fastapi import HTTPException
import pandas as pd
import os
from typing import Tuple, List, Dict, Set, Optional
from STEP_02_nodes_from_therapeutics.schemas.therapeutics_nodes_ext_req_schema import FDATherapyWithRelatedDrugs
from enums import CancerTypeEnum
from STEP_02_nodes_from_therapeutics.services.enums import ClinicalTrialPhaseEnum
from supabase_services import supabase_storage
from utilities.custom_exceptions import NoNodeFoundException, NotFoundException
from utils import remove_no_info_in_df
from file_paths_enum import SUPABASE_FOLDER_PATHS

# Module-level constants
NODE_SOURCES = {
    'Drug Targets TTD': 'TTD',
    'Drug Targets DrugBank': 'DrugBank',
    'Drug Targets PanDrugs': 'PanDrugs'
}

PHASE_MAPPING = {
    "Early Phase 1": "EARLY_PHASE1",
    "Phase 1": "PHASE1",
    "Phase 2": "PHASE2", 
    "Phase 3": "PHASE3",
    "Phase 4": "PHASE4"
}

def read_fda_approved_drugs_file_as_df() -> pd.DataFrame:
    """Load and clean the therapeutics dataframe"""
    try:
        therapeutics_folder = SUPABASE_FOLDER_PATHS.THERAPEUTICS_DRUG_FILE.value
        therapeutics_drug_file_name = "final_aggregated_drug_data - FDA_Approved.csv"

        if not therapeutics_drug_file_name:
            raise HTTPException(status_code=404, detail="Therapeutics drug file not found")

        file_path = os.path.join(therapeutics_folder, therapeutics_drug_file_name)
        
        drugs_data_df = supabase_storage.read_as_pd_df(
            bucket_name=SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            file_path=file_path
        )

        if drugs_data_df.empty:
            return pd.DataFrame()
    
        drugs_data_df = remove_no_info_in_df(drugs_data_df)

        # Ensure all columns in COLUMN_ORDER exist in the DataFrame
        # missing_cols = [col for col in COLUMN_ORDER if col not in drugs_data_df.columns]
        # if missing_cols:
        #     raise HTTPException(status_code=500, detail=f"Missing columns in DataFrame: {missing_cols}")
        return drugs_data_df
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading data: {str(e)}")

def read_clinical_trial_drugs_file_as_df() -> pd.DataFrame:
    """Load and clean the clinical trial drugs dataframe"""
    try:
        therapeutics_folder = SUPABASE_FOLDER_PATHS.THERAPEUTICS_DRUG_FILE.value
        therapeutics_drug_file_name = "final_aggregated_drug_data - Clinical_Trials.csv"

        if not therapeutics_drug_file_name:
            raise HTTPException(status_code=404, detail="Therapeutics drug file not found")

        file_path = os.path.join(therapeutics_folder, therapeutics_drug_file_name)
        
        drugs_data_df = supabase_storage.read_as_pd_df(
            bucket_name=SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            file_path=file_path
        )

        if drugs_data_df.empty:
            return pd.DataFrame()
    
        drugs_data_df = remove_no_info_in_df(drugs_data_df)
        return drugs_data_df
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading data: {str(e)}")

def create_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate a summary DataFrame that maps nodes to their data sources.
    """
    try:
        node_source_map: Dict[str, Set[str]] = {}
        
        for idx in range(len(df)):
            row = df.iloc[idx]
            for col, source in NODE_SOURCES.items():
                if isinstance(row[col], str) and row[col].strip():
                    nodes = [node.strip() for node in row[col].split(',')]
                    for node in nodes:
                        # Skip empty nodes and 'not found'
                        if not node or node.lower() == "not found":
                            continue
                        if node not in node_source_map:
                            node_source_map[node] = set()
                        node_source_map[node].add(source)
        
        summary_data = [
            {
                'Node List': node, 
                'Node Source': ', '.join(sorted(sources))
            }
            for node, sources in sorted(node_source_map.items())
            if node and node.strip()
        ]
        
        return pd.DataFrame(summary_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating summary: {str(e)}")






#--------------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------------
def get_fda_approved_drugs(
    df: pd.DataFrame,
    cancer_type: str,
    categories: List[str],
    drug_names: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Filter FDA approved drugs based on cancer type, therapy categories, and optionally specific drug names.
    
    Args:
        df: DataFrame containing drug information with columns:
            - Cancer Type: cancer types the drug is approved for
            - Drug Category: drug therapy category (e.g., Chemotherapy, Targeted Therapy)
            - Drug Name: name of the drug
        cancer_type: Specific cancer type to filter for (e.g., "LUNG_CANCER")
        categories: List of therapy categories to include (e.g., ["Chemotherapy", "Targeted Therapy"])
        drug_names: Optional list of specific drug names to filter for
    
    Returns:
        DataFrame containing filtered drugs matching all specified criteria
    """
    try:
        # Step 1: Filter by FDA approval status
        filtered_df = df[df['FDA approval status'] == 'Y']
        
        # Step 2: Filter by cancer type
        # Replace '/' with ',' and split into list for consistent separation
        cancer_types = pd.Series(filtered_df['Cancer Type']).str.replace('/', ',')
        filtered_df = filtered_df[cancer_types.str.contains(cancer_type, na=False)]
        
        # Step 3: Filter by therapy categories if provided
        if categories and len(categories) > 0:
            category_matches = pd.Series(filtered_df['Drug Category']).apply(
                lambda x: any(cat in str(x) for cat in categories)
            )
            filtered_df = filtered_df[category_matches]
        
        # Step 4: Filter by specific drug names if provided
        if drug_names and len(drug_names) > 0:
            drug_matches = pd.Series(filtered_df['Drug Name']).isin(drug_names)
            filtered_df = filtered_df[drug_matches]
        
        return pd.DataFrame(filtered_df).reset_index(drop=True)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error filtering FDA approved drugs: {str(e)}"
        )
#--------------------------------------------------------------------------------------------------------------

def _process_fda_approved_drugs_internal(
    cancer_type: CancerTypeEnum,
    category_to_druglist: List[FDATherapyWithRelatedDrugs]
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Internal function to process FDA approved drugs request using FDATherapyWithRelatedDrugs schema.

    Raises:
        NoNodeFoundException: If no FDA approved drugs are found for the selected criteria
        Exception: If an error occurs while processing the FDA approved drugs request
    """
    try:
        base_df = read_fda_approved_drugs_file_as_df()
        all_filtered_dfs = []

        # Process each category and its drug list separately
        for therapy_category in category_to_druglist:
            try:
                category_value = therapy_category.fda_therapy.value
                drug_names = therapy_category.related_drugs if therapy_category.related_drugs else None

                filtered_df = get_fda_approved_drugs(
                    df=base_df,
                    cancer_type=cancer_type.value,
                    categories=[category_value],
                    drug_names=drug_names
                )
                if len(filtered_df.index) > 0:  # Safe way to check if DataFrame is not empty
                    all_filtered_dfs.append(filtered_df)
            except Exception as e:
                # Log the error and continue with next category
                print(f"Error processing category {therapy_category.fda_therapy}: {str(e)}")
                continue

        # Combine all filtered DataFrames
        if len(all_filtered_dfs) == 0:  # Safe way to check if list is empty
            raise NoNodeFoundException(
                detail=f"No FDA approved drugs found for the selected criteria {cancer_type.value} - {category_to_druglist}"
            )

        detailed_df = pd.concat(all_filtered_dfs, ignore_index=True).drop_duplicates()
        summary_df = create_summary(detailed_df)
        
        return detailed_df, summary_df

    except NoNodeFoundException as no_node_found_exception:
        raise no_node_found_exception
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing FDA approved drugs: {str(e)}")


def process_fda_approved_drugs_request(
    cancer_type: CancerTypeEnum,
    category_to_druglist: List[FDATherapyWithRelatedDrugs]
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Process FDA approved drugs request and return filtered data for each category and its drug list
    Returns:
        Tuple containing:
        - detailed_df: Detailed FDA approved drugs DataFrame
        - summary_df: Summary FDA approved drugs DataFrame
    """
    return _process_fda_approved_drugs_internal(cancer_type, category_to_druglist)
#--------------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------------







#--------------------------------------------------------------------------------------------------------------
#--------------------------------------------------------------------------------------------------------------
def get_clinical_trial_drugs(
    df: pd.DataFrame,
    cancer_type: str,
    phases: List[str],
) -> pd.DataFrame:
    """
    Filter clinical trial drugs based on cancer type, trial phases, and optionally specific drug names.
    """
    try:
        # Step 1: Filter by cancer type
        cancer_types = pd.Series(df['Cancer Type']).str.replace('/', ',')
        filtered_df = df[cancer_types.str.contains(cancer_type, na=False)]

        # Step 2: Filter by trial phases if provided
        if phases and len(phases) > 0:
            db_phases = [PHASE_MAPPING.get(phase, phase) for phase in phases]
            phase_matches = pd.Series(filtered_df['Clinical Trial Phase']).apply(
                lambda x: any(phase in [p.strip() for p in str(x).split(',')] for phase in db_phases)
            )
            filtered_df = filtered_df[phase_matches]

        return pd.DataFrame(filtered_df).reset_index(drop=True)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error filtering clinical trial drugs: {str(e)}"
        )

#--------------------------------------------------------------------------------------------------------------
def process_clinical_trials_drug_request(
    cancer_type: CancerTypeEnum,
    clinical_trial_phases: List[ClinicalTrialPhaseEnum]
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Process clinical trials request and return filtered data for each phase and its drug list.
    
    Args:
        cancer_type: Enum specifying the type of cancer to filter for
        clinical_trial_phases: List of clinical trial phases
            Each item contains:
            - clinical_trial_phase: The trial phase (e.g., PHASE1, PHASE2)
    
    Returns:
        Tuple containing:
        - detailed_df: Detailed clinical trials DataFrame with all matching drugs
        - summary_df: Summary DataFrame with unique drug targets and their sources
    
    Example:
        >>> process_clinical_trials_drug_request(
        ...     cancer_type=CancerTypeEnum.LUNG_CANCER,
        ...     clinical_trial_phases=[ClinicalTrialPhaseEnum.PHASE1, ClinicalTrialPhaseEnum.PHASE2]
        ... )
    """
    try:
        base_df = read_clinical_trial_drugs_file_as_df()
        all_filtered_dfs = []

        # Process each phase and its drug list separately
        for phase_info in clinical_trial_phases:
            try:
                filtered_df = get_clinical_trial_drugs(
                    df=base_df,
                    cancer_type=cancer_type.value,
                    phases=[phase_info.value],
                )
                if len(filtered_df.index) > 0:  # Safe way to check if DataFrame is not empty
                    all_filtered_dfs.append(filtered_df)
            except Exception as e:
                # Log the error and continue with next phase
                print(f"Error processing phase {phase_info.value}: {str(e)}")
                continue

        # Combine all filtered DataFrames
        if len(all_filtered_dfs) == 0:  # Safe way to check if list is empty
            raise NoNodeFoundException(
                detail=f"No clinical trial drugs found for the selected criteria {cancer_type.value} - {clinical_trial_phases}"
            )

        detailed_df = pd.concat(all_filtered_dfs, ignore_index=True).drop_duplicates()
        summary_df = create_summary(detailed_df)
        
        return detailed_df, summary_df

    except NoNodeFoundException as no_node_found_exception:
        raise no_node_found_exception
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing clinical trials: {str(e)}"
        )
#--------------------------------------------------------------------------------------------------------------






if __name__ == "__main__":
    try:
        print("Therapeutics nodes extraction module loaded successfully")
        print("This module provides functions for:")
        print("- Loading and cleaning therapeutics data")
        print("- Filtering FDA approved drugs")
        print("- Filtering clinical trial drugs")
        print("- Creating summary of targetable nodes")
    except Exception as e:
        print(f"Module initialization error: {str(e)}")