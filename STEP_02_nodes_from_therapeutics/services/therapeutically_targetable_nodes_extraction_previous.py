import pandas as pd
from fastapi import HTTPException
import os
from typing import Tuple, List, Dict, Set, Optional
from STEP_02_nodes_from_therapeutics.schemas.therapeutics_nodes_ext_req_schema import ApprovedDruggableNodesRequest
from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum, ClinicalTrialPhaseEnum
from enums import CancerTypeEnum
from utilities.custom_exceptions import NotFoundException
from utils import remove_no_info_in_df
from file_paths_enum import file_paths

# Constants
NODE_SOURCES = {
    'DRUG_TARGET_TTD': 'TTD',
    'DRUG_TARGET_DRUGBANK': 'DrugBank',
    'DRUG_TARGET_PANDRUGS': 'PanDrugs'
}

PHASE_MAPPING = {
    "Early Phase I": "EARLY PHASE1",
    "Phase I": "PHASE1",
    "Phase II": "PHASE2", 
    "Phase III": "PHASE3",
    "Phase IV": "PHASE4"
}

COLUMN_ORDER = [
    'DRUG_NAME', 'CATEGORY', 'FDA_APPROVED_FOR_CANCER_TYPE',
    'CLINICAL_TRIAL_FOR_CANCER_TYPE', 'CLINICAL_TRIAL_PHASE',
    'SOURCE', 'DRUG_TARGET_PANDRUGS', 'DRUG_TARGET_TTD', 'DRUG_TARGET_DRUGBANK'
]

def load_and_clean_therapeutics_dataframe() -> pd.DataFrame:
    """Load and clean the therapeutics dataframe"""
    try:
        df = pd.read_csv(file_paths['therapeutics_drug_file'])
        df = remove_no_info_in_df(df)
        return df[COLUMN_ORDER]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading data: {str(e)}")

def get_fda_approved_drugs(df: pd.DataFrame, cancer_type: str, categories: List[str] = None) -> pd.DataFrame:
    """Filter FDA approved drugs by cancer type and categories"""
    try:
        # Base cancer type filter
        mask = df['FDA_APPROVED_FOR_CANCER_TYPE'].apply(
            lambda x: cancer_type in x.replace('/', ',').split(', ')
        )
        filtered_df = df[mask]
        
        # Category filter if provided
        if categories:
            category_mask = filtered_df['CATEGORY'].apply(
                lambda x: any(cat in x for cat in categories)
            )
            filtered_df = filtered_df[category_mask]
        
        return filtered_df
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error filtering FDA approved drugs: {str(e)}")

def get_clinical_trial_drugs(df: pd.DataFrame, cancer_type: str, phases: List[str] = None) -> pd.DataFrame:
    """Filter clinical trial drugs by cancer type and trial phases"""
    try:
        # Base cancer type filter
        mask = df['CLINICAL_TRIAL_FOR_CANCER_TYPE'].apply(
            lambda x: cancer_type in x.replace('/', ',').split(', ')
        )
        filtered_df = df[mask]
        
        # Phase filter if provided
        if phases:
            db_phases = [PHASE_MAPPING.get(phase, phase) for phase in phases]
            phase_mask = filtered_df['CLINICAL_TRIAL_PHASE'].apply(
                lambda x: any(phase in x.split(', ') for phase in db_phases)
            )
            filtered_df = filtered_df[phase_mask]
        
        return filtered_df
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error filtering clinical trial drugs: {str(e)}")

def create_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Generate summary from detailed DataFrame with individual nodes"""
    try:
        node_source_map: Dict[str, Set[str]] = {}
        
        # Process each row
        for _, row in df.iterrows():
            for col, source in NODE_SOURCES.items():
                if pd.notna(row[col]) and row[col]:
                    nodes = [node.strip() for node in str(row[col]).split(',')]
                    for node in nodes:
                        if node:
                            if node not in node_source_map:
                                node_source_map[node] = set()
                            node_source_map[node].add(source)
        
        # Convert to DataFrame format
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

def process_therapeutics_request(
    cancer_type: CancerTypeEnum,
    fda_approved_category: Optional[List[FDA_Therapy_Types_Enum]] = None,
    clinical_trial_phases: Optional[List[ClinicalTrialPhaseEnum]] = None
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Process therapeutics request and return filtered data"""
    try:
        base_df = load_and_clean_therapeutics_dataframe()
        
        # Process FDA approved drugs
        if fda_approved_category:
            fda_df = get_fda_approved_drugs(
                df=base_df,
                cancer_type=cancer_type.value,
                categories=[cat.value for cat in fda_approved_category]
            )
            if not fda_df.empty:
                return fda_df, create_summary(fda_df)
            else:
                raise NotFoundException(
                    detail="No FDA approved drugs found for the selected criteria"
                )
        
        # Process clinical trials
        if clinical_trial_phases:
            clinical_df = get_clinical_trial_drugs(
                df=base_df,
                cancer_type=cancer_type.value,
                phases=[phase.value for phase in clinical_trial_phases]
            )
            if not clinical_df.empty:
                return clinical_df, create_summary(clinical_df)
            else:
                raise NotFoundException(
                    detail="No clinical trial drugs found for the selected criteria"
                )
            
        raise HTTPException(
            status_code=400, 
            detail="Either FDA approved categories or clinical trial phases must be provided"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Processing failed: {str(e)}"
        )

def load_and_clean_dataframe(file_path: str) -> pd.DataFrame:
    """Load and clean the dataframe from the given file path"""
    try:
        df = pd.read_csv(file_path)
        # Remove any leading/trailing whitespace from column names
        df.columns = df.columns.str.strip()
        # Remove any leading/trailing whitespace from string values
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].str.strip()
        return df
    except Exception as e:
        raise Exception(f"Error loading or cleaning dataframe: {str(e)}")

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