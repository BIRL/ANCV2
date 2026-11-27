import os
import pandas as pd
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import List, Dict
from tqdm import tqdm
from enums import CancerTypeEnum
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.degs_analysis_helper_functions import is_valid_sample_type, check_normal_samples, check_tumor_samples, get_sample_pairs
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.directory_config import DirectoryConfig


def process_single_project(project_data: Dict) -> Dict:
    """Process a single project's data."""
    executor = None
    try:
        project_id = project_data['project_id']
        tumor_samples = project_data['tumor_samples']
        normal_samples = project_data['normal_samples']
        input_folder = project_data['input_folder']
        output_folder = project_data['output_folder']
        
        print(f"\nProcessing Project: {project_id}")
        
        # Check sample counts before doing any processing
        if len(tumor_samples) < 1 or len(normal_samples) < 1:
            return {
                "project_id": project_id,
                "status": "skipped",
                "message": f"Insufficient samples (tumor: {len(tumor_samples)}, normal: {len(normal_samples)})"
            }

        # Process samples in parallel
        executor = ProcessPoolExecutor(max_workers=min(os.cpu_count(), 4))
        sample_futures = []
        
        # Submit all samples for processing
        for sample_df in [tumor_samples, normal_samples]:
            for _, row in sample_df.iterrows():
                future = executor.submit(
                    process_single_sample,
                    row,
                    input_folder
                )
                sample_futures.append((future, row['Sample ID'], row['Sample Type']))
        
        # Collect results as they complete
        all_sample_results = []
        total_samples = len(sample_futures)
        
        with tqdm(total=total_samples, desc=f"Samples in {project_id}", unit="sample") as pbar:
            for future, sample_id, sample_type in sample_futures:
                try:
                    result = future.result()
                    if result is not None:
                        all_sample_results.append({
                            'gene_names': result["gene_names"],
                            'counts': result["counts"],
                            'sample_id': sample_id,
                            'sample_type': sample_type
                        })
                except Exception as e:
                    print(f"Error processing sample {sample_id}: {str(e)}")
                pbar.update(1)

        # Only create directory and save files if we have processed results
        if all_sample_results:
            # Create project directory only when we're ready to save files
            project_output_dir = os.path.join(output_folder, f'Project_{project_id}')
            os.makedirs(project_output_dir, exist_ok=True)

            # Initialize with gene names from first result
            results_df = pd.DataFrame({'gene_name': all_sample_results[0]['gene_names']})
            
            # Add all columns at once using a dictionary
            sample_dict = {
                f"{result['sample_id']}_{result['sample_type']}": result['counts']
                for result in all_sample_results
            }
            
            # Concatenate all columns at once
            counts_df = pd.DataFrame(sample_dict)
            results_df = pd.concat([results_df, counts_df], axis=1)

            # Save processed file
            processed_file_path = os.path.join(project_output_dir, f"{project_id}_processed.csv")
            results_df.to_csv(processed_file_path, index=False)
            
            print(f"Creating counts and metadata files for {project_id}")
            create_counts_and_metadata_files(results_df, project_output_dir, project_id)
            
            print(f"Counts and metadata files for {project_id} saved to {project_output_dir}")
            return {"project_id": project_id, "status": "success"}
        
        return {"project_id": project_id, "status": "error", "message": "No data processed"}

    except Exception as e:
        return {"project_id": project_id, "status": "error", "message": str(e)}
    
    finally:
        if executor:
            executor.shutdown(wait=True)

def process_single_sample(row, input_folder):
    """Process a single sample file."""
    try:
        file_name = row['File Name']
        
        # Read and process the TSV file
        file_path = os.path.join(input_folder, file_name)
        tsv_data = pd.read_csv(file_path, delimiter="\t", skiprows=[0])
        
        # Filter for protein_coding genes
        filtered_data = tsv_data[tsv_data['gene_type'] == "protein_coding"]
        
        return {
            "gene_names": filtered_data["gene_name"],
            "counts": filtered_data["unstranded"]
        }
        
    except Exception as e:
        print(f"Error processing file {file_name}: {str(e)}")
        return None

