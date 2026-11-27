# import pandas as pd
# from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_PanDrugs_Data import update_drug_file_with_drug_targets
# from file_paths_enum import file_paths
# import utils

# # STEP 0: Check if all the required files are present for TTD processing.
# def check_required_files_ttd():
#     required_files = [
#         # TTD file
#         file_paths['TTD_target_step_02'],
#         # Original drug data and processed files
#         file_paths['therapeutics_drug_file'],
#         file_paths['processed_drug_file_therapeutics']
#     ]
#     # Check if all files exist, and raise an error if any are missing
#     utils.check_files_exist(required_files, "Update TTD and Original drug files")

# # Step 1: Process TTD .txt file with column filter and save as a DataFrame (optional CSV)
# def process_txt_file(input_file: str, output_csv_file: str = None, save_csv: bool = False, columns_to_retain: list = None) -> pd.DataFrame:
#     """
#     Processes the raw TTD .txt file and converts it into a structured DataFrame.
#     Optionally filters columns and saves as a CSV file for verification.

#     Args:
#         input_file (str): Path to the input .txt file containing TTD raw data.
#         output_csv_file (str): Path to the output .csv file where processed data will be saved (optional).
#         save_csv (bool): If True, saves the processed DataFrame as a CSV file.
#         columns_to_retain (list): List of column names to retain in the final DataFrame.

#     Returns:
#         pd.DataFrame: The processed TTD data as a DataFrame.
#     """
#     processed_data = []
#     current_target_id = None
#     data = {}

#     # Open the input file with a different encoding to avoid UnicodeDecodeError
#     with open(input_file, 'r', encoding='iso-8859-1') as infile:
#         for line in infile:
#             parts = line.strip().split('\t')

#             # Skip lines that are not relevant or are too short to contain valid data
#             if not parts or len(parts) < 2:
#                 continue

#             # If a new TARGETID is encountered, append the previous target data before processing the new one
#             if parts[1] == "TARGETID":
#                 if current_target_id and data:
#                     processed_data.append(data)
#                 current_target_id = parts[2]
#                 data = {
#                     'TARGETID': parts[2], 'FORMERID': '', 'UNIPROID': '', 'TARGNAME': '', 'GENENAME': '', 
#                     'TARGTYPE': '', 'SYNONYMS': '', 'FUNCTION': '', 'PDBSTRUC': '', 'BIOCLASS': '', 
#                     'ECNUMBER': '', 'SEQUENCE': '', 'DRUGINFO': []
#                 }

#             # Based on the type of data, store the corresponding information
#             elif parts[1] == "FORMERID":
#                 data['FORMERID'] = parts[2]
#             elif parts[1] == "UNIPROID":
#                 data['UNIPROID'] = parts[2]
#             elif parts[1] == "TARGNAME":
#                 data['TARGNAME'] = parts[2]
#             elif parts[1] == "GENENAME":
#                 data['GENENAME'] = parts[2]
#             elif parts[1] == "TARGTYPE":
#                 data['TARGTYPE'] = parts[2]
#             elif parts[1] == "SYNONYMS":
#                 data['SYNONYMS'] = parts[2]
#             elif parts[1] == "FUNCTION":
#                 data['FUNCTION'] = parts[2]
#             elif parts[1] == "PDBSTRUC":
#                 data['PDBSTRUC'] = parts[2]
#             elif parts[1] == "BIOCLASS":
#                 data['BIOCLASS'] = parts[2]
#             elif parts[1] == "ECNUMBER":
#                 data['ECNUMBER'] = parts[2]
#             elif parts[1] == "SEQUENCE":
#                 data['SEQUENCE'] = parts[2]
#             elif parts[1] == "DRUGINFO":
#                 # Collect drug information and append it to the 'DRUGINFO' list
#                 drug_info = {
#                     'TTD Drug ID': parts[2], 'Drug Name': parts[3], 'Highest Clinical Status': parts[4]
#                 }
#                 data['DRUGINFO'].append(drug_info)

#     # Append the last entry after finishing the loop
#     if current_target_id and data:
#         processed_data.append(data)

#     # Convert the processed data to a DataFrame for further use
#     ttd_data = []
#     for entry in processed_data:
#         if 'DRUGINFO' in entry:
#             for drug in entry['DRUGINFO']:
#                 row = {
#                     'TARGETID': entry.get('TARGETID', ''),
#                     'FORMERID': entry.get('FORMERID', ''),
#                     'UNIPROID': entry.get('UNIPROID', ''),
#                     'TARGNAME': entry.get('TARGNAME', ''),
#                     'GENENAME': entry.get('GENENAME', ''),
#                     'TARGTYPE': entry.get('TARGTYPE', ''),
#                     'SYNONYMS': entry.get('SYNONYMS', ''),
#                     'FUNCTION': entry.get('FUNCTION', ''),
#                     'PDBSTRUC': entry.get('PDBSTRUC', ''),
#                     'BIOCLASS': entry.get('BIOCLASS', ''),
#                     'ECNUMBER': entry.get('ECNUMBER', ''),
#                     'SEQUENCE': entry.get('SEQUENCE', ''),
#                     'TTD Drug ID': drug['TTD Drug ID'],
#                     'Drug Name': drug['Drug Name'],
#                     'Highest Clinical Status': drug['Highest Clinical Status']
#                 }
#                 ttd_data.append(row)

