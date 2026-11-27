import pandas as pd
from STEP_03_nodes_from_cell_lines.services.processing_drug_names import process_drug_names



# Step 1: Process TTD .txt file with column filter and save as a DataFrame (optional CSV)
def process_txt_file(input_file: str, output_csv_file: str = None, save_csv: bool = False, columns_to_retain: list = None) -> pd.DataFrame:
    """
    Processes the raw TTD .txt file and converts it into a structured DataFrame.
    Optionally filters columns and saves as a CSV file for verification.

    Args:
        input_file (str): Path to the input .txt file containing TTD raw data.
        output_csv_file (str): Path to the output .csv file where processed data will be saved (optional).
        save_csv (bool): If True, saves the processed DataFrame as a CSV file.
        columns_to_retain (list): List of column names to retain in the final DataFrame.

    Returns:
        pd.DataFrame: The processed TTD data as a DataFrame.
    """
    processed_data = []
    current_target_id = None
    data = {}

    # Open the input file with a different encoding to avoid UnicodeDecodeError
    with open(input_file, 'r', encoding='iso-8859-1') as infile:
        for line in infile:
            parts = line.strip().split('\t')

            # Skip lines that are not relevant or are too short to contain valid data
            if not parts or len(parts) < 2:
                continue

            # If a new TARGETID is encountered, append the previous target data before processing the new one
            if parts[1] == "TARGETID":
                if current_target_id and data:
                    processed_data.append(data)
                current_target_id = parts[2]
                data = {
                    'TARGETID': parts[2], 'FORMERID': '', 'UNIPROID': '', 'TARGNAME': '', 'GENENAME': '', 
                    'TARGTYPE': '', 'SYNONYMS': '', 'FUNCTION': '', 'PDBSTRUC': '', 'BIOCLASS': '', 
                    'ECNUMBER': '', 'SEQUENCE': '', 'DRUGINFO': []
                }

            # Based on the type of data, store the corresponding information
            elif parts[1] == "FORMERID":
                data['FORMERID'] = parts[2]
            elif parts[1] == "UNIPROID":
                data['UNIPROID'] = parts[2]
            elif parts[1] == "TARGNAME":
                data['TARGNAME'] = parts[2]
            elif parts[1] == "GENENAME":
                data['GENENAME'] = parts[2]
            elif parts[1] == "TARGTYPE":
                data['TARGTYPE'] = parts[2]
            elif parts[1] == "SYNONYMS":
                data['SYNONYMS'] = parts[2]
            elif parts[1] == "FUNCTION":
                data['FUNCTION'] = parts[2]
            elif parts[1] == "PDBSTRUC":
                data['PDBSTRUC'] = parts[2]
            elif parts[1] == "BIOCLASS":
                data['BIOCLASS'] = parts[2]
            elif parts[1] == "ECNUMBER":
                data['ECNUMBER'] = parts[2]
            elif parts[1] == "SEQUENCE":
                data['SEQUENCE'] = parts[2]
            elif parts[1] == "DRUGINFO":
                # Collect drug information and append it to the 'DRUGINFO' list
                drug_info = {
                    'TTD Drug ID': parts[2], 'Drug Name': parts[3], 'Highest Clinical Status': parts[4]
                }
                data['DRUGINFO'].append(drug_info)

    # Append the last entry after finishing the loop
    if current_target_id and data:
        processed_data.append(data)

    # Convert the processed data to a DataFrame for further use
    ttd_data = []
    for entry in processed_data:
        if 'DRUGINFO' in entry:
            for drug in entry['DRUGINFO']:
                row = {
                    'TARGETID': entry.get('TARGETID', ''),
                    'FORMERID': entry.get('FORMERID', ''),
                    'UNIPROID': entry.get('UNIPROID', ''),
                    'TARGNAME': entry.get('TARGNAME', ''),
                    'GENENAME': entry.get('GENENAME', ''),
                    'TARGTYPE': entry.get('TARGTYPE', ''),
                    'SYNONYMS': entry.get('SYNONYMS', ''),
                    'FUNCTION': entry.get('FUNCTION', ''),
                    'PDBSTRUC': entry.get('PDBSTRUC', ''),
                    'BIOCLASS': entry.get('BIOCLASS', ''),
                    'ECNUMBER': entry.get('ECNUMBER', ''),
                    'SEQUENCE': entry.get('SEQUENCE', ''),
                    'TTD Drug ID': drug['TTD Drug ID'],
                    'Drug Name': drug['Drug Name'],
                    'Highest Clinical Status': drug['Highest Clinical Status']
                }
                ttd_data.append(row)

    # Create DataFrame from the list of dictionaries
    ttd_df = pd.DataFrame(ttd_data)

    # Filter columns if columns_to_retain is specified
    if columns_to_retain:
        ttd_df = ttd_df[columns_to_retain]

    # Conditionally save the DataFrame to a CSV file if requested
    if save_csv and output_csv_file:
        ttd_df.to_csv(output_csv_file, index=False, encoding='utf-8')
        print(f"Processed TTD data saved to {output_csv_file} for verification purposes.")

    return ttd_df

