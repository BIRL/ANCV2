import time
import concurrent.futures
from requests.exceptions import ConnectionError as RequestsConnectionError
import requests 
import pandas as pd
from file_paths_enum import file_paths  
import utils

# Step 0: Check if required drug processed files are present
def check_required_files():
    """
    Check if the required drug processed files are present.
    This function raises an error if any of the required files are missing.
    """
    required_files = [
        file_paths['therapeutics_drug_file'],
        file_paths['processed_drug_file_therapeutics']
    ]
    # Check if all required files exist
    utils.check_files_exist(required_files, "Update drug file(s) with PanDrugs target data")


# Step 1: Fetch drug targets from PanDrugs API and return as a DataFrame.
def update_panDrug_targets(drug_file_path: str) -> pd.DataFrame:
    """
    Reads the drug file, converts it to a DataFrame, gets the unique drug names,
    sends requests to PanDrugs API, and retrieves their targets as a DataFrame.

    Args:
        drug_file_path (str): Path to the CSV file containing drug names in the 'Processed_Drug_Name' column.

    Returns:
        pd.DataFrame: DataFrame containing 'Processed_Drug_Name' and their corresponding 'targets' retrieved from PanDrugs API.
    """
    panDrug_targets: list[dict[str, str]] = []  # List to store results from PanDrugs API

    # Step 1: Read the CSV file and convert it to a DataFrame
    drug_df = pd.read_csv(drug_file_path)

    # Step 2: Use multi-threading to fetch PanDrugs data for unique drug names.
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_targets = {executor.submit(get_targets_from_panDrug, drug_name): drug_name for drug_name in drug_df["Processed_Drug_Name"].unique()}
        for future in concurrent.futures.as_completed(future_to_targets):
            result = future.result()
            if result:  # Only add to list if the result is not None
                panDrug_targets.append(result)

    # Convert the list of dictionaries to a DataFrame
    panDrug_targets_df = pd.DataFrame(panDrug_targets)
    return panDrug_targets_df

# Step 2: Fetch gene targets from PanDrugs data for a single drug.
def get_targets_from_panDrug(drug_name: str) -> dict:
    """
    Fetches targets for a single drug from PanDrugs API and returns a dictionary with drug name and targets.

    Args:
        drug_name (str): The name of the drug to query from PanDrugs API.

    Returns:
        dict: Dictionary containing 'drug_name' as key and 'targets' as comma-separated string of gene targets as value.
    """
    try:
        print(f"Processing {drug_name}...")

        # Fetch data from the PanDrugs API
        panDrug_data_dict = fetch_drug_data(drug_name)

        # Extract targets if available
        if panDrug_data_dict and "geneDrugGroup" in panDrug_data_dict and panDrug_data_dict["geneDrugGroup"]:
            targets = extract_targets_from_panDrug_dict(panDrug_data_dict)
            if targets:
                return {"Processed_Drug_Name": drug_name, "targets": ", ".join(targets)}  # Return as a dictionary with drug name as key
            else:
                return None

        else:
            print(f"No relevant data found for {drug_name}. Skipping...")
            return None

    except Exception as e:
        print(f"Error processing {drug_name}: {e}.")
        return None

# Sub-function: Extract gene targets from the PanDrugs API response.
def extract_targets_from_panDrug_dict(panDrug_data_dict: dict) -> list[str]:
    """
    Extracts and returns a list of unique gene targets from the PanDrugs API response.

    Args:
        panDrug_data_dict (dict): Dictionary containing the API response data.

    Returns:
        list: List of unique gene targets for the given drug.
    """
    targets: set[str] = set()  # Use a set to avoid duplicates
    for group in panDrug_data_dict["geneDrugGroup"]:
        if "gene" in group:
            for gene_info in group["gene"]:
                if "geneSymbol" in gene_info:
                    targets.add(gene_info["geneSymbol"])
    return list(targets)  # Convert set to list for consistent output

# Step 3: Fetch data from PanDrugs API for a single drug.
def fetch_drug_data(drug_name: str, retries: int = 3, delay: int = 5) -> dict:
    """
    Fetches drug data from the PanDrugs API.

    Args:
        drug_name (str): The name of the drug to query from PanDrugs API.
        retries (int, optional): Number of retry attempts in case of connection failure. Default is 3.
        delay (int, optional): Delay in seconds between retry attempts. Default is 5 seconds.

    Returns:
        dict: The API response data as a dictionary, or None if the request fails.
    """
    print(f"Fetching data for {drug_name}...")
    url = f"https://www.pandrugs.org/pandrugs-backend/api/genedrug?drug={drug_name}&cancerDrugStatus=APPROVED&cancerDrugStatus=CLINICAL_TRIALS&nonCancerDrugStatus=CLINICAL_TRIALS&nonCancerDrugStatus=EXPERIMENTAL&nonCancerDrugStatus=APPROVED&biomarker=true&pathwayMember=true&directTarget=true&geneDependency=true"

    for attempt in range(retries):
        try:
            response = requests.get(url)
            if response.status_code == 200:
                print(f"Data successfully fetched for {drug_name}.")
                return response.json()
            else:
                print(f"Failed to fetch data for {drug_name}. Status code: {response.status_code}")
                return None
        except RequestsConnectionError as e:
            print(f"Connection error for {drug_name}: {e}. Retrying ({attempt + 1}/{retries})...")
            time.sleep(delay)
    print(f"Failed to fetch data for {drug_name} after {retries} attempts.")
    return None

