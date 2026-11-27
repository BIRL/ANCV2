import os
import subprocess
from enums import CancerTypeEnum
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.directory_config import DirectoryConfig

def run_DeSeq2_r_script(counts_file_path, metadata_file_path, project_name, cancer_type):
    try:
        # Use the same directory as input files for output
        project_dir = os.path.dirname(counts_file_path)  # This gets the directory containing the input files
        output_file_path = os.path.join(project_dir, f"{project_name}_DeSeq2_results.csv")

        # Define the path to the R script - Updated path
        r_script_path = os.path.join(os.path.dirname(__file__), 'DeSeq2_Script.R')
        
        # Debug print statements
        print("Current directory:", os.getcwd())
        print("R script path:", r_script_path)
        print("R script exists:", os.path.exists(r_script_path))

        # Set the R_HOME environment variable
        os.environ['R_HOME'] = r'C:\Program Files\R\R-4.4.2'
        os.environ['PATH'] += os.pathsep + r'C:\Program Files\R\R-4.4.2\bin'

        # Print paths for debugging
        print(f"R script path: {r_script_path}")
        print(f"R_HOME: {os.environ['R_HOME']}")
        print(f"Counts file: {counts_file_path}")
        print(f"Metadata file: {metadata_file_path}")
        print(f"Output file: {output_file_path}")

        # Add file existence checks
        if not os.path.exists(r_script_path):
            raise FileNotFoundError(f"R script not found at: {r_script_path}")
        if not os.path.exists(counts_file_path):
            raise FileNotFoundError(f"Counts file not found at: {counts_file_path}")
        if not os.path.exists(metadata_file_path):
            raise FileNotFoundError(f"Metadata file not found at: {metadata_file_path}")

        # Run the R script with full paths
        result = subprocess.run(
            ["Rscript", os.path.abspath(r_script_path), 
             os.path.abspath(counts_file_path), 
             os.path.abspath(metadata_file_path), 
             os.path.abspath(output_file_path)],
            stdout=subprocess.PIPE,  # Capture stdout
            stderr=subprocess.PIPE,  # Capture stderr
            text=True
        )

        # Print R script output for debugging
        print("R Script stdout:", result.stdout)
        print("R Script stderr:", result.stderr)

        # Check if the R script ran successfully
        if result.returncode == 0:
            print(f"DESeq2 analysis completed for {project_name}. Results saved at {output_file_path}")
        else:
            # Print error message if the R script fails
            print(f"R script failed for {project_name} with error: {result.stderr}")

    except Exception as e:
        print(f"Error: {e}")
        raise  # Re-raise the exception to see the full traceback

def run_analysis_for_all_projects(cancer_type: CancerTypeEnum) -> dict:
    """
    Run DEG analysis for all projects of a specific cancer type.
    
    Args:
        cancer_type (CancerTypeEnum): The specific cancer type to process
        
    Returns:
        dict: Processing results containing status and details for each project
    """
    try:
        cancer_type_folder = DirectoryConfig.get_cancer_type_dir_for_deseq2(cancer_type.value)
        
        if not os.path.isdir(cancer_type_folder):
            return {
                "cancer_type": cancer_type.value,
                "status": "skipped",
                "message": "Directory not found"
            }
            
        processing_results = {
            "cancer_type": cancer_type.value,
            "status": "processed",
            "projects": []
        }
        
        for project_folder in os.listdir(cancer_type_folder):
            project_result = process_single_project(cancer_type_folder, project_folder, cancer_type)
            if project_result:
                processing_results["projects"].append(project_result)
                
        return processing_results
        
    except Exception as e:
        raise Exception(f"Error processing cancer type {cancer_type.value}: {str(e)}")

def process_single_project(cancer_type_folder: str, project_folder: str, cancer_type: CancerTypeEnum) -> dict:
    """
    Process a single project folder for DESeq2 analysis.
    """
    try:
        project_dir = os.path.join(cancer_type_folder, project_folder)
        
        if not os.path.isdir(project_dir):
            return None
            
        project_name = project_folder.replace("Project_", "")
        counts_file = os.path.join(project_dir, f"{project_name}_counts.csv")
        metadata_file = os.path.join(project_dir, f"{project_name}_metadata.csv")
        
        project_result = {
            "project_name": project_name,
            "status": "success"
        }
        
        if os.path.exists(counts_file) and os.path.exists(metadata_file):
            run_DeSeq2_r_script(
                counts_file,
                metadata_file,
                project_name,
                cancer_type
            )
        else:
            project_result.update({
                "status": "skipped",
                "message": "Missing required files"
            })
            
        return project_result
        
    except Exception as e:
        return {
            "project_name": project_folder,
            "status": "failed",
            "error": str(e)
        }

if __name__ == "__main__":
    # Run DESeq2 analysis for all projects in all cancer type folders
    run_analysis_for_all_projects(CancerTypeEnum)