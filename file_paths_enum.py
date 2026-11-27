# File paths mapped by processing steps

from enum import Enum


file_paths = {
    # STEP_01: GDC DEGs Nodes
    'GDC_processed_files_base_dir': 'STEP_01_nodes_from_GDC_DEGs/processed_data_files',
    'GDC_Mutational_Frequency_Files': 'STEP_01_nodes_from_GDC_DEGs/raw_data_files/Mutational_Frequency',

    # STEP_02: Therapeutics Nodes
    'therapeutics_drug_file': 'STEP_02_nodes_from_therapeutics/raw_data_files/final_aggregated_drug_data.csv',
    'Repair_pathways_information': 'STEP_02_nodes_from_therapeutics/raw_data_files/repair_pathways/Repair_Pathway_Nodes.csv',

    # STEP_03: Cell Lines Nodes
    'processed_gdsc_data': 'STEP_03_nodes_from_cell_lines/processed_data_files/processed_gdsc_data.csv',

    # STEP_04: TSG/ONG/Driver Nodes
    'Panels_raw_data': 'STEP_04_nodes_from_TSG_ONG_Panels/raw_data_files/Cancer_Panels.csv',
    'TSG_ONG_Driver_processed_data': 'STEP_04_nodes_from_TSG_ONG_Panels/processed_data_files/TSG_ONG_Driver_data.csv',

    # STEP_05: Enrichment Nodes
    'gene_set_libraries_MSigDB': 'STEP_05_nodes_enrichment/raw_data_files/gene_set_libraries_MSigDB',
    'gene_set_libraries_Enrichr': 'STEP_05_nodes_enrichment/raw_data_files/gene_set_libraries_Enrichr',
    'protein_coding_genes_from_GDC': 'STEP_05_nodes_enrichment/raw_data_files/protein_coding_genes.csv'

}

class SUPABASE_FOLDER_PATHS(str, Enum):
    FILES_BUCKET = 'Files'
    # STEP_01: GDC DEGs Files
    GDC_DATA_FILES_EXTRACTED = '01_GDC_Data_Files_Extracted'
    GDC_PROCESSED_FILES_BASE_DIR = '02a_GDC_Processed_DEGs_Files'
    GDC_MUTATIONAL_FREQUENCY_FILES_BASE_DIR = '02b_GDC_Mutational_Frequency_Files'
    THERAPEUTICS_DRUG_FILE = '03_Therapeutics_Drug_File'
    CELL_LINES_FILE = '04_Cell_Lines_File'
    REPAIR_PATHWAYS_FILE = '05_Repair_Pathways_File'
    TSG_ONG_DRIVER_PANELS_FILES = '06_TSG_ONG_Driver_Panels_Files'
    ENRICHMENT_LIBRARY_FILES = '07_Enrichment_Library_Files'