# Step 4: Map gene targets to drug dataframe based on drug names.
def update_drug_file_with_drug_targets(original_drug_df: pd.DataFrame, processed_drug_df: pd.DataFrame, panDrug_targets_df: pd.DataFrame) -> pd.DataFrame:
    """
    Maps drug targets from PanDrugs to the drug dataframe based on matching drug names.

    Args:
        drug_df (pd.DataFrame): DataFrame containing drug data with 'DRUG_NAME' column.
        processed_drug_df (pd.DataFrame): DataFrame containing processed drug data with 'Processed_Drug_Name' and 'Unique_Drug_Name' columns.
        panDrug_targets_df (pd.DataFrame): DataFrame containing PanDrugs targets with 'Processed_Drug_Name' and 'targets' columns.

    Returns:
        pd.DataFrame: Updated drug dataframe with 'DRUG_TARGET_PANDRUGS' column containing gene targets from PanDrugs.
    """
    # Merge panDrug_targets_df with processed_drug_df on 'Processed_Drug_Name'
    merged_df = pd.merge(processed_drug_df, panDrug_targets_df, on="Processed_Drug_Name", how="left")

    # Group by 'Unique_Drug_Name' and aggregate targets, ensuring uniqueness
    grouped_targets = merged_df.groupby('Unique_Drug_Name')['targets'].agg(lambda x: ', '.join(pd.Series(x.dropna().unique()))).reset_index()

    # Check if the 'DRUG_TARGET_PANDRUGS' column exists in drug_df, if not create it.
    if 'DRUG_TARGET_PANDRUGS' not in original_drug_df.columns:
        original_drug_df['DRUG_TARGET_PANDRUGS'] = ''

    # Map the targets from grouped dataframe to drug dataframe based on 'DRUG_NAME' matching with 'Unique_Drug_Name'
    original_drug_df = pd.merge(original_drug_df, grouped_targets, left_on='DRUG_NAME', right_on='Unique_Drug_Name', how='left')

    # Update 'DRUG_TARGET_PANDRUGS' column in original_drug_df with aggregated targets
    original_drug_df['DRUG_TARGET_PANDRUGS'] = original_drug_df['targets'].fillna('')
    original_drug_df.drop(columns=['targets', 'Unique_Drug_Name'], inplace=True)  # Clean up temporary columns

    return original_drug_df

# Step 5: Save the updated original_drug_df to a CSV file.
def save_updated_drug_data(original_drug_df: pd.DataFrame, output_file: str) -> None:
    """
    Saves the updated drug dataframe with PanDrugs targets to a CSV file.

    Args:
        original_drug_df (pd.DataFrame): The updated drug dataframe.
        output_file (str): The path where the CSV file will be saved.

    Returns:
        None
    """
    print(f"Saving updated drug data to: {output_file}")
    original_drug_df.to_csv(output_file, index=False)
    print(f"Updated drug data saved to: {output_file}")



# Step 6: Wrapper Function
def update_original_drug_df_with_pandrugs():
    """
    Wrapper function to process the drug files with PanDrugs data.
    It fetches PanDrugs targets, updates the oroginal drug dataframe, and saves the updated dataframe.
    """
    try:
        # Step 0: Check if required drug processed files are present before proceeding
        check_required_files()

        # Step 1: Get the PanDrugs targets for the drugs and keep them as a DataFrame
        panDrug_targets_df = update_panDrug_targets(file_paths['processed_drug_file_therapeutics'])

        # Step 2: Load the drug dataframe and processed drug dataframe
        original_drug_df = pd.read_csv(file_paths['therapeutics_drug_file'])
        processed_drug_df = pd.read_csv(file_paths['processed_drug_file_therapeutics'])

        # Step 3: Update drug dataframe with PanDrugs targets
        original_drug_df = update_drug_file_with_drug_targets(original_drug_df, processed_drug_df, panDrug_targets_df)

        # Step 4: Save the updated drug dataframe
        save_updated_drug_data(original_drug_df, file_paths['therapeutics_drug_file'])

        print("Drugs data successfully processed and updated with PanDrugs targets.")

    except Exception as e:
        raise RuntimeError(f"Error in processing drugs data with PanDrugs: {str(e)}")

# Main Execution Flow (Optional, for standalone testing)
if __name__ == "__main__":
    update_original_drug_df_with_pandrugs()