import re
import pandas as pd

from file_paths_enum import file_paths


#used for processing clinical trial drug names

def process_drug_names():
    """
    Processes a pandas Series of unique drug names, splitting combined drug names, 
    separating drug names in parentheses, and ignoring concentrations in uM or signs in parentheses.

    Args:
        drug_series (pd.Series): Series containing unique drug names to process.
    
    Returns:
        pd.DataFrame: A DataFrame with two columns:
                      1. 'Unique_Drug_Name' containing the original drug name.
                      2. 'Processed_Drug_Name' containing the processed drug name.
    """


     # Load the saved file into a DataFrame
    df = pd.read_csv(file_paths["therapeutics_drug_file"])
    drug_series = df['DRUG_NAME']

    # Drop duplicates to get only unique drug names
    drug_series = drug_series.drop_duplicates().reset_index(drop=True)

    # Print the unique drug series and its length
    print("Unique Drug Series:")
    print(drug_series)
    
    # Count and print the number of unique drugs in the series
    unique_drugs_count = drug_series.nunique()
    print(f"\nTotal number of unique drugs: {unique_drugs_count}")

    # Initialize lists to store original and processed drug names
    original_drug_names = []
    processed_drug_names = []

    # Iterate over each drug name in the unique series
    for drug_name in drug_series:
        # Step 1: Split by commas (for cases like 'MetAP2 Inhibitor, A832234')
        split_by_comma = re.split(r',\s*', drug_name)

        for name in split_by_comma:
            # Step 2: Handle drug names in parentheses
            drug_names_in_parentheses = re.findall(r'\(([^()]*[^-])\)', name)

            # Step 3: Ignore drug concentrations in the form 'uM' (e.g., 'paclitaxel 5 uM' becomes 'paclitaxel')
            name_without_parentheses = re.sub(r'\s*\(.*?\)', '', name).strip()
            name_cleaned = re.sub(r'\s*\d+\s*uM', '', name_without_parentheses).strip()

            # Step 4: Add three combinations:
            if drug_names_in_parentheses:
                original_with_parentheses = re.sub(r'\(\d+ uM\)', '', name.strip())
                original_drug_names.append(drug_name)
                processed_drug_names.append(original_with_parentheses)

            # 2. Original name without parentheses
            if name_cleaned:
                original_drug_names.append(drug_name)
                processed_drug_names.append(name_cleaned)

            # 3. Names inside parentheses without concentration
            for parenthesis_name in drug_names_in_parentheses:
                cleaned_parenthesis_name = re.sub(r'\s*\d+\s*uM', '', parenthesis_name).strip()
                if cleaned_parenthesis_name:
                    original_drug_names.append(drug_name)
                    processed_drug_names.append(cleaned_parenthesis_name)

    # Convert the lists to a pandas DataFrame with two columns
    return pd.DataFrame({
        'Unique_Drug_Name': original_drug_names,
        'Processed_Drug_Name': processed_drug_names
    }).drop_duplicates().reset_index(drop=True)
