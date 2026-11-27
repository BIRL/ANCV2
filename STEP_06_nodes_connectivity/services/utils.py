from io import StringIO, BytesIO
import io
import os
import traceback
from typing import List, Union, Dict
from zipfile import ZipFile
from fastapi import HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
import numpy as np
import pandas as pd

# Make openpyxl optional since we only need it for Excel files
try:
    from openpyxl import load_workbook
    EXCEL_SUPPORT = True
except ImportError:
    EXCEL_SUPPORT = False

from database.models.gene_model import GeneRead


def clean_dataframe_spaces(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans a pandas DataFrame by stripping leading and trailing spaces from all string columns.

    Args:
        df (pd.DataFrame): The DataFrame to clean.

    Returns:
        pd.DataFrame: A cleaned DataFrame with stripped string columns.
    """
    df_cleaned = df.apply(lambda col: col.str.strip() if col.dtypes == 'object' else col)
    return df_cleaned

def read_and_clean_csv(file_path: str, columns: list = None) -> pd.DataFrame:
    """
    Reads a CSV file, selects specific columns, cleans leading/trailing spaces (including in column names), and returns the DataFrame.

    Args:
        file_path (str): The path to the CSV file.
        columns (list, optional): List of columns to select. If None, all columns will be read.

    Returns:
        pd.DataFrame: The cleaned DataFrame.
    """
    # Read the CSV file into a DataFrame
    df = pd.read_csv(file_path)

    # Clean the column names by stripping spaces
    df.columns = df.columns.str.strip()

    # If specific columns are provided, ensure they are stripped of spaces before comparison
    if columns is not None:
        columns = [col.strip() for col in columns]  # Clean the column names from the input
        df = df[columns]

    # Clean the dataframe by removing leading and trailing spaces in cell values
    df_cleaned = clean_dataframe_spaces(df)

    return df_cleaned

def read_and_clean_xlsx(file_path: str, columns: list = None, sheet_name: str = 0) -> pd.DataFrame:
    """
    Reads an Excel (.xlsx) file, selects specific columns, cleans leading/trailing spaces (including in column names), and returns the DataFrame.

    Args:
        file_path (str): The path to the Excel file.
        columns (list, optional): List of columns to select. If None, all columns will be read.
        sheet_name (str or int, optional): Sheet name or index to read. Defaults to the first sheet.

    Returns:
        pd.DataFrame: The cleaned DataFrame.
    """
    # Read the Excel file into a DataFrame
    df = pd.read_excel(file_path, sheet_name=sheet_name)

    # Clean the column names by stripping spaces
    df.columns = df.columns.str.strip()

    # If specific columns are provided, ensure they are stripped of spaces before comparison
    if columns is not None:
        columns = [col.strip() for col in columns]  # Clean the column names from the input
        df = df[columns]

    # Clean the dataframe by removing leading and trailing spaces in cell values
    df_cleaned = clean_dataframe_spaces(df)

    return df_cleaned

def save_uploaded_file_as_csv(file_path: str, upload_file: UploadFile):
    """
    Saves an UploadFile object as a CSV file to the specified file path.
    If the directory does not exist, it creates the directory.

    :param file_path: The complete file path where the file should be saved.
    :param upload_file: The UploadFile object to be saved.
    :return: The file path where the file was saved.
    """
    # Ensure the file path ends with '.csv'
    if not file_path.endswith('.csv'):
        file_path = f"{os.path.splitext(file_path)[0]}.csv"
    
    # Extract the directory from the file path
    directory = os.path.dirname(file_path)
    
    # Create the directory if it does not exist
    if not os.path.exists(directory):
        os.makedirs(directory)

    # Save the file as CSV to the specified location
    try:
        with open(file_path, "wb") as f:
            f.write(upload_file.file.read())  # Write the file content to disk
        return file_path
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file {upload_file.filename}: {str(e)}")
       
def save_dataframe_to_csv(file_path: str, dataframe: pd.DataFrame):
    """
    Saves a pandas DataFrame to the specified CSV file path.
    If the directory does not exist, it creates the directory.

    :param file_path: The complete file path where the CSV file should be saved.
    :param dataframe: The pandas DataFrame to be saved as a CSV file.
    :return: The file path where the CSV file was saved.
    """
    # Extract the directory from the file path
    directory = os.path.dirname(file_path)
    
    # Create the directory if it does not exist
    if not os.path.exists(directory):
        os.makedirs(directory)

    # Save the DataFrame to the specified CSV file path
    try:
        dataframe.to_csv(file_path, index=False)  # Save the DataFrame as a CSV file without the index
        return file_path
    except Exception as e:
        raise Exception(f"Failed to save DataFrame to CSV at {file_path}: {str(e)}")

def check_files_exist(file_paths: list, service_name: str):
    """
    Checks if all files in the provided list of file paths exist.
    If any file is missing, raises an HTTPException with a list of missing files
    and includes the service name in the exception message.

    :param file_paths: List of file paths to check.
    :param service_name: Name of the service for which files are being checked.
    :return: None if all files are present, otherwise raises HTTPException.
    """
    missing_files = [file_path for file_path in file_paths if not os.path.isfile(file_path)]

    if missing_files:
        missing_files_names = [os.path.basename(file_path) for file_path in missing_files]
        raise HTTPException(
            status_code=404,
            detail=f"Missing files for service '{service_name}': {', '.join(missing_files_names)}"
        )

def check_files_uploaded(*files: Union[UploadFile, str, None]):

    """
    Checks if all provided files are either None or empty strings.
    If so, raises an HTTPException with a 400 status code.

    :param files: Variable number of file arguments of type UploadFile, str, or None.
    :raises HTTPException: If all files are None or empty strings.
    """
    if all(file is None or file == '' for file in files):
        raise HTTPException(
            status_code=400,
            detail="No files were uploaded. Please upload at least one file for processing."
        )

def convert_uploadfile_to_dataframe(uploaded_file: UploadFile) -> pd.DataFrame:
    """
    Converts an uploaded file (CSV or Excel) to a pandas DataFrame.
    
    Args:
        uploaded_file (UploadFile): The uploaded file (CSV or Excel).
    
    Returns:
        pd.DataFrame: A pandas DataFrame containing the file contents.
    
    Raises:
        ValueError: If the file type is unsupported or there is an issue during reading.
    """
    # Extract the filename to determine the file extension
    filename = uploaded_file.filename

    try:
        # Check if the file is CSV
        if filename.endswith('.csv'):
            # Read the file contents into a pandas DataFrame
            contents = uploaded_file.file.read()
            df = pd.read_csv(io.StringIO(contents.decode("utf-8")))

        # Check if the file is Excel
        elif filename.endswith('.xlsx'):
            # Read the Excel file into a pandas DataFrame
            df = pd.read_excel(uploaded_file.file)

        else:
            raise ValueError("Unsupported file format. Please upload a CSV or Excel file.")

    except Exception as e:
        raise ValueError(f"Error processing file: {str(e)}")

    # Return the resulting DataFrame
    return df

def dataframe_to_csv_response(df: pd.DataFrame, file_name: str) -> StreamingResponse:
    """
    Converts a DataFrame into a downloadable CSV file response for FastAPI.

    Args:
        df (pd.DataFrame): The DataFrame to be converted to CSV.
        file_name (str): The name of the CSV file to be downloaded.

    Returns:
        StreamingResponse: A FastAPI StreamingResponse object containing the CSV file.
    """
    buffer = StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    response = StreamingResponse(buffer, media_type='text/csv')
    response.headers["Content-Disposition"] = f"attachment; filename={file_name}.csv"
    return response

def validate_file_type_and_size(file: UploadFile, allowed_extensions: list, max_size: int):
    """
    Validate the file's extension and size.
    :param file: The file to validate
    :param allowed_extensions: List of allowed file extensions
    :param max_size: Maximum allowed file size in bytes
    :return: None or raises HTTPException
    """
    # Check the file extension
    extension = file.filename.split(".")[-1]
    if extension.lower() not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"Invalid file type for {file.filename}. Allowed types: {allowed_extensions}")
    
    # Check the file size
    file_size = len(file.file.read())  # Get the file size in bytes
    file.file.seek(0)  # Reset file pointer
    if file_size > max_size:
        raise HTTPException(status_code=400, detail=f"File {file.filename} is too large. Max size allowed: {max_size / 1024 / 1024} MB")
    
def create_zip_response(dataframes: Dict[str, pd.DataFrame], zip_filename: str = "dataframes.zip") -> StreamingResponse:
    
    """
    Creates a zip file containing multiple CSVs from the provided DataFrames.

    Args:
        dataframes (Dict[str, pd.DataFrame]): A dictionary where keys are file names (without extension) and values are DataFrames.
        zip_filename (str): The name of the zip file to be downloaded (default is "dataframes.zip").

    Returns:
        StreamingResponse: A FastAPI StreamingResponse object containing the zip file.
    """
    buffer = BytesIO()

    # Create a new zip file in the in-memory buffer
    with ZipFile(buffer, "w") as zip_file:
        for file_name, df in dataframes.items():
            # Create a CSV buffer for each DataFrame
            csv_buffer = BytesIO()
            df.to_csv(csv_buffer, index=False)
            csv_buffer.seek(0)
            
            # Write the CSV buffer to the zip file
            zip_file.writestr(f"{file_name}.csv", csv_buffer.read())

    # Rewind buffer to the beginning
    buffer.seek(0)

    # Create and return the streaming response with the zip file
    return StreamingResponse(buffer, media_type="application/zip", headers={
        "Content-Disposition": f"attachment; filename={zip_filename}"
    })

def dataframe_to_json_response(df: pd.DataFrame) -> JSONResponse:
    """
    Converts a DataFrame into a JSON response for FastAPI.
    The DataFrame is converted to a dictionary where column names are keys and column values are lists of values.
    Empty cells in the DataFrame are replaced with "Not Available".

    Args:
        df (pd.DataFrame): The DataFrame to be converted to a JSON-compatible dictionary.

    Returns:
        JSONResponse: A FastAPI JSONResponse object containing the DataFrame data as a dictionary.
    """
    # Replace empty cells with "Not Available"
    df_filled = df.fillna("Not Available")
    
    # Convert the DataFrame to a dictionary with column names as keys and list of values as values
    data_as_dict = df_filled.to_dict(orient="list")
    
    # Return the JSON response using the dictionary
    return JSONResponse(content=data_as_dict)


def validate_and_convert_mapped_nodes_objs(mapped_nodes_df: pd.DataFrame) -> List[GeneRead]:
    """
    Validates that the DataFrame is a proper mapped nodes file from STEP_01 and converts it to GeneRead objects.
    """
    
    try:
        # Create a copy of the DataFrame with lowercase column names for validation
        df_for_validation = mapped_nodes_df.copy()
        df_for_validation.columns = df_for_validation.columns.str.lower()
        
        # Define required columns in lowercase
        required_columns = ['node_id', 'node_name', 'uniprot_name', 'alternative_names']
        missing_columns = [col for col in required_columns if col not in df_for_validation.columns]
        
        if missing_columns:
            # Convert back to original case for error message
            original_names = ['Node_ID', 'Node_Name', 'UniProt_Name', 'Alternative_Names']
            missing_original = [original_names[required_columns.index(col)] for col in missing_columns]
            raise HTTPException(
                status_code=400,
                detail=f"Invalid mapped nodes file. Missing required columns: {', '.join(missing_original)}"
            )

        # Convert DataFrame to list of dictionaries
        records = mapped_nodes_df.to_dict('records')
        gene_read_objects = []

        for record in records:
            # Handle alternative names - split on commas if string
            alternative_names = []
            alt_names = record['Alternative_Names']
            if isinstance(alt_names, str) and not pd.isna(alt_names):
                alternative_names = [name.strip() for name in alt_names.split(',')]
            elif isinstance(alt_names, list):
                alternative_names = alt_names
            
            gene_obj = GeneRead(
                id=record['Node_ID'],
                name=record['Node_Name'],
                uniprot_name=record['UniProt_Name'],
                ensemble_id=record['Ensemble_ID'],
                alternative_names=alternative_names
            )
            
            gene_read_objects.append(gene_obj)

        return gene_read_objects
    except Exception as e:
        #print exception stack trace
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error validating and converting mapped genes objects: {str(e)}")

