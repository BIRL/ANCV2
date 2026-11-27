import pandas as pd
import os
from typing import Dict
from utils import save_dataframe_to_csv
from file_paths_enum import file_paths

def read_and_filter_dataframe(file_path: str) -> pd.DataFrame:
    """
    Read a CSV file and filter specific columns.

    Args:
        file_path (str): The path to the input CSV file.

    Returns:
        pd.DataFrame: A filtered DataFrame with specific columns.
    """
    try:
        # Read the file into a DataFrame
        df = pd.read_csv(file_path, sep='\t')

        # Retain only the specified columns
        filtered_df = df[['role', 'cancer_id', 'cancer_normalized', 'gene_hugo_id', 'gene_normalized']]
        
        # Rename columns to new headings
        filtered_df.columns = ['Role', 'Cancer_ID', 'Cancer_Name', 'Gene_Hugo_ID', 'Gene_Name']
        
        return filtered_df
    except Exception as e:
        raise RuntimeError(f"Failed to read and filter DataFrame: {str(e)}")



def rearrange_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rearrange columns of the DataFrame and add a new column.

    Args:
        df (pd.DataFrame): The DataFrame to rearrange.

    Returns:
        pd.DataFrame: A DataFrame with rearranged columns and a new column.
    """
    try:
        # Rearrange the columns in the specified order and create a copy
        df = df[['Gene_Hugo_ID', 'Gene_Name', 'Role', 'Cancer_ID', 'Cancer_Name']].copy()
        
        # Add a new column for TCGA_based_Cancer_Type using .loc
        df.loc[:, 'TCGA_mapped_Cancer_Type'] = None  # Initialize with None
        return df
    except Exception as e:
        raise RuntimeError(f"Failed to rearrange columns: {str(e)}")


def map_cancer_types(df: pd.DataFrame, mapping_file_path: str) -> pd.DataFrame:
    """
    Map cancer names to TCGA based cancer types.

    Args:
        df (pd.DataFrame): The DataFrame to update with TCGA_based_Cancer_Type.
        mapping_file_path (str): The path to the mapping CSV file.

    Returns:
        pd.DataFrame: The updated DataFrame with mapped TCGA_based_Cancer_Type.
    """
    try:
        # Read the mapping file into a DataFrame
        mapping_df = pd.read_csv(mapping_file_path)
        
        # Perform the mapping
        df = df.merge(mapping_df, on='Cancer_Name', how='left')  # Perform a left join
        
        # Check if the column exists before trying to fill values
        if 'TCGA_mapped_Cancer_Type' in df.columns:
            # Update the TCGA_based_Cancer_Type column with mapped values
            df['TCGA_based_Cancer_Type'] = df['TCGA_based_Cancer_Type'].fillna(df['TCGA_mapped_Cancer_Type'])
            # Drop the extra mapping column created during the merge
            df.drop(columns=['TCGA_mapped_Cancer_Type'], inplace=True)
        else:
            raise RuntimeError("The expected column 'TCGA_mapped_Cancer_Type' was not found after merging.")

        return df
    except Exception as e:
        raise RuntimeError(f"Failed to map cancer types: {str(e)}")
    


def Get_TSG_ONG_Driver_genes_data(file_paths: Dict[str, str]) -> None:
    """
    Main function to execute the workflow.

    Args:
        file_paths (Dict[str, str]): Dictionary containing the paths to input files and output file.
    """
    try:
        # Extract paths from the dictionary
        input_file_path = file_paths['TSG_ONG_Driver_data']
        mapping_file_path = file_paths['Cancer_mine_GDC_mapping']
        output_file_path = file_paths['TSG_ONG_Driver_processed_data'] # Extract the output file path

        if not all([input_file_path, mapping_file_path, output_file_path]):
            raise ValueError("One or more file paths are missing from the provided dictionary.")

        # Step 1: Read and filter the first DataFrame
        filtered_df = read_and_filter_dataframe(input_file_path)
        
        # Step 2: Rearrange columns and add the new TCGA_based_Cancer_Type column
        rearranged_df = rearrange_columns(filtered_df)

        # Step 3: Map the cancer types
        final_df = map_cancer_types(rearranged_df, mapping_file_path)

        # Step 4: Save the final DataFrame to a CSV file
        save_dataframe_to_csv(output_file_path, final_df)

        # Display the final DataFrame (optional)
        print(final_df)

    except Exception as e:
        print(f"An error occurred in the main function: {str(e)}")



# Example usage
if __name__ == "__main__":
    Get_TSG_ONG_Driver_genes_data(file_paths) 