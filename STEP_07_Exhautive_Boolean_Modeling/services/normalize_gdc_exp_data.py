import numpy as np
import pandas as pd
from utilities import utils

@utils.log_execution_time
def clip_normalize_exp_data(data: np.ndarray) -> np.ndarray:
    """
    Normalize the expression data using min-max normalization and clip values to [0,1]
    
    Args:
        data (np.ndarray): Numpy array containing expression data
        
    Returns:
        np.ndarray: Normalized expression data
    """
    try:
        if data.size == 0:
            raise ValueError("Empty data provided")

        # Clip values to 3 standard deviations from the mean
        mean = np.mean(data)
        std = np.std(data)
        data = np.clip(data, mean - 3*std, mean + 3*std)

        # Min-max normalization
        min_val = np.min(data)
        max_val = np.max(data)
        
        if min_val == max_val:
            raise ValueError("Data has no variance (min equals max)")
            
        normalized_data = (data - min_val) / (max_val - min_val)
        
        return normalized_data
        
    except Exception as e:
        raise Exception(f"Error in normalizing data: {str(e)}")

@utils.log_execution_time
def normalize_exp_data(data: np.ndarray) -> np.ndarray:
    """
    Normalize the expression data using a specialized formula:
    g_ij = min(0.999, max(0.01, (e_ij - e_min_j + 0.01) / (e_max_j - e_min_j + 0.01)))
    
    This function normalizes each column (feature) independently.
    
    Args:
        data (np.ndarray): Numpy array containing expression data with shape (samples, features)

    Returns:
        np.ndarray: Normalized expression data with the same shape as input
    """
    try:
        if data.size == 0 or data.ndim == 1:
            raise ValueError("Invalid data provided")
            
        # Calculate min and max for each column (axis=0)
        min_vals = np.min(data, axis=0)
        max_vals = np.max(data, axis=0)
        
        # Apply the normalization formula for each column:
        # g_ij = min(0.999, max(0.01, (e_ij - e_min_j + 0.01) / (e_max_j - e_min_j + 0.01)))
        
        # Broadcast subtraction across rows for each column
        numerator = data - min_vals + 0.01
        denominator = max_vals - min_vals + 0.01
        
        # Perform the division (broadcasting handles alignment)
        normalized_data = numerator / denominator
        
        # Apply the min and max bounds
        normalized_data = np.maximum(0.01, normalized_data)
        normalized_data = np.minimum(0.999, normalized_data)

        # check if the matrix has zero or one values
        if np.any(normalized_data == 0) or np.any(normalized_data == 1):
            raise ValueError("Normalized data contains zero or one values")
        
        return normalized_data
        
    except Exception as e:
        raise Exception(f"Error in normalizing data: {str(e)}")

@utils.log_execution_time(pipeline_step="11_normalize_sample_data")
def normalize_sample_data(data: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize a pandas DataFrame using the formula:
    g_ij = min(0.999, max(0.01, (e_ij - e_min_j + 0.01) / (e_max_j - e_min_j + 0.01)))

    Args:
        data (pd.DataFrame): The input DataFrame to be normalized.

    Returns:
        pd.DataFrame: A normalized DataFrame with the same index and columns.

    Raises:
        ValueError: If the DataFrame is empty or contains non-numeric values.
    """
    if data.empty:
        raise ValueError("The input DataFrame is empty.")

    try:
        # Make a copy to avoid modifying the original
        df = data.copy()
        original_columns = df.columns.tolist()
        
        # Normalize each column using the specialized formula
        for column in df.columns:
            min_val = df[column].min()
            max_val = df[column].max()
            
            # Apply the formula:
            # g_ij = min(0.999, max(0.01, (e_ij - e_min_j + 0.01) / (e_max_j - e_min_j + 0.01)))
            numerator = df[column] - min_val + 0.01
            denominator = max_val - min_val + 0.01
            
            normalized_values = numerator / denominator
            df[column] = np.minimum(0.999, np.maximum(0.01, normalized_values))
        
        # Verify column preservation
        if not all(col in df.columns for col in original_columns):
            raise ValueError("Column headers were not preserved during normalization")
            
        return df
        
    except Exception as e:
        raise RuntimeError(f"An error occurred during normalization: {e}")