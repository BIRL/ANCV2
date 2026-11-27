import json
import supabase_services
from supabase_services.supabase_client import supabase_client
from urllib.parse import quote
import os
import pandas as pd
import requests
import io
import time
import logging
from typing import Union
from file_paths_enum import SUPABASE_FOLDER_PATHS


def search_file_in_dir(bucket_name: str, directory_path: str, search_query: str) -> list:
    """
    Searches for files in a directory in a Supabase Storage bucket.
    Handles pagination to search through all files.

    Args:
        bucket_name (str): The name of the storage bucket.
        directory_path (str): The path to the directory in the bucket.
        search_query (str): The search query to match file names.

    Returns:
        list: A list of file paths matching the search query.
    """
    try:
        # Get all files using the paginated function
        all_files = list_all_files_in_a_directory(bucket_name, directory_path)
        
        # Filter files where search_query is a substring of the file name
        filtered_response = [item for item in all_files if search_query.lower() in item['name'].lower()]
        
        return filtered_response
    except Exception as e:
        raise RuntimeError(f"Error searching files in directory in Supabase: {e}")

def list_all_files_in_a_directory(bucket_name: str, directory_path: str, max_retries: int = 3):
    """List all files in a Supabase storage directory with retry logic."""
    retries = 0
    while retries < max_retries:
        try:
            supabase = supabase_client
            all_files = []
            offset = 0
            limit = 100  # Supabase's maximum limit per request
            
            while True:
                response = supabase.storage.from_(bucket_name).list(
                    directory_path,
                    options={"limit": limit, "offset": offset}
                )
                
                if not response:  # No more files to fetch
                    break
                    
                all_files.extend(response)
                if len(response) < limit:  # Last page
                    break
                    
                offset += limit
                
            return all_files
        except Exception as e:
            retries += 1
            if retries == max_retries:
                raise RuntimeError(f"Failed to list files after {max_retries} retries. Error: {str(e)}")
            logging.warning(f"Attempt {retries} failed. Retrying in 1 second...")
            time.sleep(1)  # Wait before retrying

def get_public_url_for_file(bucket_name: str, file_path: str) -> str:
    """
    Gets the public URL for a file in Supabase Storage.

    Args:
        bucket_name (str): The name of the storage bucket.
        file_path (str): The path to the file in the bucket.

    Returns:
        str: The public URL of the file.
    """
    try:
        # Get the public URL for the file using Supabase's method
        supabase = supabase_client
        url = supabase.storage.from_(bucket_name).get_public_url(file_path)
        
        # Clean up the URL by removing any trailing question mark
        url = url.rstrip('?')
        
        # Encode only the file path portion of the URL
        # First find where the actual file path starts
        path_start = url.find(bucket_name)
        if path_start != -1:
            # Split URL into base and path parts
            base_part = url[:path_start]
            path_part = url[path_start:]
            # Encode only the path part, preserving slashes
            encoded_path = quote(path_part, safe='/')
            url = base_part + encoded_path
            
        return url
    except Exception as e:
        raise RuntimeError(f"Error getting public URL for file in Supabase: {e}")

def upload_file_to_supabse(bucket_name: str, file_path: str, file_content: bytes, file_options: dict) -> str:
    """
    Upload a file to Supabase storage with retry support.

    Args:
        bucket_name (str): Name of the storage bucket
        file_path (str): Path where the file should be stored
        file_content (bytes): Content of the file to upload
        file_options (dict, optional): Additional options for file upload

    Returns:
        str: Public URL of the uploaded file
    """
    try:
        supabase = supabase_client
        MAX_RETRIES = 3
        RETRY_DELAY = 1  # Initial delay in seconds
        
        # Upload with retries
        for attempt in range(MAX_RETRIES):
            try:
                supabase.storage.from_(bucket_name).upload(
                    path=file_path,
                    file=file_content,
                    file_options=file_options
                )
                break
            except Exception as e:
                if attempt == MAX_RETRIES - 1:
                    raise Exception(f"Failed to upload file after {MAX_RETRIES} attempts: {str(e)}")
                time.sleep(RETRY_DELAY * (2 ** attempt))  # Exponential backoff
        
        # Get and return the public URL
        return supabase.storage.from_(bucket_name).get_public_url(file_path)
        
    except Exception as e:
        raise Exception(f"Error uploading file to Supabase: {str(e)}")