def process_tsv_data_files(cancer_type: CancerTypeEnum) -> dict:
    """Main function to process TSV files for a cancer type."""
    try:
        print(f"\nProcessing files for cancer type: {cancer_type.value}")
        
        input_folder = DirectoryConfig.get_cancer_type_dir_for_tsv(cancer_type.value, is_processed=False)
        output_folder = DirectoryConfig.get_cancer_type_dir_for_tsv(cancer_type.value, is_processed=True)
        
        if not os.path.exists(input_folder):
            return {"status": "error", "message": f"Input folder missing: {input_folder}"}
            
        os.makedirs(output_folder, exist_ok=True)
        
        # Process sample sheet
        sample_sheet_path = next(
            (os.path.join(input_folder, f) for f in os.listdir(input_folder) 
             if "gdc_sample_sheet" in f and f.endswith('.tsv')),
            None
        )
        
        if not sample_sheet_path:
            return {"status": "error", "message": "Sample sheet not found"}
            
        # Read sample sheet
        sample_sheet_df = pd.read_csv(sample_sheet_path, sep='\t')
        
        # Prepare project data for parallel processing
        print("Preparing projects for processing...")
        project_data_list = []
        skipped_projects = []
        
        # Group by Project ID
        for project_id, group_df in sample_sheet_df.groupby('Project ID'):
            if cancer_type == CancerTypeEnum.bone_marrow_and_blood:
                # Get sample pairs for bone marrow and blood
                sample_pairs = get_sample_pairs(group_df, cancer_type)
                
                # Process bone marrow samples if they exist
                if len(sample_pairs['bone_marrow']['tumor']) > 0 or len(sample_pairs['bone_marrow']['normal']) > 0:
                    if (check_tumor_samples(sample_pairs['bone_marrow']['tumor'], project_id) and 
                        check_normal_samples(sample_pairs['bone_marrow']['normal'], project_id)[0]):
                        project_data_list.append({
                            "project_id": f"{project_id}_bone_marrow",
                            "tumor_samples": sample_pairs['bone_marrow']['tumor'],
                            "normal_samples": sample_pairs['bone_marrow']['normal'],
                            "input_folder": input_folder,
                            "output_folder": output_folder
                        })
                        print(f"Project {project_id}: Creating bone marrow project")
                    else:
                        skipped_projects.append({
                            "project_id": f"{project_id}_bone_marrow",
                            "reason": "Insufficient bone marrow samples"
                        })
                
                # Process blood samples if they exist
                if len(sample_pairs['blood']['tumor']) > 0 or len(sample_pairs['blood']['normal']) > 0:
                    if (check_tumor_samples(sample_pairs['blood']['tumor'], project_id) and 
                        check_normal_samples(sample_pairs['blood']['normal'], project_id)[0]):
                        project_data_list.append({
                            "project_id": f"{project_id}_blood",
                            "tumor_samples": sample_pairs['blood']['tumor'],
                            "normal_samples": sample_pairs['blood']['normal'],
                            "input_folder": input_folder,
                            "output_folder": output_folder
                        })
                        print(f"Project {project_id}: Creating blood project")
                    else:
                        skipped_projects.append({
                            "project_id": f"{project_id}_blood",
                            "reason": "Insufficient blood samples"
                        })
            else:
                # Process other cancer types as before
                tumor_samples = group_df[
                    group_df['Sample Type'].apply(
                        lambda x: is_valid_sample_type(x, cancer_type, "tumor")
                    )
                ]
                
                if not check_tumor_samples(tumor_samples, project_id):
                    skipped_projects.append({
                        "project_id": project_id,
                        "reason": "Insufficient tumor samples"
                    })
                    continue
                
                normal_samples = group_df[
                    group_df['Sample Type'].apply(
                        lambda x: is_valid_sample_type(x, cancer_type, "normal")
                    )
                ]
                
                has_sufficient_normal, normal_samples = check_normal_samples(normal_samples, project_id)
                
                if not has_sufficient_normal:
                    skipped_projects.append({
                        "project_id": project_id,
                        "reason": f"Insufficient normal samples"
                    })
                    continue
                
                project_data_list.append({
                    "project_id": project_id,
                    "tumor_samples": tumor_samples,
                    "normal_samples": normal_samples,
                    "input_folder": input_folder,
                    "output_folder": output_folder
                })

        # Print summary of skipped projects
        if skipped_projects:
            print("\nSkipped Projects:")
            for project in skipped_projects:
                print(f"- {project['project_id']}: {project['reason']}")
        
        if not project_data_list:
            return {
                "status": "error",
                "message": "No valid projects to process after filtering",
                "skipped_projects": skipped_projects
            }
        
        # Process projects in parallel with progress bar
        results = []
        print(f"\nProcessing {len(project_data_list)} projects...")
        with ProcessPoolExecutor() as executor:
            futures = {
                executor.submit(process_single_project, project_data): project_data["project_id"]
                for project_data in project_data_list
            }
            
            # Create progress bar for projects
            with tqdm(total=len(futures), desc="Projects", unit="project") as pbar:
                for future in as_completed(futures):
                    project_id = futures[future]
                    try:
                        result = future.result()
                        if result["status"] == "skipped":
                            skipped_projects.append({
                                "project_id": project_id,
                                "reason": result["message"]
                            })
                        elif result["status"] == "error":
                            skipped_projects.append({
                                "project_id": project_id,
                                "reason": f"Error: {result['message']}"
                            })
                        else:
                            results.append(result)
                    except Exception as e:
                        skipped_projects.append({
                            "project_id": project_id,
                            "reason": f"Processing error: {str(e)}"
                        })
                    pbar.update(1)
        
        # Print summary
        if skipped_projects:
            print("\nSkipped Projects:")
            for project in skipped_projects:
                print(f"- {project['project_id']}: {project['reason']}")
                
        print(f"\nCompleted processing for {cancer_type.value}")
        return {
            "status": "success",
            "message": f"Processed {len(results)} projects for {cancer_type.value}",
            "results": results,
            "skipped_projects": skipped_projects,
            "input_folder": input_folder,
            "output_folder": output_folder
        }
        
    except Exception as e:
        return {"status": "error", "message": str(e)}

