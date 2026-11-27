import os
import shutil


def extract_tsv_files():
    """
    Extract .tsv files from cancer-specific folders and move them to a new folder.
    The file locations are defined inside this function as a dictionary.
    """
    # Define the cancer folder mapping inside the function
    cancer_folder_mapping = {
    "Adrenal Gland": "Z:/07_ANC-Pipeline/~Data_Files/01_Adrenal_Gland",
    "Bile Duct": "Z:/07_ANC-Pipeline/~Data_Files/02_Bile_Duct",
    "Bladder": "Z:/07_ANC-Pipeline/~Data_Files/03_Bladder",
    "Bone": "Z:/07_ANC-Pipeline/~Data_Files/04_Bone",
    "Bone Marrow and Blood": "Z:/07_ANC-Pipeline/~Data_Files/05_Bone_Marrow_and_Blood",
    "Brain": "Z:/07_ANC-Pipeline/~Data_Files/06_Brain",
    "Breast": "Z:/07_ANC-Pipeline/~Data_Files/07_Breast",
    "Cervix": "Z:/07_ANC-Pipeline/~Data_Files/08_Cervix",
    "Colorectal": "Z:/07_ANC-Pipeline/~Data_Files/09_Colorectal",
    "Esophagus": "Z:/07_ANC-Pipeline/~Data_Files/10_Esophagus",
    "Eye": "Z:/07_ANC-Pipeline/~Data_Files/11_Eye",
    "Head And Neck": "Z:/07_ANC-Pipeline/~Data_Files/12_Head and Neck",
    "Kidney": "Z:/07_ANC-Pipeline/~Data_Files/13_Kidney",
    "Liver": "Z:/07_ANC-Pipeline/~Data_Files/14_Liver",
    "Lung": "Z:/07_ANC-Pipeline/~Data_Files/15_Lung",
    "Lymph Nodes": "Z:/07_ANC-Pipeline/~Data_Files/16_Lymph Nodes",
    "Nervous System": "Z:/07_ANC-Pipeline/~Data_Files/17_Nervous System",
    "Ovary": "Z:/07_ANC-Pipeline/~Data_Files/18_Ovary",
    "Pancreas": "Z:/07_ANC-Pipeline/~Data_Files/19_Pancreas",
    "Pleura": "Z:/07_ANC-Pipeline/~Data_Files/20_Pleura",
    "Prostate": "Z:/07_ANC-Pipeline/~Data_Files/21_Prostate",
    "Skin": "Z:/07_ANC-Pipeline/~Data_Files/22_Skin",
    "Soft Tissue": "Z:/07_ANC-Pipeline/~Data_Files/23_Soft Tissue",
    "Stomach": "Z:/07_ANC-Pipeline/~Data_Files/24_Stomach",
    "Testis": "Z:/07_ANC-Pipeline/~Data_Files/25_Testis",
    "Thymus": "Z:/07_ANC-Pipeline/~Data_Files/26_Thymus",
    "Thyroid": "Z:/07_ANC-Pipeline/~Data_Files/27_Thyroid",
    "Uterus": "Z:/07_ANC-Pipeline/~Data_Files/28_Uterus"
}


    # Define the output folder mapping for where the new folders should be created
    output_folder_mapping = {
    "Adrenal Gland": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Adrenal Gland",
    "Bile Duct": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Bile Duct",
    "Bladder": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Bladder",
    "Bone": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Bone",
    "Bone Marrow and Blood": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Bone Marrow and Blood",
    "Brain": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Brain",
    "Breast": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Breast",
    "Cervix": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Cervix",
    "Colorectal": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Colorectal",
    "Esophagus": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Esophagus",
    "Eye": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Eye",
    "Head And Neck": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Head and Neck",
    "Kidney": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Kidney",
    "Liver": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Liver",
    "Lung": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Lung",
    "Lymph Node": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Lymph Nodes",
    "Nervous System": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Nervous System",
    "Ovary": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Ovary",
    "Pancreas": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Pancreas",
    "Pleura": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Pleura",
    "Prostate": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Prostate",
    "Skin": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Skin",
    "Soft Tissue": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Soft Tissue",
    "Stomach": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Stomach",
    "Testis": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Testis",
    "Thyroid": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Thyroid",
    "Uterus": "Z:/07_ANC-Pipeline/~Data_Files_Extracted/Uterus"
}


    for cancer_name, cancer_folder in cancer_folder_mapping.items():
        print(f"Processing folder for cancer type: {cancer_name}")
        
        # Get the output folder from the mapping
        extracted_folder = output_folder_mapping.get(cancer_name, f"Extracted_{cancer_name}")
        
        # Create the new folder where the TSV files will be moved
        if not os.path.exists(extracted_folder):
            os.makedirs(extracted_folder)

        # Extract .tsv files from subfolders and move them to the new folder
        for root, dirs, files in os.walk(cancer_folder):
            for file in files:
                if file.endswith('.tsv'):
                    source_file_path = os.path.join(root, file)
                    dest_file_path = os.path.join(extracted_folder, file)
                    shutil.copy2(source_file_path, dest_file_path)
                    print(f"Extracted: {file}")

        # Check for the gdc_sample_sheet.tsv file in the main folder and move it
        sample_sheet_found = False
        for file in os.listdir(cancer_folder):
            if "gdc_sample_sheet" in file and file.endswith(".tsv"):
                sample_sheet_source = os.path.join(cancer_folder, file)
                sample_sheet_dest = os.path.join(extracted_folder, file)
                shutil.copy2(sample_sheet_source, sample_sheet_dest)
                print(f"Extracted sample sheet: {file}")
                sample_sheet_found = True

        # If no sample sheet was found, log that information
        if not sample_sheet_found:
            print(f"No sample sheet found for {cancer_name}.")

# Run the extraction process
extract_tsv_files()
