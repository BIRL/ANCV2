import os
import pandas as pd
import requests
from fastapi import HTTPException
from enums import CancerTypeEnum
from file_paths_enum import file_paths, SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
from utilities.custom_exceptions import NotFoundException

def acquire_frequently_mutated_nodes(cancer_type: CancerTypeEnum):
    """
    Fetches mutational frequency data for the specified cancer type from a TSV file,
    generates detailed and summary DataFrames, and returns them.

    Args:
        cancer_type (CancerTypeEnum): The cancer type.

    Returns:
        tuple: Detailed and summary DataFrames.
    """
    try:
        # Get the file path and search for the TSV file
        mutational_frequency_base_dir = SUPABASE_FOLDER_PATHS.GDC_MUTATIONAL_FREQUENCY_FILES_BASE_DIR.value
        files = supabase_storage.search_file_in_dir(
            SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            mutational_frequency_base_dir,
            f"{cancer_type.value}.tsv"
        )
        
        if not files:
            raise HTTPException(status_code=404, detail=f"No mutational frequency file found for cancer type: {cancer_type.value}")
        
        # Get the file URL
        mut_freq_file_path = os.path.join(mutational_frequency_base_dir, files[0]['name'])
        mut_freq_file_url = supabase_storage.get_public_url_for_file(
            SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            mut_freq_file_path
        )
        
        # Read the TSV file directly from the URL
        detailed_df = pd.read_csv(
            mut_freq_file_url, 
            sep='\t',
            storage_options={'User-Agent': 'Mozilla/5.0'}
        )

        if detailed_df.empty:
            raise NotFoundException(
                detail="No mutational frequency data found for the selected cancer type"
            )

        # Generate summary DataFrame
        summary_df = pd.DataFrame()
        summary_df['Node List'] = detailed_df['symbol']
        summary_df['Source'] = 'GDC_Mutational_Frequency'

        return detailed_df, summary_df
    

    except NotFoundException as not_found_exception:
        raise not_found_exception
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing mutational frequency data: {str(e)}")

def get_mutational_frequency_file_for_cancer(cancer_type):
    """
    Gets mutational frequency file for a specific cancer type from Supabase storage.
    
    Args:
        cancer_type: The cancer type enum value
    """
    try:
        # Get the directory path for mutational frequency files
        mutational_freq_dir = SUPABASE_FOLDER_PATHS.GDC_MUTATIONAL_FREQUENCY_FILES_BASE_DIR.value
        
        # Search for the TSV file matching the cancer type
        files = supabase_storage.search_file_in_dir(
            SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            mutational_freq_dir,
            f"{cancer_type.value}.tsv"
        )
        
        if not files:
            raise FileNotFoundError(f"No mutational frequency file found for cancer type {cancer_type.value}")
            
        # Get the file path and URL
        file = files[0]  # Get the first (and should be only) matching file
        file_path = os.path.join(mutational_freq_dir, file['name'])
        file_url = supabase_storage.get_public_url_for_file(
            SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            file_path
        )
        
        return file_url, file_path
            
    except Exception as e:
        raise RuntimeError(f"Error getting mutational frequency file for {cancer_type.value}: {e}")
