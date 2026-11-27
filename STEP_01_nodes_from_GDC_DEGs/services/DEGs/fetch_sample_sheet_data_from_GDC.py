import requests
import json
import os
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed

# Directory to save downloaded files
output_dir = "GDC_Bile_Duct_Cancer_Files"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Define the filters for Bile Duct Cancer
filters = {
    "op": "and",
    "content": [
        {
            "op": "in",
            "content": {
                "field": "cases.primary_site",
                "value": ["other and unspecified parts of biliary tract"]  # Bile Duct Cancer primary site
            }
        },
        {
            "op": "in",
            "content": {
                "field": "files.data_type",
                "value": ["Gene Expression Quantification"]  # Transcriptomic data
            }
        }
    ]
}

# Base URL for GDC API
base_url = "https://api.gdc.cancer.gov/files"
params = {
    "filters": json.dumps(filters),
    "fields": "file_id,file_name,data_category,data_type,cases.project.project_id,cases.case_id,samples.sample_id,samples.sample_type",
    "format": "JSON",
    "size": "1000"
}

def fetch_metadata():
    """
    Fetches metadata for Bile Duct Cancer files from GDC.
    """
    try:
        print("Fetching metadata for Bile Duct Cancer...")
        response = requests.post(base_url, json=params)
        response.raise_for_status()

        data = response.json()
        files = data['data']['hits']
        print(f"Fetched {len(files)} files for Bile Duct Cancer.")
        
        return files
    except requests.exceptions.RequestException as e:
        print(f"Error fetching metadata: {e}")
        return []

def download_file(file):
    """
    Downloads a file from GDC based on its file_id.
    """
    file_id = file['file_id']
    file_name = file['file_name']
    download_url = f"https://api.gdc.cancer.gov/data/{file_id}"
    
    try:
        print(f"Downloading file: {file_name} (ID: {file_id})")
        response = requests.get(download_url, stream=True)
        response.raise_for_status()

        # Save the file
        output_path = os.path.join(output_dir, file_name)
        with open(output_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        print(f"Downloaded: {file_name}")
    except requests.exceptions.RequestException as e:
        print(f"Error downloading file {file_name}: {e}")

def download_files_multithreaded(files):
    """
    Download files using multithreading for faster execution.
    """
    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_file = {executor.submit(download_file, file): file for file in files}
        for future in as_completed(future_to_file):
            file = future_to_file[future]
            try:
                future.result()
            except Exception as e:
                print(f"Error downloading file {file['file_name']}: {e}")

def generate_sample_sheet(files):
    """
    Generates a sample sheet (TSV format) based on the metadata.
    """
    sample_sheet_path = os.path.join(output_dir, "sample_sheet.tsv")
    
    with open(sample_sheet_path, "w", newline="") as tsvfile:
        writer = csv.writer(tsvfile, delimiter='\t')
        writer.writerow(["File ID", "File Name", "Data Category", "Data Type", "Project ID", "Case ID", "Sample ID", "Sample Type"])

        for file in files:
            file_id = file['file_id']
            file_name = file['file_name']
            data_category = file['data_category']
            data_type = file['data_type']
            project_id = file['cases'][0]['project']['project_id']
            case_id = file['cases'][0]['case_id']
            
            # Ensure samples field exists and isn't empty
            samples = file['cases'][0].get('samples', [])
            if samples:
                sample_id = samples[0].get('sample_id', 'N/A')
                sample_type = samples[0].get('sample_type', 'N/A')
            else:
                sample_id = 'N/A'
                sample_type = 'N/A'

            writer.writerow([file_id, file_name, data_category, data_type, project_id, case_id, sample_id, sample_type])

    print(f"Sample sheet saved at {sample_sheet_path}")

# Main execution
def main():
    # Step 1: Fetch metadata for Bile Duct Cancer
    files = fetch_metadata()

    # Step 2: Download all the transcriptomic data files using multithreading
    if files:
        print(f"Starting download of {len(files)} files...")
        download_files_multithreaded(files)
        print("All files downloaded.")

        # Step 3: Generate the sample sheet based on the metadata
        generate_sample_sheet(files)
        print("Sample sheet generated.")
    else:
        print("No files found.")

if __name__ == "__main__":
    main()
