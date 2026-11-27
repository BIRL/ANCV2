import re
import pandas as pd

def process_drug_names(drug_df: pd.DataFrame) -> pd.DataFrame:
    """
    Processes a DataFrame with a 'Drug Name' column, generating processed variants.
    Returns a DataFrame with columns: 'Drug Name', 'Processed Drug Name'.
    """
    if 'Drug Name' not in drug_df.columns:
        raise ValueError("Input DataFrame must have a 'Drug Name' column.")
    drug_series = drug_df['Drug Name'].drop_duplicates().reset_index(drop=True)
    original_drug_names = []
    processed_drug_names = []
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
        'Drug Name': original_drug_names,
        'Processed Drug Name': processed_drug_names
    }).drop_duplicates().reset_index(drop=True)
