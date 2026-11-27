import os
import requests
import pandas as pd
import io
from fastapi import HTTPException
from file_paths_enum import file_paths  # Ensure this dictionary includes paths for "Concatenated_Interactions_Data"

def fetch_signor_pathway_data() -> pd.DataFrame:
    """
    Fetch pathway data from the SIGNOR API with descriptions and relations and return it as a DataFrame.

    Returns:
        pd.DataFrame: DataFrame containing the SIGNOR pathway data.
    """
    api_url = "https://signor.uniroma2.it/API/getHumanData.php"
    
    
    try:
        print("Fetching pathway data from SIGNOR API...")
        response = requests.get(api_url)
        response.raise_for_status()

        # Convert response text directly into a DataFrame using io.StringIO
        signor_df = pd.read_csv(io.StringIO(response.text), sep='\t', usecols=['ENTITYA', 'ENTITYB', 'EFFECT', 'SENTENCE', 'PMID'])
        print("Data successfully fetched and converted to DataFrame.")
        return signor_df
    
    except requests.exceptions.RequestException as e:
        print(f"Error while fetching SIGNOR data: {e}")
        raise HTTPException(status_code=500, detail="Error occurred while fetching SIGNOR data.")
    
    # try:
    #     print("Fetching pathway data from SIGNOR API...")
    #     response = requests.get(api_url)
    #     response.raise_for_status()

    #     # Print the length of the response text
    #     print(f"Length of API response text: {len(response.text)}")

    #     # Print a sample of the response text
    #     print("Sample response text:")
    #     print(response.text[:500])

    #     # Attempt to read the response into a DataFrame without specifying columns
    #     signor_df = pd.read_csv(io.StringIO(response.text), sep='\t')
    #     print("DataFrame columns:")
    #     print(signor_df.columns)

    #     # Check the first few rows of the DataFrame
    #     print("DataFrame preview:")
    #     print(signor_df.head())

    #     # Now try reading with specified columns
    #     signor_df = pd.read_csv(io.StringIO(response.text), sep='\t', usecols=['ENTITYA', 'ENTITYB', 'EFFECT', 'SENTENCE', 'PMID'])
    #     print("Data successfully fetched and converted to DataFrame.")
    #     return signor_df

    # except Exception as e:
    #     print(f"An error occurred while fetching or processing SIGNOR data: {e}")
    #     raise HTTPException(status_code=500, detail="Error occurred while fetching SIGNOR data.")





def process_and_filter_signor_data(signor_df: pd.DataFrame) -> pd.DataFrame:
    """
    Process SIGNOR pathway data, filter based on interaction type, and return a formatted DataFrame.

    Args:
        signor_df (pd.DataFrame): DataFrame containing raw SIGNOR data.
        
    Returns:
        pd.DataFrame: Processed and filtered DataFrame with specific columns.
    """
    print("Processing SIGNOR data...")

    # Interaction type mapping
    interaction_type_mapping = {
        'down-regulates': 'Inhibits',
        'down-regulates activity': 'Inhibits',
        'up-regulates activity': 'Activates',
        'up-regulates': 'Activates',
        'up-regulates quantity by expression': 'Activates',
        'up-regulates quantity': 'Activates',
        'down-regulates quantity by repression': 'Inhibits',
        'down-regulates quantity': 'Inhibits',
        'up-regulates quantity by stabilization': 'Activates',
        'down-regulates quantity by destabilization': 'Inhibits'
    }
    
    # Rename columns and map interaction types
    signor_df.rename(columns={
        'ENTITYA': 'Source Node',
        'ENTITYB': 'Target Node',
        'EFFECT': 'Interaction Type',
        'SENTENCE': 'Description',
        'PMID': 'Reference'
    }, inplace=True)
    signor_df['Source'] = 'Signor'
    signor_df['Interaction Type'] = signor_df['Interaction Type'].map(interaction_type_mapping)
    
    # Filter rows where 'Interaction Type' is mapped
    filtered_data = signor_df.dropna(subset=['Interaction Type'])
    
    # Ensure specific column order
    filtered_data = filtered_data[['Source Node', 'Target Node', 'Interaction Type', 'Description', 'Reference', 'Source']]
    
    print("Filtered SIGNOR data preview:")
    print(filtered_data.head())
    return filtered_data

def concatenate_signor_to_interactions(signor_df: pd.DataFrame):
    """
    Concatenate new SIGNOR data with the existing concatenated interactions data.
    
    Args:
        signor_df (pd.DataFrame): Processed SIGNOR DataFrame to concatenate.
    """
    # Define the path for the concatenated interactions file
    concatenated_file_path = os.path.join(file_paths["Concatenated_Interactions_Data"], 'concatenated_interactions.csv')

    # Check if the concatenated file already exists
    if os.path.exists(concatenated_file_path):
        # Load existing data
        existing_df = pd.read_csv(concatenated_file_path)

        # Remove rows where 'Source' column is 'Signor'
        original_row_count = existing_df.shape[0]
        existing_df = existing_df[existing_df['Source'] != 'Signor']
        updated_row_count = existing_df.shape[0]
        removed_rows = original_row_count - updated_row_count

        print(f"Removed {removed_rows} existing rows from 'Signor' in the concatenated file.")

        # Concatenate the new data with existing data
        final_df = pd.concat([existing_df, signor_df], ignore_index=True)
    else:
        # If the file doesn't exist, use only the new SIGNOR DataFrame
        final_df = signor_df

    # Save the final concatenated DataFrame
    os.makedirs(os.path.dirname(concatenated_file_path), exist_ok=True)
    final_df.to_csv(concatenated_file_path, index=False)
    print(f"Final concatenated data saved to {concatenated_file_path}")