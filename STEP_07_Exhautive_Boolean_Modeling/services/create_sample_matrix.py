from asyncio import tasks
import asyncio
import io
import traceback
import requests
import pandas as pd
import ray
from tqdm import tqdm
import time
from Ray_Cluster.ray_helper_functions import close_ray_cluster, init_ray_cluster
from STEP_07_Exhautive_Boolean_Modeling.services.enums import GDC_SampleTypes
from file_paths_enum import SUPABASE_FOLDER_PATHS
from supabase_services import supabase_storage
from utilities import utils
from utilities.pipeline_telemetry import log_checkpoint
from STEP_01_nodes_from_GDC_DEGs.services.Custom_Data.custom_upload_service import is_custom_project, boolean_matrix_for_project
from enums import CancerTypeEnum
import urllib.error




async def process_file(index, file_path) -> pd.DataFrame:
    # Read the TSV file
    file_data_df = (
        await utils.async_read_tsv_columns(  # Ensure this is an async function
            file_path=file_path,
            columns=["gene_name", "gene_type", "fpkm_unstranded"],
            skip_rows=1,
        )
    )

    # Filter only protein_coding gene_types
    file_data_df = file_data_df.loc[
        file_data_df["gene_type"] == "protein_coding",
        ["gene_name", "fpkm_unstranded"],
    ]

    file_data_df = file_data_df.rename(columns={"fpkm_unstranded": f"P_{index+1}"})

    return file_data_df

@ray.remote
def process_single_file(file_name: str, dir_path: str):
    """
    Process a single file in parallel.
    
    Args:
        file_name: Name of the file to process
        dir_path: Directory path where file is located
    """
    max_retries = 3
    retry_delay = 2  # starting delay in seconds
    
    for attempt in range(max_retries):
        try:
            # Read the TSV file using our helper function
            file_data_df = supabase_storage.read_as_pd_df(
                bucket_name="Files",
                file_path=f"{dir_path}/{file_name}",
                sep="\t",
                skiprows=1,
                usecols=["gene_name", "gene_type", "fpkm_unstranded"]
            )

            # Filter only protein_coding gene_types
            file_data_df = file_data_df.loc[
                file_data_df["gene_type"] == "protein_coding",
                ["gene_name", "fpkm_unstranded"],
            ]
            return {"args": {"file_name": file_name, "dir_path": dir_path}, "result": file_data_df}
        except Exception as e:
            if attempt < max_retries - 1:
                # Exponential backoff
                sleep_time = retry_delay * (2 ** attempt)
                #print(f"Attempt {attempt+1} failed for {file_name}. Retrying in {sleep_time}s. Error: {str(e)}")
                time.sleep(sleep_time)
            else:
                error_message =f"Error processing file {file_name} after {max_retries} attempts: {str(e)}"
                return {"args": {"file_name": file_name, "dir_path": dir_path}, "error": error_message}

@utils.log_execution_time(pipeline_step="11_sample_matrix_files")
async def process_sample_files(file_names_list: list[str], dir_path):
    try:
        sample_data_matrix = None
        all_files_in_dir = supabase_storage.list_all_files_in_a_directory("Files", dir_path)
        files_in_dir_names = [file["name"] for file in all_files_in_dir]
        # Map file_name -> dataframe; assemble in sheet order later (never use Ray completion order)
        results_by_file: dict[str, pd.DataFrame] = {}

        # Create list of files to process
        files_to_process = [
            file_name for file_name in file_names_list 
            if file_name in files_in_dir_names
        ]
        
        if not files_to_process:
            raise Exception("No valid files to process")

        # Setup progress tracking
        pbar = tqdm(total=len(files_to_process), dynamic_ncols=False, ncols=80, position=0)
        status_bar = tqdm(bar_format='{desc}', position=1, leave=True)    
        

        #Size of the batch to process
        batch_size = 500
        processed_files_count = 0
        files_failed_count = 0
        failed_files = []
        for i in range(0, len(files_to_process), batch_size):
            batch = files_to_process[i:i + batch_size]
            
            # Launch parallel tasks for the batch
            parallel_tasks = [
                process_single_file.remote(file_name, dir_path)
                for file_name in batch
            ]
            
            # Wait for all tasks in this batch to complete
            while parallel_tasks:
                done, parallel_tasks = ray.wait(parallel_tasks, num_returns=1)
                result = ray.get(done[0])
                
                if "result" in result:
                    results_by_file[result["args"]["file_name"]] = result["result"]
                    processed_files_count += 1
                else:
                    print(result["error"])
                    failed_files.append(result["args"]["file_name"])
                    files_failed_count += 1
                
                # Update status bars
                status = f"Files Processed: {processed_files_count}/{len(files_to_process)} | Files Failed: {files_failed_count}/{len(files_to_process)} | Time: {pbar.format_interval(pbar.last_print_t - pbar.start_t)}"
                status_bar.set_description_str(status)
                pbar.update(1)
        
        pbar.close()
        status_bar.close()

        if not results_by_file:
            raise Exception("No files were successfully processed")

        ordered_results = [results_by_file[name] for name in files_to_process if name in results_by_file]

        sample_data_matrix = ordered_results[0]["gene_name"].to_frame()

        fpkm_columns = [
            df["fpkm_unstranded"].rename(f"P_{i}")
            for i, df in enumerate(ordered_results)
        ]
        
        # Combine all columns at once using concat
        sample_data_matrix = pd.concat([sample_data_matrix] + fpkm_columns, axis=1)

        # Remove duplication gene names
        # Sum all values for that gene and keep the one with max sum
        sample_data_matrix = sample_data_matrix.copy()
        sample_data_matrix["RowSum"] = sample_data_matrix.iloc[:, 1:].sum(axis=1)
        sample_data_matrix = sample_data_matrix.loc[
            sample_data_matrix.groupby("gene_name")["RowSum"].idxmax()
        ]
        sample_data_matrix = sample_data_matrix.drop(columns=["RowSum"])
        sample_data_matrix = sample_data_matrix.reset_index(drop=True)

        # Transpose and setting genes as columns
        sample_data_matrix = sample_data_matrix.T
        sample_data_matrix.columns = sample_data_matrix.iloc[0]
        sample_data_matrix = sample_data_matrix[1:]

        return sample_data_matrix
    except Exception as e:
        # print the error message
        raise Exception(f"Error processing sample files: {e}")


