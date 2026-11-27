import pandas as pd
from utils import read_and_clean_csv

def map_cancer_types(gdsc_merged, mapping_file_path):
    """
    Maps the 'Tissue Sub-Type' in the GDSC DataFrame to 'Cancer Type' using the mapping CSV file.
    Keeps 'Tissue', 'Tissue Sub-Type', and adds 'Cancer Type' without removing any data, except duplicates.

    Args:
        gdsc_merged (pd.DataFrame): The combined GDSC DataFrame.
        mapping_file (str): The path to the Tissue-to-Cancer-Type-Mapping.csv file.

    Returns:
        pd.DataFrame: Updated GDSC DataFrame with 'Tissue', 'Tissue Sub-Type', and 'Cancer Type' retained.
    """

    # Read and clean the entire Mapping file using the utility function (fetch all columns)
    mapping_df = utils.read_and_clean_csv(mapping_file_path)

    # Check if the necessary columns exist in the mapping file
    required_columns = ['Tissue sub-type', 'Mapping_Cancer']
    missing_columns = [col for col in required_columns if col not in mapping_df.columns]

    if missing_columns:
        raise ValueError(f"Missing columns in the Cancer Type Mapping file: {missing_columns}. Available columns: {list(mapping_df.columns)}")

    # Merge the GDSC DataFrame with the mapping DataFrame, adding 'Cancer Type' while retaining 'Tissue' and 'Tissue sub-type'
    gdsc_mapped = pd.merge(gdsc_merged, 
                           mapping_df[['Tissue sub-type', 'Mapping_Cancer']], 
                           left_on='Tissue sub-type', right_on='Tissue sub-type', how='left')

    # Rename the 'Mapping_Cancer' column to 'Cancer Type' for clarity
    gdsc_mapped.rename(columns={'Mapping_Cancer': 'Cancer Type'}, inplace=True)

    # Return the updated DataFrame
    return gdsc_mapped
