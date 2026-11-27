# File paths for STEP_03_nodes_from_cell_lines

file_paths = {
    # GDSC Raw Data Files
    'gdsc1': 'gdsc_files/GDSC1_Data_File.xlsx',
    'gdsc2': 'gdsc_files/GDSC2_Data_File.xlsx',
    'cell_lines_file': 'gdsc_files/Cell_Lines_File.csv',
    'cancer_mapping': 'gdsc_files/Mapping_Cancer_Type.csv',
    
    # Processed GDSC Data
    'processed_gdsc_data': 'STEP_03_nodes_from_cell_lines/processed_data_files/processed_gdsc_data.csv',
    'processed_drugs_data': 'processed_files/processed_drugs_data.csv',
    
    # TTD Files
    'TTD_target': 'STEP_03_nodes_from_cell_lines/raw_data_files/ttd_files/TTD_target.txt',
    'TTD_processed_data': 'STEP_03_nodes_from_cell_lines/processed_data_files/TTD_processed.csv',
    
    # DrugBank Files
    'carrier_polypeptide': 'STEP_03_nodes_from_cell_lines/raw_data_files/drugbank_files/carrier_polypeptide.csv',
    'enzyme_polypeptide': 'STEP_03_nodes_from_cell_lines/raw_data_files/drugbank_files/enzyme_polypeptide.csv',
    'target_polypeptide': 'STEP_03_nodes_from_cell_lines/raw_data_files/drugbank_files/target_polypeptide.csv',
    'transporter_polypeptide': 'STEP_03_nodes_from_cell_lines/raw_data_files/drugbank_files/transporter_polypeptide.csv',
    'drugbank_vocab_file': 'STEP_03_nodes_from_cell_lines/raw_data_files/drugbank_files/drugbank_vocabulary.csv',
    
    # DrugBank Processed Files
    'drugbank_filtered': 'STEP_03_nodes_from_cell_lines/processed_data_files/drugbank_merged_file.csv',
    'drugbank_drug_targets_df': 'STEP_03_nodes_from_cell_lines/processed_data_files/drugbank_targets_combined.csv',
    
    # Output Files
    'detailed_gdsc_output': 'output_files/detailed_gdsc_output.csv',
    'summary_gdsc_output': 'output_files/summary_gdsc_output.csv'
} 