#Step 4: Map gene targets to GDSC dataframe based on drug names.
def update_gdsc_with_drug_targets(gdsc_df: pd.DataFrame, processed_drug_df: pd.DataFrame, ttd_df: pd.DataFrame) -> pd.DataFrame:
    """
    Updates the GDSC dataframe with targets from TTD data based on matching drug names.

    Args:
        gdsc_df (pd.DataFrame): DataFrame containing GDSC data with 'DRUG_NAME' column.
        processed_drug_df (pd.DataFrame): DataFrame containing processed drug data with 'Processed_Drug_Name' and 'Unique_Drug_Name' columns.
        ttd_df (pd.DataFrame): DataFrame containing TTD targets with 'Processed_Drug_Name' and 'targets' columns.

    Returns:
        pd.DataFrame: Updated GDSC dataframe with 'DRUG_TARGET_TTD' column containing gene targets from TTD.
    """
    # Ensure 'DRUG_TARGET_TTD' column exists in gdsc_df
    if 'DRUG_TARGET_TTD' not in gdsc_df.columns:
        gdsc_df['DRUG_TARGET_TTD'] = ''

    # Merge ttd_df with processed_drug_df on 'Processed_Drug_Name'
    merged_df = pd.merge(processed_drug_df, ttd_df, on="Processed_Drug_Name", how="left")

    # Debugging: Check merged_df after merging
    #print("Merged DataFrame after merging with TTD targets:")
    #print(merged_df.head())

    # Group by 'Unique_Drug_Name' and aggregate targets, ensuring uniqueness
    grouped_targets = merged_df.groupby('Unique_Drug_Name')['targets'].agg(lambda x: ', '.join(pd.Series(x.dropna().unique()))).reset_index()

    # Debugging: Check grouped targets
    #print("Grouped targets DataFrame:")
    #print(grouped_targets.head())

    # Merge the grouped targets with gdsc_df on 'DRUG_NAME' matching with 'Unique_Drug_Name'
    gdsc_df = pd.merge(gdsc_df, grouped_targets, left_on='DRUG_NAME', right_on='Unique_Drug_Name', how='left')

    # Debugging: Check gdsc_df after merging with grouped targets
    #print("GDSC DataFrame after merging with grouped targets:")
    #print(gdsc_df.head())

    # Update 'DRUG_TARGET_TTD' column in gdsc_df with aggregated targets
    gdsc_df['DRUG_TARGET_TTD'] = gdsc_df['targets'].fillna(gdsc_df['DRUG_TARGET_TTD'])

    # Clean up temporary columns if they exist
    gdsc_df.drop(columns=['targets', 'Unique_Drug_Name'], inplace=True, errors='ignore')

    return gdsc_df

def map_ttd_targets_to_drugs_cell_lines(processed_drug_df: pd.DataFrame, ttd_df: pd.DataFrame) -> pd.DataFrame:
    """
    Maps TTD gene targets (GENENAME) onto processed_drug_df['Processed Drug Name'],
    adds them as a new column 'Drug Targets TTD'. Preserves row order/count.
    """
    try:
        # 1. Build mapping: Drug Name -> comma-separated gene names
        ttd_target_map = (
            ttd_df.groupby("Drug Name")["GENENAME"]
            .apply(lambda genes: ", ".join(sorted(set(g for g in genes if pd.notna(g)))))
            .to_dict()
        )

        # 2. Map onto processed_drug_df (no merge, just .map)
        # Lowercase the keys for matching
        ttd_target_map = {k.lower(): v for k, v in ttd_target_map.items()}
        def clean_targets(val):
            if not isinstance(val, str) or val.strip() == "":
                return "not found"
            s = val.replace(";", ",").strip()  # Replace all colons with commas
            # Remove leading/trailing commas and spaces
            s = s.strip(',').strip()
            # Remove duplicate commas
            while ',,' in s:
                s = s.replace(',,', ',')
            # Remove duplicate commas
            while ',,' in s:
                s = s.replace(',,', ',')
            # Remove leading/trailing commas again if any
            s = s.strip(',').strip()
            if s == "" or s.lower() == "not found":
                return "not found"
            return s
        processed_drug_df["Drug Targets TTD"] = processed_drug_df["Processed Drug Name"].str.lower().map(
            lambda name: ttd_target_map.get(name, "not found")
        ).apply(clean_targets)
        return processed_drug_df
    except Exception as e:
        print(f"Error while mapping TTD targets to drugs: {e}")
        return pd.DataFrame(columns=["Drug Name", "Processed Drug Name", "Drug Targets TTD"])

