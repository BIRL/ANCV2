import pandas as pd

from database.models.gene_model import GeneRead
from database.models.protein_model import ProteinRead
import pandas as pd
import os
from typing import Optional, List, Dict


def search_gene_in_db(name: str) -> Optional[GeneRead]:
    """
    Search for a gene in the database using various name fields.

    Args:
        name: Gene name to search for

    Returns:
        Optional[GeneRead]: Matching gene or None if not found
    """
    try:
        from database.db_context import DatabaseContext

        db = DatabaseContext()
        return (
            db.gene.get_gene_by_name(name)
            or db.gene.get_by_column("uniprot_name", name)
            or db.gene.gen_select_by_alt_name(name)
        )
    except Exception as error:
        print(f"Error searching gene: {str(error)}")
        return None


def search_protein_in_db(name: str) -> Optional[ProteinRead]:
    """
    Search for a protein in the database using various name fields.

    Args:
        name: Protein name to search for

    Returns:
        Optional[ProteinRead]: Matching protein or None if not found
    """
    try:
        from database.db_context import DatabaseContext

        db = DatabaseContext()
        return (
            db.protein.get_protein_by_name(name)
            or db.protein.get_protein_by_secondary_id(name)
            or db.protein.get_protein_by_alt_names(name)
        )
    except Exception as error:
        print(f"Error searching protein: {str(error)}")
        return None


def read_all_csv_to_dataframe(directory_path: str) -> pd.DataFrame:
    """
    Read all CSV files in a directory and combine them into a single DataFrame

    Args:
        directory_path (str): Path to directory containing CSV files

    Returns:
        pd.DataFrame: Combined DataFrame from all CSV files
    """
    all_dataframes = []

    for filename in os.listdir(directory_path):
        if filename.endswith(".csv"):
            file_path = os.path.join(directory_path, filename)
            try:
                df = pd.read_csv(file_path)
                all_dataframes.append(df)
            except Exception as e:
                print(f"Error reading {filename}: {str(e)}")

    if not all_dataframes:
        return pd.DataFrame()

    return pd.concat(all_dataframes, ignore_index=True)

    genes_obj_list: list[GeneRead] = []

    gene_obj = search_gene_in_db(name)
    if gene_obj:
        genes_obj_list.append(gene_obj)
    else:
        protein_obj = search_protein_in_db(name)
        if protein_obj:
            genes_obj_list = get_gene_for_protein_id(protein_id=protein_obj.id)
        else:
            return []


def read_matching_rows(csv_file_path, column_name, match_value):
    """
    Reads rows from a CSV file where a specific column matches a given value.

    Parameters:
    - csv_file_path (str): Path to the CSV file.
    - column_name (str): The column to match values in.
    - match_value (str/int/float): The value to match in the specified column.

    Returns:
    - pandas.DataFrame: DataFrame containing rows where the value matches.
    """
    try:
        # Use chunking for large files (optional optimization)
        chunk_size = 10000  # Adjust as per file size
        matching_rows = []

        # Read file in chunks for efficiency
        for chunk in pd.read_csv(csv_file_path, chunksize=chunk_size):
            filtered_chunk = chunk[chunk[column_name] == match_value]
            if not filtered_chunk.empty:
                matching_rows.append(filtered_chunk)

        # Concatenate all matching rows into a single DataFrame
        result_df = (
            pd.concat(matching_rows, ignore_index=True)
            if matching_rows
            else pd.DataFrame()
        )
        return result_df

    except FileNotFoundError:
        print(f"Error: File '{csv_file_path}' not found.")
    except KeyError:
        print(f"Error: Column '{column_name}' does not exist in the file.")
    except Exception as e:
        print(f"An error occurred: {e}")


