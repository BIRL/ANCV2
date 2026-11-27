import os
import requests
import pandas as pd
from io import StringIO
from typing import Optional
from file_paths_enum import file_paths  # Ensure this contains the correct paths as a dictionary

def fetch_and_save_omnipath_data() -> pd.DataFrame:
    """
    Fetch enriched data from Omnipath API and return as a DataFrame.

    Returns:
        pd.DataFrame: DataFrame containing the Omnipath data.
    """
    omnipath_api_url = "https://omnipathdb.org/interactions/?genesymbols=1&fields=sources,references"

    try:
        print("Fetching data from Omnipath API...")
        response = requests.get(omnipath_api_url)
        response.raise_for_status()

        # Convert response text to DataFrame using StringIO with tab separator
        omnipath_df = pd.read_csv(StringIO(response.text), sep='\t')

        # Commented out saving the fetched Omnipath data as a CSV file
        # omnipath_file_path = os.path.join(output_folder, "omnipath_raw_file.csv")
        # omnipath_df.to_csv(omnipath_file_path, index=False)
        # print(f"Omnipath data saved as CSV at {omnipath_file_path}")

        return omnipath_df

    except requests.exceptions.RequestException as e:
        print(f"Error occurred while fetching Omnipath data: {e}")
        raise


def get_interaction_type(row) -> str:
    """
    Determine the interaction type based on stimulation and inhibition values.

    Args:
        row (pd.Series): Row of the DataFrame containing stimulation and inhibition information.

    Returns:
        str: Interaction type description.
    """
    if row['consensus_stimulation'] == 1 and row['consensus_inhibition'] == 0:
        return "Activates"
    elif row['consensus_stimulation'] == 0 and row['consensus_inhibition'] == 1:
        return "Inhibits"
    elif row['consensus_stimulation'] == 1 and row['consensus_inhibition'] == 1:
        return "Activates/Inhibits"
    else:
        return "No Information"

def process_omnipath_data(omnipath_df: pd.DataFrame) -> pd.DataFrame:
    """
    Process Omnipath data to create a DataFrame with relevant columns.

    Args:
        omnipath_df (pd.DataFrame): The initial Omnipath DataFrame.

    Returns:
        pd.DataFrame: Processed DataFrame with specified columns.
    """
    # Check if required columns exist in the dataframe
    required_columns = ['source_genesymbol', 'target_genesymbol', 'consensus_stimulation', 'consensus_inhibition']
    missing_columns = [col for col in required_columns if col not in omnipath_df.columns]
    if missing_columns:
        raise ValueError(f"Missing columns in Omnipath data: {missing_columns}")

    # Define the columns for the processed DataFrame
    processed_columns = ['Source Node', 'Target Node', 'Interaction Type', 'Description', 'Reference', 'Source']
    processed_omnipath_df = pd.DataFrame(columns=processed_columns)

    # Map columns from the initial Omnipath DataFrame to the processed DataFrame
    processed_omnipath_df['Source Node'] = omnipath_df['source_genesymbol']
    processed_omnipath_df['Target Node'] = omnipath_df['target_genesymbol']

    # Define Interaction Type based on consensus_stimulation and consensus_inhibition
    processed_omnipath_df['Interaction Type'] = omnipath_df.apply(get_interaction_type, axis=1)

    # Add constant values for Description and Source columns
    processed_omnipath_df['Description'] = "No Information"
    processed_omnipath_df['Reference'] = omnipath_df.get('references', "No Information")  # Use 'references' if available
    processed_omnipath_df['Source'] = "Omnipath"

    return processed_omnipath_df


def concatenate_dataframes(new_df: pd.DataFrame):
    """
    Concatenate new data with existing data in the concatenated CSV file.

    Args:
        new_df (pd.DataFrame): New DataFrame to concatenate.
    """
    # Define the path for the concatenated interactions file using the file_paths dictionary
    concatenated_file_path = os.path.join(file_paths["Concatenated_Interactions_Data"], 'concatenated_interactions.csv')

    # Check if the concatenated file already exists
    if os.path.exists(concatenated_file_path):
        # Load existing data
        existing_df = pd.read_csv(concatenated_file_path)

        # Remove rows where 'Source' column is 'Omnipath'
        existing_df = existing_df[existing_df['Source'] != 'Omnipath']

        # Concatenate the new data with existing data
        final_df = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        # If the file doesn't exist, just use the new DataFrame
        final_df = new_df

    # Save the final concatenated DataFrame
    final_df.to_csv(concatenated_file_path, index=False)
    print(f"Final concatenated data saved to {concatenated_file_path}")

# Example usage:
# omnipath_df = fetch_and_save_omnipath_data()
# processed_omnipath_df = process_omnipath_data(omnipath_df)
# concatenate_dataframes(processed_omnipath_df)
