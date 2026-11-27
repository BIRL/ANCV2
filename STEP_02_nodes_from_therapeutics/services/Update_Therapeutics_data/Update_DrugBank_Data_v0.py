import pandas as pd
from STEP_03_nodes_from_cell_lines.services.Update_PanDrugs_Data import save_updated_gdsc_data 
from file_paths_enum import file_paths
import utils

# STEP 0: Check if all the required raw DrugBank and processed drug data files are present.
def check_required_files():
    required_files = [
        # DrugBank files
        file_paths['carrier_polypeptide_step_02'],
        file_paths['enzyme_polypeptide_step_02'],
        file_paths['target_polypeptide_step_02'],
        file_paths['transporter_polypeptide_step_02'],
        file_paths['drugbank_vocab_file_step_02'],
        # Drug data processed files
        file_paths['therapeutics_drug_file'],
        file_paths['processed_drug_file_therapeutics']
    ]
    # Check if all files exist, and raise an error if any are missing
    utils.check_files_exist(required_files, "Update DrugBank files ")


# Step 1: Concatenate multiple DrugBank files into one DataFrame and filter
def merge_and_filter_drugbank_files(drugbank_files):
    """
    Reads and merges multiple DrugBank CSV files into a single DataFrame.
    Filters only the rows where 'Species' is 'Humans' and retains specific columns ('ID', 'Gene Name', 'Drug IDs').
    Saves the filtered DataFrame as a CSV for verification purposes.
    
    Args:
        drugbank_files (list): List of file paths to DrugBank CSV files.

    Returns:
        pd.DataFrame: Filtered DataFrame containing only 'ID', 'Gene Name', and 'Drug IDs' for humans.
    """
    # Read the CSV files into pandas DataFrames
    dfs = [pd.read_csv(file_path) for file_path in drugbank_files]

    # Concatenate all DataFrames into one
    merged_df = pd.concat(dfs, ignore_index=True)

    # Filter rows where 'Species' is 'Humans'
    merged_df = merged_df[merged_df['Species'] == 'Humans']

    # Retain only the specific columns
    filtered_drugbank_df = merged_df[['ID', 'Gene Name', 'Drug IDs']]

    # Save the filtered DataFrame to a CSV file for verification (optional)
    output_file = file_paths['drugbank_filtered_step_02']
    filtered_drugbank_df.to_csv(output_file, index=False)

    return filtered_drugbank_df 

# Step 2: Read the processed drugs data from CSV and convert it to a DataFrame
def load_processed_drugs_data(file_path: str) -> pd.DataFrame:
    """
    Loads the processed drugs data from a CSV file and converts it into a pandas DataFrame.
    
    Args:
        file_path (str): Path to the CSV file containing the processed drugs data.
    
    Returns:
        pd.DataFrame: Loaded DataFrame from the CSV file.
    """
    return pd.read_csv(file_path)

# Step 3: Map drug targets from filtered_drugbank_df to the processed drugs data
def map_drug_to_targets(processed_drugs_df, drugbank_vocab_df, filtered_drugbank_df):
    """
    Maps gene names from the filtered_drugbank_df to the processed_drugs_df based on matching drug names and DrugBank IDs.
    Creates a new DataFrame containing 'Processed_Drug_Name' and 'targets' columns.
    
    Args:
        processed_drugs_df (pd.DataFrame): DataFrame containing processed drug data with 'Processed_Drug_Name' column.
        drugbank_vocab_df (pd.DataFrame): DataFrame containing DrugBank vocabulary with 'Common name' and 'DrugBank ID' columns.
        filtered_drugbank_df (pd.DataFrame): DataFrame containing DrugBank data with 'ID', 'Gene Name', and 'Drug IDs' columns.

    Returns:
        pd.DataFrame: A DataFrame with 'Processed_Drug_Name' and 'targets' columns containing mapped gene targets.
    """
    # Standardize 'Processed_Drug_Name' and 'Common name' columns to lowercase for consistent merging
    processed_drugs_df['Processed_Drug_Name'] = processed_drugs_df['Processed_Drug_Name'].str.lower()
    drugbank_vocab_df['Common name'] = drugbank_vocab_df['Common name'].str.lower()

    # Merge processed drugs with DrugBank vocabulary to get DrugBank IDs
    merged_df = processed_drugs_df.merge(drugbank_vocab_df, left_on='Processed_Drug_Name', right_on='Common name', how='inner')

    # Explode the 'Drug IDs' column in filtered_drugbank_df to handle multiple IDs per row
    filtered_drugbank_df['Drug IDs'] = filtered_drugbank_df['Drug IDs'].str.split('; ')
    exploded_drugbank_df = filtered_drugbank_df.explode('Drug IDs')

    # Merge the resulting DataFrame with the exploded filtered_drugbank_df on DrugBank ID
    final_df = merged_df.merge(exploded_drugbank_df, left_on='DrugBank ID', right_on='Drug IDs', how='inner')

    # Group by 'Processed_Drug_Name' and aggregate unique 'Gene Name' values into a comma-separated string
    drugbank_drug_targets_df = final_df.groupby('Processed_Drug_Name').agg({
        'Gene Name': lambda x: ', '.join(sorted(set(x.dropna())))  # Remove duplicates and NaN values, then join
    }).reset_index()

    # Rename columns to match expected output
    drugbank_drug_targets_df.columns = ['Processed_Drug_Name', 'targets']

    # Save the final DataFrame to a CSV file for verification (optional)
    output_file = file_paths['drugbank_drug_targets_df_step_02']
    drugbank_drug_targets_df.to_csv(output_file, index=False)

    return drugbank_drug_targets_df