def create_processed_csv_file(project_id, tumor_samples, normal_samples, input_folder, output_folder):
    """
    Create processed, counts, and metadata files for a specific project within the same cancer type.
    
    Args:
    - project_id (str): The Project ID for which files are being generated.
    - tumor_samples (DataFrame): DataFrame of tumor samples for this project.
    - normal_samples (DataFrame): DataFrame of normal samples for this project (from the same cancer type).
    - input_folder (str): The input directory where the original files are stored.
    - output_folder (str): Base output directory for storing processed files.
    """

    # Create a folder for the project in the processed directory
    project_output_dir = os.path.join(output_folder, f'Project_{project_id}')
    if not os.path.exists(project_output_dir):
        os.makedirs(project_output_dir)

    # Combine tumor and normal samples into a single DataFrame for processing
    combined_samples = pd.concat([tumor_samples, normal_samples], axis=0)

    # Initialize an empty DataFrame to store the processed results
    results_df = pd.DataFrame()

    # Create a dictionary to track duplicate sample IDs
    sample_id_tracker = {}

    # A flag to check if the DataFrame has been initialized
    results_df_initialized = False

    # Iterate over each row to process the files and create the processed file
    for index, row in combined_samples.iterrows():
        file_name = row['File Name']
        sample_id = row['Sample ID']
        sample_type = row['Sample Type']

        # Check if the Sample ID is already in the tracker (to handle duplicates)
        if sample_id in sample_id_tracker:
            sample_id_tracker[sample_id] += 1
            sample_id = f"{sample_id}_{sample_id_tracker[sample_id]}"
        else:
            sample_id_tracker[sample_id] = 1        

        # Construct the file path to the TSV file
        extracted_file_path = os.path.join(input_folder, file_name)

        # Read the TSV file (skip the first row if needed)
        try:
            tsv_filtered_data = pd.read_csv(extracted_file_path, delimiter="\t", skiprows=[0])
        except FileNotFoundError:
            print(f"File not found: {extracted_file_path}")
            continue

        # Filter for protein_coding genes
        tsv_filtered_data = tsv_filtered_data[tsv_filtered_data['gene_type'] == "protein_coding"]
        
        # Debugging: Check the shape of the filtered data
        #print(f"Shape of filtered data for {sample_id}: {tsv_filtered_data.shape}")

        # If results_df is not initialized, initialize it with the 'gene_name' column only ONCE
        if not results_df_initialized:
            results_df = tsv_filtered_data[["gene_name"]]  # Ensure 'gene_name' is included in the first column
            results_df_initialized = True
            print("Initialized results_df with gene_name")

        # Get the counts for the 'unstranded' column and name the column based on the sample ID and sample type
        unstranded_data_filtered_df = tsv_filtered_data["unstranded"]
        unstranded_data_filtered_df.name = f"{sample_id}_{sample_type}"

        # Append the counts to results_df
        results_df = pd.concat([results_df, unstranded_data_filtered_df], axis=1)

    # Ensure 'gene_name' column is retained and save the processed file
    processed_file_path = os.path.join(project_output_dir, f"{project_id}_processed.csv")
    results_df.to_csv(processed_file_path, index=False, header=True)

    # Create and save counts and metadata files for this project
    create_counts_and_metadata_files(results_df, project_output_dir, project_id)

    print(f"Files for {project_id} saved to {project_output_dir}")


