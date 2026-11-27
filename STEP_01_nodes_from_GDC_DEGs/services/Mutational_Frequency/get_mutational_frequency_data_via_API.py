import os
import requests
import json
from fastapi import HTTPException
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.primary_sites_tissue_organ_of_origin import cancer_sample_origin
from utils import ensure_output_directory_exists
from file_paths_enum import file_paths
from enums import CancerTypeEnum  # Import the enum for cancer types

def update_mutational_frequency_data(cancer_type: CancerTypeEnum):
    """
    Fetches mutational frequency data for a specified cancer type from the GDC API
    and processes the results to save as a TSV file.
    
    Args:
        cancer_type (CancerTypeEnum): The cancer type for which data is to be fetched.
    
    Returns:
        str: The file path of the saved processed TSV file.
    """
    
    try:
        # Define the GDC API URL for mutational frequency data
        GDC_API_URL = "https://portal.gdc.cancer.gov/auth/api/v0/analysis/top_mutated_genes"

        # Get primary sites and tissue/origin for the specified cancer type
        primary_sites = cancer_sample_origin[cancer_type.value]["primary_sites"]
        tissue_or_organ_of_origin = cancer_sample_origin[cancer_type.value]["tissue_or_organ_of_origin"]

        # Define the filters payload for genes in the cancer gene census
        filters_payload = {
            "op": "and",
            "content": [{
                "op": "in",
                "content": {
                    "field": "genes.is_cancer_gene_census",
                    "value": ["true"]
                }
            }]
        }

        # Define the case_filters payload using the mapping
        case_filters_payload = {
            "op": "and",
            "content": [
                {
                    "op": "in",
                    "content": {
                        "field": "cases.primary_site",
                        "value": primary_sites
                    }
                },
                {
                    "op": "in",
                    "content": {
                        "field": "cases.diagnoses.tissue_or_organ_of_origin",
                        "value": tissue_or_organ_of_origin
                    }
                }
            ],
            "isLoggedIn": False
        }

        # Define the request data
        data = {
            "filters": filters_payload,
            "case_filters": case_filters_payload,
            "attachment": "true",
            "filename": f"{cancer_type.value}.tsv"  # Use cancer type enum for filename
        }

        # Ensure the Outputs folder exists for Mutational Frequency
        output_dir = ensure_output_directory_exists(file_paths['GDC_Mutational_Frequency_Files'])

        # Define the path to save the file
        file_path = os.path.join(output_dir, f"{cancer_type.value}.tsv")  # Save as TSV using cancer type name

        # Make the POST request
        response = requests.post(GDC_API_URL, headers={"Content-Type": "application/json"}, data=json.dumps(data))

        # Check if the request was successful
        if response.status_code == 200:
            # Save the TSV file
            with open(file_path, "wb") as file:
                file.write(response.content)
        else:
            raise HTTPException(status_code=response.status_code, detail=response.text)

        return file_path

    except KeyError as e:
        raise HTTPException(status_code=400, detail=f"KeyError: {str(e)}. Please check the cancer type or its details.")
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Network error occurred: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")


def fetch_all_mutational_frequencies():
    """
    Fetches mutational frequency data for all cancer types defined in CancerTypeEnum.
    
    Returns:
        dict: A dictionary containing file paths of saved TSV files for each cancer type.
    """
    file_paths = {}
    
    for cancer in CancerTypeEnum:
        try:
            # Fetch mutational frequency data
            file_path = update_mutational_frequency_data(cancer)
            file_paths[cancer.value] = file_path  # Store the file path with cancer type name
        except HTTPException as e:
            print(f"Error fetching data for {cancer.value}: {e.detail}")
    
    return file_paths