# Step 4: Map gene targets to original drug dataframe based on drug names.
def update_drug_file_with_drug_targets(original_drug_df: pd.DataFrame, processed_drug_df: pd.DataFrame, drugbank_targets_df: pd.DataFrame) -> pd.DataFrame:
    """
    Maps drug targets from DrugBank to the drug dataframe based on matching drug names.

    Args:
        original_drug_df (pd.DataFrame): DataFrame containing drug data with 'DRUG_NAME' column.
        processed_drug_df (pd.DataFrame): DataFrame containing processed drug data with 'Processed_Drug_Name' and 'Unique_Drug_Name' columns.
        drugbank_targets_df (pd.DataFrame): DataFrame containing DrugBank targets with 'Processed_Drug_Name' and 'targets' columns.

    Returns:
        pd.DataFrame: Updated drug dataframe with 'DRUG_TARGET_DRUGBANK' column containing gene targets from DrugBank.
    """
    # Check if the 'DRUG_TARGET_DRUGBANK' column exists in original, if not, create it.
    if 'DRUG_TARGET_DRUGBANK' not in original_drug_df.columns:
        original_drug_df['DRUG_TARGET_DRUGBANK'] = ''

    # Merge processed_drug_df with drugbank_targets_df on 'Processed_Drug_Name' to map DrugBank targets to processed drugs.
    merged_df = pd.merge(processed_drug_df, drugbank_targets_df, on="Processed_Drug_Name", how="left")

    # Group by 'Unique_Drug_Name' and aggregate unique targets into a comma-separated string.
    grouped_targets = merged_df.groupby('Unique_Drug_Name')['targets'].agg(lambda x: ', '.join(pd.Series(x.dropna().unique()))).reset_index()

    # Merge the grouped targets back into the original drug dataframe based on matching 'DRUG_NAME' with 'Unique_Drug_Name'.
    original_drug_df = pd.merge(original_drug_df, grouped_targets, left_on='DRUG_NAME', right_on='Unique_Drug_Name', how='left')

    # Update the 'DRUG_TARGET_DRUGBANK' column in original_drug_df with aggregated targets.
    # If 'targets' column has data, it will replace the blank entries in 'DRUG_TARGET_DRUGBANK'.
    original_drug_df['DRUG_TARGET_DRUGBANK'] = original_drug_df['targets'].fillna(original_drug_df['DRUG_TARGET_DRUGBANK'])

    # Drop temporary columns used for merging.
    original_drug_df.drop(columns=['targets', 'Unique_Drug_Name'], inplace=True, errors='ignore')

    return original_drug_df

# Step 5: Wrapper function to handle the entire processing flow
def process_drugbank_and_update_original_drug_file():
    """
    Wrapper function to process DrugBank files, map drug targets, and update original drug data.
    This function orchestrates the entire process for DrugBank data integration.
    """
    try:
        # Step 0: Check if all the required DrugBank and drug files are present
        check_required_files()  # Ensure all required files are present before processing

        # Define paths to the DrugBank files
        drugbank_files = [
        file_paths['carrier_polypeptide_step_02'],
        file_paths['enzyme_polypeptide_step_02'],
        file_paths['target_polypeptide_step_02'],
        file_paths['transporter_polypeptide_step_02'],
        file_paths['drugbank_vocab_file_step_02'],
        ]

        # Step 1: Merge and filter DrugBank files into a single DataFrame
        filtered_drugbank_df = merge_and_filter_drugbank_files(drugbank_files)

        # Step 2: Load the DrugBank vocabulary file
        drugbank_vocab_df = pd.read_csv(file_paths['drugbank_vocab_file_step_02'], usecols=['Common name', 'DrugBank ID'])

        # Step 3: Load the processed drugs data from CSV
        processed_drugs_df = pd.read_csv(file_paths['processed_drug_file_therapeutics'])

        # Step 4: Map drug targets from DrugBank to processed drugs DataFrame
        drugbank_drug_targets_df = map_drug_to_targets(processed_drugs_df, drugbank_vocab_df, filtered_drugbank_df)

        # Step 5: Load the original drug dataframe only if the mapping was successful
        original_drug_df = pd.read_csv(file_paths['therapeutics_drug_file'])

        # Step 6: Update drug dataframe with DrugBank targets using the custom function
        original_drug_df = update_drug_file_with_drug_targets(original_drug_df, processed_drugs_df, drugbank_drug_targets_df)

        # Step 7: Save the updated drug dataframe using the save function
        save_updated_gdsc_data(original_drug_df, file_paths['therapeutics_drug_file'])

        print("Drug data successfully updated with DrugBank targets.")
    except Exception as e:
        raise RuntimeError(f"Failed to process DrugBank data and update drug file: {str(e)}")
    
if __name__ == "__main__":
    # Call your main function here
    process_drugbank_and_update_original_drug_file()





    