def create_counts_and_metadata_files(processed_df, project_output_dir, project_id):
    """
    Create counts data and metadata files from the processed DataFrame.
    
    Args:
    - processed_df (DataFrame): The processed DataFrame containing gene names and sample data.
    - project_output_dir (str): The directory where the project's processed files will be saved.
    - project_id (str): The unique ID of the project.
    """
    # Prepare metadata file
    metadata = []
    tumor_count = 0
    control_count = 0

    # Create a mapping for sample names
    sample_name_mapping = {}

    for col in processed_df.columns[1:]:  # Skip 'gene_name'
        if 'Primary Blood Derived Cancer - Peripheral Blood' in col or 'Primary Blood Derived Cancer - Bone Marrow' in col:
            sample_type = 'tumor'
            tumor_count += 1
            sample_name = f"Sample1.{tumor_count}"
        elif 'Primary Tumor' in col:
            sample_type = 'tumor'
            tumor_count += 1
            sample_name = f"Sample1.{tumor_count}"
        elif 'Solid Tissue Normal' in col or 'Blood Derived Normal' in col or 'Bone Marrow Normal' in col:
            sample_type = 'control'
            control_count += 1
            sample_name = f"Sample2.{control_count}"
        else:
            # Handle any unexpected sample types
            continue
        
        metadata.append([sample_name, sample_type])
        sample_name_mapping[col] = sample_name

    metadata_df = pd.DataFrame(metadata, columns=['Sample', 'Group'])

    # Rename the sample columns for counts data using the mapping
    counts_df = processed_df.rename(columns=sample_name_mapping)

    # Remove duplicate genes and retain the one with the highest row sum
    counts_df = counts_df.groupby('gene_name', group_keys=False).apply(lambda group: group.loc[group.iloc[:, 1:].sum(axis=1).idxmax()])

    # Ensure the first column ('gene_name') is present and save the metadata and counts data files
    metadata_file_path = os.path.join(project_output_dir, f"{project_id}_metadata.csv")
    counts_file_path = os.path.join(project_output_dir, f"{project_id}_counts.csv")
    
    metadata_df.to_csv(metadata_file_path, index=False)
    counts_df.to_csv(counts_file_path, index=False, header=True)

    print(f"Counts and metadata files for {project_id} saved to {project_output_dir}")


# Run the service
process_tsv_data_files(cancer_type=CancerTypeEnum)