#     # Create DataFrame from the list of dictionaries
#     ttd_df = pd.DataFrame(ttd_data)

#     # Filter columns if columns_to_retain is specified
#     if columns_to_retain:
#         ttd_df = ttd_df[columns_to_retain]

#     # Conditionally save the DataFrame to a CSV file if requested
#     if save_csv and output_csv_file:
#         ttd_df.to_csv(output_csv_file, index=False, encoding='utf-8')
#         print(f"Processed TTD data saved to {output_csv_file} for verification purposes.")

#     return ttd_df

# #Step 4: Map gene targets to original dataframe based on drug names.
# def update_drug_file_with_drug_targets(original_drug_df: pd.DataFrame, processed_drug_df: pd.DataFrame, ttd_df: pd.DataFrame) -> pd.DataFrame:
#     """
#     Updates the original drug dataframe with targets from TTD data based on matching drug names.

#     Args:
#         original_drug_df (pd.DataFrame): DataFrame containing drug data with 'DRUG_NAME' column.
#         processed_drug_df (pd.DataFrame): DataFrame containing processed drug data with 'Processed_Drug_Name' and 'Unique_Drug_Name' columns.
#         ttd_df (pd.DataFrame): DataFrame containing TTD targets with 'Processed_Drug_Name' and 'targets' columns.

#     Returns:
#         pd.DataFrame: Updated drug dataframe with 'DRUG_TARGET_TTD' column containing gene targets from TTD.
#     """
#     # Ensure 'DRUG_TARGET_TTD' column exists in original_drug_df
#     if 'DRUG_TARGET_TTD' not in original_drug_df.columns:
#         original_drug_df['DRUG_TARGET_TTD'] = ''

#     # Merge ttd_df with processed_drug_df on 'Processed_Drug_Name'
#     merged_df = pd.merge(processed_drug_df, ttd_df, on="Processed_Drug_Name", how="left")

#     # Debugging: Check merged_df after merging
#     #print("Merged DataFrame after merging with TTD targets:")
#     #print(merged_df.head())

#     # Group by 'Unique_Drug_Name' and aggregate targets, ensuring uniqueness
#     grouped_targets = merged_df.groupby('Unique_Drug_Name')['targets'].agg(lambda x: ', '.join(pd.Series(x.dropna().unique()))).reset_index()

#     # Debugging: Check grouped targets
#     #print("Grouped targets DataFrame:")
#     #print(grouped_targets.head())

#     # Merge the grouped targets with original_drug_df on 'DRUG_NAME' matching with 'Unique_Drug_Name'
#     original_drug_df = pd.merge(original_drug_df, grouped_targets, left_on='DRUG_NAME', right_on='Unique_Drug_Name', how='left')

#     # Debugging: Check original_drug_df after merging with grouped targets
#     #print("Original Drug DataFrame after merging with grouped targets:")
#     #print original_drug_df.head())

#     # Update 'DRUG_TARGET_TTD' column in original_drug_df with aggregated targets
#     original_drug_df['DRUG_TARGET_TTD'] = original_drug_df['targets'].fillna(original_drug_df['DRUG_TARGET_TTD'])

#     # Clean up temporary columns if they exist
#     original_drug_df.drop(columns=['targets', 'Unique_Drug_Name'], inplace=True, errors='ignore')

#     return original_drug_df

# # Step 5: Wrapper function to process TTD and update original_drug
# def process_ttd_and_update_original_drug_df():
#     """
#     Wrapper function to process the TTD file and update th original_drug data with TTD targets.
#     """
#     try:
#         # Step 0: Check if all the required TTD and  original_drugSC files are present
#         check_required_files_ttd()  # Ensure all required files are present before processing

#         # Step 1: Process the TTD txt file with the desired columns
#         columns_to_keep = ['Drug Name', 'GENENAME']  # Specify the columns you want to retain
#         ttd_df = process_txt_file(
#             file_paths['TTD_target_step_02'],
#             output_csv_file=file_paths['TTD_processed_data_step_02'],
#             save_csv=True,
#             columns_to_retain=columns_to_keep
#         )

#         # Rename columns in `ttd_df` to match the structure expected by `update_drug_file_with_drug_targets`
#         ttd_df.rename(columns={'Drug Name': 'Processed_Drug_Name', 'GENENAME': 'targets'}, inplace=True)

#         # Step 2: Load the processed drugs data from CSV
#         processed_drugs_df = pd.read_csv(file_paths['processed_drug_file_therapeutics'])

#         # Step 3: Load the original_drug_df dataframe
#         original_drug_df = pd.read_csv(file_paths['therapeutics_drug_file'])

#         # Step 4: Update original_drug_df dataframe with TTD targets using the custom function
#         original_drug_df = update_drug_file_with_drug_targets(original_drug_df, processed_drugs_df, ttd_df)

#         # Step 5: Save the updated original_drug_df dataframe
#         save_updated_drug_data(original_drug_df, file_paths['therapeutics_drug_file'])

#         print("Original_drug_df data successfully updated with TTD targets.")
#     except Exception as e:
#         raise RuntimeError(f"Failed to process TTD and update original_drug_df: {str(e)}")
    


# if __name__ == "__main__":
#     process_ttd_and_update_original_drug_df()