import os
from fastapi import HTTPException
import pandas as pd
from typing import List, Tuple
from STEP_04_nodes_from_TSG_ONG_Panels.services.enums import Signature_Gene_Types_Enum
from enums import CancerTypeEnum
from file_paths_enum import file_paths, SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
from utilities.custom_exceptions import NoNodeFoundException, NotFoundException

def process_tsg_ong_driver_genes(
    cancer_type: CancerTypeEnum,
    cancer_signature_genes: List[Signature_Gene_Types_Enum]
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Process the TSG, ONG, and Driver genes data based on cancer type and gene type.

    Args:
        cancer_type (CancerTypeEnum): The cancer type to filter by.
        cancer_signature_genes (List[GeneTypeEnum]): The list of gene types to filter by.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: (detailed_df, summary_df)

    Raises:
        NoNodeFoundException: If no records are found for the selected criteria
        Exception: If an error occurs while processing the TSG/ONG/Driver genes data
    """
    try:
        # Get the folder path
        tsg_ong_driver_panels_folder = SUPABASE_FOLDER_PATHS.TSG_ONG_DRIVER_PANELS_FILES.value

        # Search for the specific file in the folder
        file = supabase_storage.search_file_in_dir(
            SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            tsg_ong_driver_panels_folder,
            "TSG_ONG_Driver_data.csv"
        )
        if not file:
            raise Exception("TSG/ONG/Driver data file not found")

        # Get the file URL
        tsg_ong_driver_panels_file_path = os.path.join(tsg_ong_driver_panels_folder, file[0]['name'])
        tsg_ong_driver_panels_file_url = supabase_storage.get_public_url_for_file(
            SUPABASE_FOLDER_PATHS.FILES_BUCKET.value,
            tsg_ong_driver_panels_file_path
        )
        df = pd.read_csv(tsg_ong_driver_panels_file_url, storage_options={'User-Agent':'Mozilla/5.0'})
        
        # Direct filtering for detailed DataFrame
        mask = (df['TCGA_based_Cancer_Type'] == cancer_type.value) & \
               (df['Role'].isin([gene.value for gene in cancer_signature_genes]))
        detailed_df = df[mask].copy()

        if detailed_df.empty:
            raise NoNodeFoundException(
                detail=f"No records found for cancer type {cancer_type.value} - {cancer_signature_genes}"
            )

        # Create summary DataFrame with all sources for each gene
        summary_df = (
            detailed_df
            .groupby('Gene_Name')['Role']
            .apply(lambda roles: ','.join(sorted(set(f"{role}_CancerMine" for role in roles))))
            .reset_index()
            .rename(columns={'Gene_Name': 'Node List', 'Role': 'Source'})
        )

        return detailed_df, summary_df

    except NoNodeFoundException as no_node_found_exception:
        raise no_node_found_exception
    except Exception as e:
        raise RuntimeError(f"Error processing TSG/ONG/Driver genes: {str(e)}")