def read_non_matching_rows(csv_file_path, column_name, exclude_value, max_rows=None):
    """
    Reads rows from a CSV file where a specific column does NOT match a given value.

    Parameters:
    - csv_file_path (str): Path to the CSV file.
    - column_name (str): The column to match values in.
    - exclude_value (str/int/float): The value to exclude from the specified column.
    - max_rows (int, optional): Maximum number of rows to read. If None, reads all rows.

    Returns:
    - pandas.DataFrame: DataFrame containing rows where the value does NOT match.
    """
    try:
        chunk_size = 10000  # Chunk size for large files
        non_matching_rows = []
        total_rows = 0

        # Read file in chunks
        for chunk in pd.read_csv(csv_file_path, chunksize=chunk_size, na_filter=False):
            # Check if we've reached max_rows
            if max_rows and total_rows >= max_rows:
                break

            # Filter rows where column does not equal the exclude_value
            filtered_chunk = chunk[chunk[column_name] != exclude_value]

            if not filtered_chunk.empty:
                # If max_rows specified, only take needed rows from this chunk
                if max_rows:
                    rows_needed = max_rows - total_rows
                    filtered_chunk = filtered_chunk.head(rows_needed)

                non_matching_rows.append(filtered_chunk)
                total_rows += len(filtered_chunk)

                if max_rows and total_rows >= max_rows:
                    break

        # Concatenate all non-matching rows into a single DataFrame
        result_df = (
            pd.concat(non_matching_rows, ignore_index=True)
            if non_matching_rows
            else pd.DataFrame()
        )
        return result_df

    except FileNotFoundError:
        print(f"Error: File '{csv_file_path}' not found.")
    except KeyError:
        print(f"Error: Column '{column_name}' does not exist in the file.")
    except Exception as e:
        print(f"An error occurred: {e}")


def set_values_on_match(
    df,
    match_column,
    match_value,
    status_value,
    detail_value,
    status_column="Status",
    detail_column="Detail",
):
    """
    Sets values in 'status_column' and 'detail_column' where 'match_column' equals 'match_value'.

    Parameters:
    - df (pd.DataFrame): The input DataFrame.
    - match_column (str): The column to check for matching values.
    - match_value (str/int/float): The value to match in the 'match_column'.
    - status_column (str): The column where the 'status_value' will be set.
    - status_value (str/int/float): The value to set in the 'status_column'.
    - detail_column (str): The column where the 'detail_value' will be set.
    - detail_value (str/int/float): The value to set in the 'detail_column'.

    Returns:
    - pd.DataFrame: A new DataFrame with the updated values.
    """
    try:
        # Apply the updates where the condition is matched
        df.loc[df[match_column] == match_value, [status_column, detail_column]] = [
            status_value,
            detail_value,
        ]
        return df

    except KeyError as e:
        print(f"Error: Column not found - {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


def update_status_and_detail(
    csv_file_path, row_dict: dict, status_value: str, detail_value: str
):
    """
    Updates status and detail columns in CSV file for matching rows.

    Args:
        csv_file_path (str): Path to the CSV file
        row_dict (dict): Dictionary containing row values to match
        status_value (str): Value to set in Status column
        detail_value (str): Value to set in Detail column
    """
    try:
        # Read CSV in chunks for memory efficiency
        chunk_size = 10000
        df = pd.read_csv(csv_file_path, low_memory=False)

        # Validate file size
        if df.shape[0] < 142025:
            raise ValueError("File size reduced unexpectedly")

        # Add Status and Detail columns if missing
        if "Status" not in df.columns:
            df["Status"] = ""
        if "Detail" not in df.columns:
            df["Detail"] = ""

        # Create mask for matching rows
        mask = (
            (df["Source Node"] == row_dict.get("Source Node"))
            & (df["Target Node"] == row_dict.get("Target Node"))
            & (df["Interaction Type"] == row_dict.get("Interaction Type"))
            & (df["Description"] == row_dict.get("Description"))
            & (df["Reference"] == row_dict.get("Reference"))
            & (df["Source"] == row_dict.get("Source"))
        )

        # Update matching rows
        if mask.any():
            df.loc[mask, ["Status", "Detail"]] = status_value, detail_value
            df.to_csv(csv_file_path, index=False)

    except Exception as e:
        print(f"Error updating CSV: {str(e)}")


def batch_update_status(csv_file_path: str, updates: List[Dict]):
    """
    Batch update status and detail for multiple rows at once.

    Args:
        csv_file_path: Path to CSV file
        updates: List of dicts containing row, status, and detail information
    """
    try:
        df = pd.read_csv(csv_file_path, low_memory=False, na_filter=False)

        for update in updates:
            row_dict = update["row"]
            mask = (
                (df["Source Node"] == row_dict.get("Source Node"))
                & (df["Target Node"] == row_dict.get("Target Node"))
                & (df["Interaction Type"] == row_dict.get("Interaction Type"))
                & (df["Description"] == row_dict.get("Description"))
                & (df["Reference"] == row_dict.get("Reference"))
                & (df["Source"] == row_dict.get("Source"))
            )
            df.loc[mask, ["Status", "Detail"]] = update["status"], update["detail"]

        df.to_csv(csv_file_path, index=False)
    except Exception as e:
        print(f"Error in batch update: {str(e)}")
