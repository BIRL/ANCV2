import logging
import os

import pandas as pd
from STEP_01_nodes_from_GDC_DEGs.schemas.GDC_DEGs_nodes_ext_req_schema import BooleanModelingProjects, DegsProjectsWithCounts
from enums import CancerTypeEnum
from file_paths_enum import SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
import requests
import io



def get_projects_for_boolean_modeling(cancer_type: CancerTypeEnum) -> list[BooleanModelingProjects]:
    """
    Lists project folders within a specified cancer type directory in Supabase Storage.
    Uses SUPABASE_FILE_PATHS enum to construct the correct path in the storage bucket.

    Args:
        cancer_type (str): The cancer type value (e.g., "Adrenal Gland")

    Returns:
        list[BooleanModelingProjects]: A list of project folders within the specified cancer type directory
    """
    try:
        # Use the enum to get the bucket name and base directory path
        bucket_name = SUPABASE_FOLDER_PATHS.FILES_BUCKET
        base_dir = SUPABASE_FOLDER_PATHS.GDC_DATA_FILES_EXTRACTED
        directory_path = os.path.join(base_dir.value, cancer_type)

        #Search for sample sheet file in the directory
        sample_sheet_file = supabase_storage.search_file_in_dir(bucket_name.value, directory_path, "sample_sheet")
        sample_sheet_file_path = os.path.join(directory_path, sample_sheet_file[0]['name'])

        #Get sample sheet public url
        sample_sheet_file_url = supabase_storage.get_public_url_for_file(bucket_name.value, sample_sheet_file_path)

        #Read sample sheet file
        sample_sheet_df = pd.read_csv(sample_sheet_file_url,sep='\t',storage_options={'User-Agent':'Mozilla/5.0'})

        #Group by project_id and tumor_samples where tumor_samples is Primary Tumor or Primary Blood Type
        tumor_samples_df = pd.DataFrame()
        if cancer_type == CancerTypeEnum.bone_marrow_and_blood:
            tumor_sample_types = ["Primary Blood Derived Cancer - Bone Marrow", "Primary Blood Derived Cancer - Peripheral Blood"]
        else:
            tumor_sample_types = ["Primary Tumor"]
        tumor_samples_df = sample_sheet_df[sample_sheet_df['Sample Type'].isin(tumor_sample_types)]

        #list all files in the cancer type directory
        all_files_in_cancer_type_dir = supabase_storage.list_all_files_in_a_directory(bucket_name.value, directory_path)
        all_files_in_cancer_type_dir = [file['name'] for file in all_files_in_cancer_type_dir]

        #Remove the missing files from tumor_samples_df
        tumor_samples_df = tumor_samples_df[tumor_samples_df['File Name'].isin(all_files_in_cancer_type_dir)]

        #Group by project_id and count the number of tumor samples
        tumor_samples_df = tumor_samples_df.groupby('Project ID')['Project ID'].agg(['count']).reset_index()
        tumor_samples_df.columns = ['project_id', 'count']

        #Create a list of BooleanModelingProjects
        boolean_modeling_projects = []

        #Iterate through the tumor_samples_df and create a BooleanModelingProjects object for each project_id
        for _, row in tumor_samples_df.iterrows():
            boolean_modeling_projects.append(BooleanModelingProjects(project_id=row['project_id'], tumor_samples=row['count']))

        #Return list of BooleanModelingProjects
        return boolean_modeling_projects

    except Exception as e:
        raise Exception(f"Error listing project folders in Supabase: {e}")
        

def get_projects_for_degs(cancer_type: CancerTypeEnum) -> list[DegsProjectsWithCounts]:
    """
    Lists project folders within a specified cancer type directory in Supabase Storage.
    Uses SUPABASE_FILE_PATHS enum to construct the correct path in the storage bucket.

    Args:
        cancer_type (str): The cancer type value (e.g., "Adrenal Gland")

    Returns:
        list[str]: A list of project folder names within the specified cancer type directory
                  (e.g., ["Project_TCGA-PCPG"])

    Raises:
        Exception: If there's an error listing project folders from Supabase storage
    """
    try:
        # Use the enum to get the bucket name and base directory path
        bucket_name = SUPABASE_FOLDER_PATHS.FILES_BUCKET.value
        base_dir = SUPABASE_FOLDER_PATHS.GDC_PROCESSED_FILES_BASE_DIR.value
        directory_path = os.path.join(base_dir, cancer_type)
        
        # List items in the specified directory
        dir_items = supabase_storage.list_all_files_in_a_directory(bucket_name, directory_path)

        # Extract project names directly from the response
        project_folders = [item['name'] for item in dir_items]

        project_folders_with_sample_counts = []
        for project_folder in project_folders:
            sample_counts = get_degs_project_sample_counts(bucket_name, directory_path, project_folder)
            project_folders_with_sample_counts.append(sample_counts)
       
        return project_folders_with_sample_counts
    except Exception as e:
        raise Exception(f"Error listing project folders in Supabase: {e}")

def get_degs_project_sample_counts(bucket_name: str, directory_path: str, project_folder: str) -> DegsProjectsWithCounts:
    """
    Retrieves sample counts for a specific project folder in Supabase Storage.
    Counts the number of tumor and control samples from the metadata file.

    Args:
        bucket_name (str): The name of the bucket in Supabase storage
        directory_path (str): The path to the directory containing project folders
        project_folder (str): The name of the project folder to retrieve sample counts for

    Returns:
        ProjectWithSampleCounts: Object containing project_id and counts of tumor and control samples
    """
    try:
        # Read metadata file in project folder
        project_folder_path = os.path.join(directory_path, project_folder)
        metadata_file = supabase_storage.search_file_in_dir(bucket_name, project_folder_path, "metadata.csv")
        
        # Add check for empty results
        if not metadata_file:
            raise Exception(f"No metadata.csv file found in project folder {project_folder}")
        
        # Extract just the file path from the metadata object
        metadata_file_path = metadata_file[0]['name'] if isinstance(metadata_file, list) else metadata_file['name']
        full_file_path = os.path.join(project_folder_path, metadata_file_path)
        metadata_file_url = supabase_storage.get_public_url_for_file(bucket_name, full_file_path)

        metadata_df = pd.read_csv(metadata_file_url, storage_options={'User-Agent':'Mozilla/5.0'})
        


        # Count tumor and control samples
        tumor_samples = metadata_df[metadata_df['Group'] == 'tumor'].shape[0]
        normal_samples = metadata_df[metadata_df['Group'] == 'control'].shape[0]

        return DegsProjectsWithCounts(
            project_id=project_folder, 
            tumor_samples=tumor_samples, 
            normal_samples=normal_samples
        )
    except requests.RequestException as e:
        raise Exception(f"Error downloading metadata file for project {project_folder}: {e}")
    except pd.errors.EmptyDataError:
        raise Exception(f"Metadata file for project {project_folder} is empty")
    except Exception as e:
        raise Exception(f"Error getting sample counts for project {project_folder}: {e}")

