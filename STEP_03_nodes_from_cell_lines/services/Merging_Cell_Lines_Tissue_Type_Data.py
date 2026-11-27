import pandas as pd

def map_with_tissue_types(gdsc_df: pd.DataFrame , gdsc_cellLines_df: pd.DataFrame) -> pd.DataFrame:
    """
    Add Tissue Type and Sub-Tissue Types in the GDSC data frame by matching the cell lines column in the GDSC data frame and the cell lines column in the cell line data frame.

    Funtion also remove duplcate cell lines from gdsc cell line data frame.

    Parameters:
    gdsc_df: The combined GDSC DataFrame (containing both GDSC1 and GDSC2 data).
    gdsc_cellLines_df: The Cell Lines DataFrame containing 'Cell line Name', 'Tissue', and 'Tissue sub-type'.
    
    Returns:
    pd.DataFrame: Updated GDSC DataFrame with added 'Tissue' and 'Tissue Sub-Type' columns.
    """
    
    # Remove duplicates from the gdsc_cellLines_df based on 'Cell line Name'
    gdsc_cellLines_df = gdsc_cellLines_df.drop_duplicates(subset=['Cell line Name'])

    # Merge GDSC with the gdsc_cellLines_df on 'CELL_LINE_NAME' and 'Cell line Name'
    gdsc_merged = pd.merge(gdsc_df, 
                           gdsc_cellLines_df[['Cell line Name', 'Tissue', 'Tissue sub-type']],
                           left_on='CELL_LINE_NAME', right_on='Cell line Name', how='left')

    # Drop the 'Cell line Name' column since it's redundant after the merge
    gdsc_merged = gdsc_merged.drop(columns=['Cell line Name'])

    # Return the updated DataFrame
    return gdsc_merged
