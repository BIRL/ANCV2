from fastapi import utils
import pandas as pd
import os
from utils import check_files_exist, save_dataframe_to_csv, read_and_clean_xlsx, read_and_clean_csv
from file_paths_enum import file_paths
from STEP_03_nodes_from_cell_lines.services.Merging_Cell_Lines_Tissue_Type_Data import map_with_tissue_types  
from STEP_03_nodes_from_cell_lines.services.Mapping_Cancer_Type import map_cancer_types
from STEP_03_nodes_from_cell_lines.services.processing_drug_names import process_drug_names


def process_gdsc_and_drug_files():
    """
    Main function for processing and mapping GDSC datasets, cell line data, and drug information.
    
    Steps involved:
    1. Reads and cleans GDSC1, GDSC2, and GDSC Cell Lines files as pandas dataframes.
    2. Concatenates GDSC1 and GDSC2 into a unified DataFrame.
    3. Adds tissue type and sub-tissue types from the GDSC cell line file.
    4. Adds cancer type from a manually created cancer type file.
    5. Saves the processed GDSC data to a CSV file.
    6. Processes the 'DRUG_NAME' column from the processed GDSC data to clean and normalize drug names.

    Returns:
        None
    """
    try:

        #STEP: 0 - check if all the required files are present.
        required_files = [
            file_paths['gdsc1'],
            file_paths['gdsc2'],
            file_paths['cell_lines_file'],
            file_paths['cancer_mapping']
        ]
        utils.check_files_exist(required_files, "Update GDSC and cancer mapping files")


        # STEP: 1 - Define columns and read GDSC data
        gdsc_columns = ['DATASET', 'COSMIC_ID', 'CELL_LINE_NAME', 'TCGA_DESC', 'DRUG_ID', 'DRUG_NAME', 'PUTATIVE_TARGET', 'PATHWAY_NAME', 'Z_SCORE']
        
        gdsc1_df = utils.read_and_clean_xlsx(file_paths['gdsc1'], columns=gdsc_columns)
        gdsc2_df = utils.read_and_clean_xlsx(file_paths['gdsc2'], columns=gdsc_columns)

        # STEP: 2 - Read and clean cell lines file
        cell_lines_columns = ['Cell line Name', 'Tissue', 'Tissue sub-type']
        gdsc_cell_lines_df = utils.read_and_clean_csv(file_paths['cell_lines_file'], columns=cell_lines_columns)

        # Concatenate GDSC1 and GDSC2 into a single DataFrame
        gdsc_df = pd.concat([gdsc1_df, gdsc2_df], ignore_index=True)

        # STEP: 3 - Merge GDSC with Cell Line Data
        gdsc_df = map_with_tissue_types(gdsc_df, gdsc_cell_lines_df)

        # STEP: 4 - Map Cancer Types
        gdsc_df = map_cancer_types(gdsc_df, file_paths['cancer_mapping'])

        # STEP 5: Save processed GDSC data using the utility function
        utils.save_dataframe_to_csv(file_paths['processed_gdsc_data'], gdsc_df)
        print(f"Processed GDSC data saved to: {file_paths['processed_gdsc_data']}")

        # STEP 6: Process and save drug names
        drug_series = gdsc_df['DRUG_NAME']
        processed_drugs_data = process_drug_names(drug_series)
        utils.save_dataframe_to_csv(file_paths['processed_drugs_data'], processed_drugs_data)
        print(f"Processed Drugs data saved to: {file_paths['processed_drugs_data']}")

    except Exception as e:
        print(f"Error in processing GDSC and Drug files: {e}")
        raise(e)

if __name__ == "__main__":
    process_gdsc_and_drug_files()


if __name__ == "__main__":
    process_gdsc_and_drug_files()
