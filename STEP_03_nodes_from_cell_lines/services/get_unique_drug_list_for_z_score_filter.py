#create function that reads the processed_gdsc_data.csv file and returns the unique list of drugs for a given z-score value

from STEP_03_nodes_from_cell_lines.services.Cell_lines_nodes_extraction import read_cell_lines_file_as_df
from enums import CancerTypeEnum
from utilities.custom_exceptions import NotFoundException
from fastapi import HTTPException


def get_unique_drug_list_for_z_score_filter(cancer_type: CancerTypeEnum, z_score: float) -> list[str]:
    """
    Read the processed_gdsc_data.csv file and return the unique list of drugs for a given z-score value
    
    Args:
        cancer_type (CancerTypeEnum): The type of cancer to filter by
        z_score (float): The z-score threshold to filter by
        
    Returns:
        list: List of unique drug names
        
    Raises:
        NotFoundException: If no drugs are found for the given filters
        HTTPException: If there's an error processing the data
    """
    try:
        #read the processed_gdsc_data.csv file
        df = read_cell_lines_file_as_df()
        
        # Filter by cancer type
        df = df[df['Cancer Type'] == cancer_type.value]
        if df.empty:
            raise NotFoundException(detail=f"No data found for cancer type: {cancer_type.value}")
            
        # Filter by z-score
        df = df[df['Z-score'] <= z_score]
        if df.empty:
            raise NotFoundException(detail=f"No drugs found for cancer type {cancer_type.value} with z-score threshold {z_score}")
            
        # Get unique drug list
        unique_drug_list = df['DRUG_NAME'].dropna().str.split('[,;]').explode().str.strip().unique().tolist()
        
        # Check if any drugs were found
        if not unique_drug_list:
            raise NotFoundException(detail=f"No valid drugs found for cancer type {cancer_type.value} with z-score threshold {z_score}")
            
        return unique_drug_list
        
    except NotFoundException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing cell lines data: {str(e)}")