@utils.log_execution_time(pipeline_step="11_sample_matrix")
async def create_sample_data_matrix(
    extracted_files_path: SUPABASE_FOLDER_PATHS, cancer_type: CancerTypeEnum, project_id: str
) -> pd.DataFrame:
    """
    Create a sample data matrix for a given cancer type and sample type
    """
    try:
        # User upload: build the matrix from the uploaded counts, no GDC files needed
        if is_custom_project(project_id):
            sample_data_matix = boolean_matrix_for_project(project_id)
            log_checkpoint(
                "11_sample_matrix",
                msg="sample_matrix_custom",
                samples=sample_data_matix.shape[0],
                genes=sample_data_matix.shape[1],
                project_id=project_id,
            )
            return sample_data_matix

        cancer_type_dir = f"{extracted_files_path.value}/{cancer_type.value}"
        list_of_files = supabase_storage.search_file_in_dir("Files",cancer_type_dir, "gdc_sample_sheet")
        
        sample_sheet_file_name = None
        if list_of_files:
            sample_sheet_file_name = list_of_files[0]["name"]

        if not sample_sheet_file_name:
            raise Exception("Sample sheet file not found")
        
        #read sample sheet form supabase storage
        sample_sheet_file_path = f"{cancer_type_dir}/{sample_sheet_file_name}"
        sample_sheet_df = supabase_storage.read_as_pd_df(
            bucket_name="Files",
            file_path=sample_sheet_file_path,
            sep="\t",
            storage_options={'User-Agent':'Mozilla/5.0'}
        )
        # sample_sheet_url = supabase_storage.get_public_url_for_file("Files", sample_sheet_file_path)

        # sample_sheet_df = pd.read_csv(sample_sheet_url, sep="\t", storage_options={'User-Agent':'Mozilla/5.0'})
        sample_sheet_df = sample_sheet_df[["File Name", "Sample Type", "Project ID"]]

        # extract sample type file ids
        if cancer_type == CancerTypeEnum.bone_marrow_and_blood:
            sample_types =["Primary Blood Derived Cancer - Bone Marrow", "Primary Blood Derived Cancer - Peripheral Blood"]
        else:
            sample_types =["Primary Tumor"]

        # Filter the sample sheet for the specified sample types
        sample_sheet_df = sample_sheet_df.loc[
            (sample_sheet_df["Sample Type"].isin(sample_types))
        ]

        # Filter the sample sheet for the specified project id
        sample_sheet_df = sample_sheet_df.loc[
            (sample_sheet_df["Project ID"] == project_id)
        ]

        # Get the list of file names
        file_names_list = sample_sheet_df["File Name"].tolist()

        log_checkpoint(
            "11_sample_matrix",
            msg="sample_matrix_start",
            files_to_process=len(file_names_list),
            project_id=project_id,
        )

        # Initialize ray cluster
        init_ray_cluster()
        sample_data_matix = await process_sample_files(
            file_names_list, cancer_type_dir
        )

        # Close ray cluster
        close_ray_cluster()

        log_checkpoint(
            "11_sample_matrix",
            msg="sample_matrix_complete",
            samples=sample_data_matix.shape[0],
            genes=sample_data_matix.shape[1],
        )

        return sample_data_matix
    except Exception as e:
        #print the error traceback line by line
        for line in traceback.format_exc().split("\n"):
            print(line)
        raise Exception(f"Error creating sample data matrix: {e}")

def create_sample_matrix(sample_data: list[dict]) -> pd.DataFrame:
    # Create a list to store individual protein columns
    protein_columns = []
    
    # Get the first sample to determine the protein count
    first_sample = sample_data[0]
    protein_count = len(first_sample["fpkm_unstranded"])
    
    # Process each sample
    for i in range(protein_count):
        protein_values = [sample["fpkm_unstranded"][i] for sample in sample_data]
        protein_columns.append(pd.Series(protein_values, name=f"P_{i}"))
    
    # Combine all columns at once using concat
    sample_data_matrix = pd.concat(protein_columns, axis=1)
    
    return sample_data_matrix

def read_tsv_columns(url):
    try:
        # Add timeout and retry logic
        for attempt in range(3):  # Try 3 times
            try:
                # Increase timeout to 30 seconds
                df = pd.read_csv(url, sep='\t', timeout=30)
                return df.columns.tolist()
            except urllib.error.HTTPError as e:
                if e.code == 524 and attempt < 2:  # If it's a timeout and not the last attempt
                    time.sleep(1)  # Wait 5 seconds before retrying
                    continue
                raise  # Re-raise if it's not a timeout or it's the last attempt
    except Exception as e:
        raise Exception(f"Error reading TSV columns after 3 attempts: {str(e)}")