def read_as_pd_df(bucket_name: str, file_path: str, **kwargs) -> pd.DataFrame:
    """
    Reads a file from Supabase Storage directly into a pandas DataFrame.
    Handles downloading and parsing with retries and proper error handling.

    Args:
        bucket_name (str): The name of the storage bucket.
        file_path (str): The path to the file in the bucket.
        **kwargs: Additional arguments to pass to pd.read_csv
            Common kwargs:
            - sep: Delimiter to use (default ',')
            - skiprows: Number of rows to skip (default 0)
            - usecols: List of columns to read
            - header: Header row number (default 'infer')

    Returns:
        pd.DataFrame: The parsed DataFrame

    Raises:
        RuntimeError: If there's an error reading or parsing the file
    """
    try:
        # Get public URL for the file
        file_url = get_public_url_for_file(bucket_name, file_path)
        
        if not file_url:
            raise RuntimeError(f"File not found at {file_path}")
        
        # Download the file content using requests with retries
        max_retries = 3
        retry_delay = 1  # Initial delay in seconds
        last_exception = None

        for attempt in range(max_retries):
            try:
                df = pd.read_csv(file_url, low_memory=False, **kwargs)
                return df               
            except requests.exceptions.RequestException as e:
                last_exception = e
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                
                continue
                
        raise RuntimeError(f"Failed to download file after {max_retries} attempts: {last_exception}")
        
    except pd.errors.EmptyDataError:
        raise RuntimeError(f"The file at {file_path} is empty or contains no valid data")
    except Exception as e:
        raise RuntimeError(f"Error reading file from Supabase as DataFrame: {str(e)}")

def upload_zip_file(bucket: str, path_in_bucket: str, zip_file: Union[io.BytesIO, str]) -> str:
    """
    Uploads a zip file to Supabase Storage from an in-memory buffer or filesystem path.
    """
    try:
        if isinstance(zip_file, str):
            with open(zip_file, "rb") as file_handle:
                zip_bytes = file_handle.read()
        else:
            zip_file.seek(0)
            zip_bytes = zip_file.getvalue()

        file_options = {
            "contentType": "application/zip",
            "upsert": "true"
        }

        return upload_file_to_supabse(bucket, path_in_bucket, zip_bytes, file_options)

    except Exception as e:
        raise RuntimeError(f"Error uploading zip file to Supabase: {str(e)}")

def upload_dict_as_json(bucket: str, path_in_bucket: str, data_dict: dict) -> str:
    """
    Uploads a Python dictionary as a JSON file to Supabase Storage.

    Args:
        bucket (str): The name of the bucket in Supabase Storage.
        path_in_bucket (str): The desired file path and name within the bucket (e.g., "folder/data.json").
        data_dict (dict): The Python dictionary to upload.

    Returns:
        str: The public URL of the uploaded JSON file.

    Raises:
        RuntimeError: If there's an error during upload or JSON conversion.
    """
    try:        
        # Create a BytesIO buffer and write JSON directly to it
        json_bytes = json.dumps(data_dict, indent=2).encode('utf-8')

        #File options for JSON upload
        file_options = {
            "contentType": "application/json",
            "upsert": "true"
        }
        # Upload the JSON bytes to Supabase
        return upload_file_to_supabse(bucket, path_in_bucket, json_bytes, file_options)
        
    except Exception as e:
        raise RuntimeError(f"Error uploading dictionary as JSON to Supabase: {str(e)}")