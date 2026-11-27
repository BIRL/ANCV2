import os
import pandas as pd


#this file is written so that it combines the informaiton from all sources, once done, the concatenated df gets passed to the connectivity fetching function
def load_csv_files_to_dfs(directory):
    """
    Load CSV files from the given directory, standardize column names, and return a list of DataFrames.

    Args:
        directory (str): Path to the directory containing the CSV files.

    Returns:
        List[pd.DataFrame]: A list of DataFrames with standardized column names.
    """
    try:
        if not os.path.exists(directory):
            raise FileNotFoundError(f"Directory does not exist: {directory}")
        
        dataframes = []
        for file in os.listdir(directory):
            if file.endswith(".csv"):
                file_path = os.path.join(directory, file)
                df = pd.read_csv(file_path)
                
                # Identify the correct column names
                gene_column, source_column = None, None
                for col in df.columns:
                    if col in ["Node List", "Node_List", "Gene Name", "Node Name", "Na"]:
                        gene_column = col
                    if col in ["Source", "Node Source"]:
                        source_column = col
                
                if not gene_column or not source_column:
                    raise ValueError(f"File {file} does not contain the required columns.")
                
                # Rename the columns for consistency
                df = df.rename(columns={gene_column: "Node List", source_column: "Node Source"})
                dataframes.append(df)

        if not dataframes:
            raise ValueError("No valid CSV files found in the directory.")
        
        return dataframes

    except Exception as e:
        print(f"Error loading CSV files: {e}")
        return []


def concatenate_dfs_and_process_nodes(dataframes):
    """
    Concatenate DataFrames and process unique nodes with aggregated sources.

    Args:
        dataframes (List[pd.DataFrame]): A list of DataFrames to concatenate and process.

    Returns:
        pd.DataFrame: A DataFrame with unique nodes in "Node List" and aggregated sources in "Node Source".
    """
    try:
        if not dataframes:
            raise ValueError("No DataFrames provided for concatenation.")
        
        # Concatenate all DataFrames
        concatenated_df = pd.concat(dataframes, ignore_index=True)

        # Process unique nodes and aggregate sources
        processed_df = (
            concatenated_df.groupby("Node List")["Node Source"]
            .apply(lambda x: ", ".join(sorted(set(x))))
            .reset_index()
        )

        return processed_df

    except Exception as e:
        print(f"Error processing DataFrames: {e}")
        return pd.DataFrame()


# Example Usage:
def main():
    # Directory containing the CSV files
    csv_directory = "STEP_06_nodes_connectivity/services/Input_Files_For_Connectivity/Prostate_v1"

    # Load and process files
    try:
        dataframes = load_csv_files_to_dfs(csv_directory)
        if not dataframes:
            print("No valid DataFrames loaded.")
            return
        
        final_df = concatenate_dfs_and_process_nodes(dataframes)
        if final_df.empty:
            print("Final DataFrame is empty.")
            return
        
        print("Processed DataFrame:")
        print(final_df)

        # Save the final DataFrame to a CSV file
        output_path = os.path.join(csv_directory, "concatenated_nodes.csv")
        final_df.to_csv(output_path, index=False)
        print(f"Processed DataFrame saved to: {output_path}")

    except Exception as e:
        print(f"Unexpected error: {e}")


if __name__ == "__main__":
    main()
