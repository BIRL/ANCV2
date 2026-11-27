import os
import pandas as pd
from typing import Optional
from file_paths_enum import file_paths

# Helper function to read and separate columns in a single-column CSV file
def read_single_column_csv_as_dataframe(file_path: str, separator='\t') -> pd.DataFrame:
    """
    Reads a CSV file where all values are in a single column and separates them based on the specified separator.
    """
    # Read the CSV file without header
    df = pd.read_csv(file_path, header=None)
    return df

# Function to map interaction types
def map_interaction_type(interaction_type: str) -> str:
    if interaction_type == 'Activation':
        return "Activates"
    elif interaction_type == 'Repression':
        return "Inhibits"
    else:
        return "No Information"

# Function to process TRRUST data
def process_trrust_data(input_csv_path: str) -> pd.DataFrame:
    """
    Reads a CSV file, processes the TRRUST data, and returns a formatted DataFrame.
    """
    df1 = read_single_column_csv_as_dataframe(input_csv_path, separator='\t')

    if df1.shape[1] < 4:
        raise ValueError("Input file does not have enough columns.")

    processed_columns = ['Source Node', 'Target Node', 'Interaction Type', 'Description', 'Reference', 'Source']
    df2 = pd.DataFrame(columns=processed_columns)

    df2['Source Node'] = df1[0]
    df2['Target Node'] = df1[1]
    df2['Interaction Type'] = df1[2].apply(map_interaction_type)
    df2['Description'] = "No Information"
    df2['Reference'] = df1[3]
    df2['Source'] = "TRRUST"

    return df2

def concatenate_trrust_dataframes(new_df: pd.DataFrame):
    """
    Concatenate new data with existing data in the concatenated CSV file.
    """
    concatenated_file_path = os.path.join(file_paths["Concatenated_Interactions_Data"], 'concatenated_interactions.csv')

    if os.path.exists(concatenated_file_path):
        # Load existing data
        existing_df = pd.read_csv(concatenated_file_path)

        # Remove rows where 'Source' column is 'TRRUST'
        original_row_count = existing_df.shape[0]
        existing_df = existing_df[~existing_df['Source'].isin(['TRRUST'])]
        updated_row_count = existing_df.shape[0]
        removed_rows = original_row_count - updated_row_count

        print(f"Removed {removed_rows} existing rows from 'TRRUST' in the concatenated file.")

        # Concatenate the new data with existing data
        final_df = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        # If the file doesn't exist, use the new DataFrame directly
        final_df = new_df

    # Save the final concatenated DataFrame
    os.makedirs(os.path.dirname(concatenated_file_path), exist_ok=True)
    final_df.to_csv(concatenated_file_path, index=False)
    print(f"Final concatenated data saved to {concatenated_file_path}")
