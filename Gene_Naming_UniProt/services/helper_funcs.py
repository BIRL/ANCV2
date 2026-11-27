import pandas as pd


def read_falid_pending_genes(file_path):
    """
    Reads specific columns from a CSV file where a condition on another column is met.

    Parameters:
        file_path (str): Path to the CSV file.
        condition_column (str): The name of the column to apply the condition.
        condition_value (any): The value to match in the condition column.
        columns_to_read (list): List of column names to read from the CSV file.

    Returns:
        pandas.DataFrame: A DataFrame containing the specified columns where the condition is met.
    """
    try:
        # Read the CSV file
        df = pd.read_csv(file_path)

        # Apply the condition and filter rows
        filtered_df = df[df["status"] != "Completed"]
        result = filtered_df[["gene_id", "gene_name"]]

        return result
    except FileNotFoundError:
        print(f"Error: The file {file_path} was not found.")
    except KeyError as e:
        print(f"Error: Column not found - {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


# Example usage:
# file_path = "example.csv"
# condition_column = "Status"
# condition_value = "Active"
# columns_to_read = ["Name", "Age", "Status"]
# filtered_data = read_columns_with_condition(file_path, condition_column, condition_value, columns_to_read)
# print(filtered_data)


async def update_status_in_file(file_path, gene_name, new_status, details=None):
    """
    Updates cells in a target column where the value in another column meets a condition.

    Parameters:
        file_path (str): Path to the CSV file.
        gene_id (str): The gene ID to match.
        new_status (str): The new status to write.
        details (str, optional): Additional details to write.

    Returns:
        None
    """
    try:
        # Load the CSV into a DataFrame
        df = pd.read_csv(file_path)

        # Ensure columns are of type string (if they exist)
        if "status" not in df.columns or "details" not in df.columns:
            raise KeyError(
                "Required columns 'status' and 'details' are missing in the CSV file."
            )
        df["status"] = df["status"].astype(str)
        df["details"] = df["details"].astype(str)

        # Find the row(s) where "gene_id" matches
        mask = df["gene_name"] == gene_name

        if mask.any():
            # Update the "status" column for the matched row(s)
            df.loc[mask, "status"] = new_status
            if details:
                # Update the "details" column if provided
                df.loc[mask, "details"] = details
            else:
                # clear details
                df.loc[mask, "details"] = details
        else:
            print(f"No matching row found for gene_id: {gene_name}")

        # Save the updated DataFrame back to the CSV
        df.to_csv(file_path, index=False)
        # print(f"CSV file updated successfully: {file_path}")

    except Exception as e:
        print(f"Error updating status in CSV: {e}")


# Example usage:
# file_path = "example.csv"
# condition_column = "Status"
# condition_value = "Inactive"
# target_column = "Remarks"
# new_value = "Needs Review"
# output_file = "updated_example.csv"
# updated_df = update_cells_based_on_condition(file_path, condition_column, condition_value, target_column, new_value, output_file)
# print(updated_df)
