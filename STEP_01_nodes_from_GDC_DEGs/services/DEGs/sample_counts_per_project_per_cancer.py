import os
import pandas as pd

def process_cancer_folders(input_folder, output_file):
    summary = []

    for cancer_type in os.listdir(input_folder):
        cancer_path = os.path.join(input_folder, cancer_type)
        if os.path.isdir(cancer_path):
            print(f"Processing cancer type folder: {cancer_type}")
            for root, dirs, files in os.walk(cancer_path):
                for file in files:
                    if 'gdc_sample_sheet' in file.lower() and file.endswith('.tsv'):
                        file_path = os.path.join(root, file)
                        print(f"Processing file: {file_path}")
                        df = pd.read_csv(file_path, sep='\t')
                        
                        if 'Project ID' not in df.columns or 'Sample Type' not in df.columns:
                            print(f"Skipping file {file_path} as it does not contain required columns")
                            continue
                        
                        for project_id in df['Project ID'].unique():
                            project_df = df[df['Project ID'] == project_id]
                            
                            # Split comma-separated values in 'Sample Type' column
                            sample_types = project_df['Sample Type'].str.split(',').explode().str.strip()
                            
                            primary_tumor_count = sample_types[sample_types == 'Primary Tumor'].shape[0]
                            solid_tissue_normal_count = sample_types[sample_types == 'Solid Tissue Normal'].shape[0]
                            
                            if cancer_type.lower() == 'bone marrow and blood':
                                blood_derived_normal_count = sample_types[sample_types == 'Blood Derived Normal'].shape[0]
                                bone_marrow_normal_count = sample_types[sample_types == 'Bone Marrow Normal'].shape[0]
                                primary_blood_derived_cancer_bone_marrow_count = sample_types[sample_types == 'Primary Blood Derived Cancer - Bone Marrow'].shape[0]
                                primary_blood_derived_cancer_peripheral_blood_count = sample_types[sample_types == 'Primary Blood Derived Cancer - Peripheral Blood'].shape[0]
                                
                                summary.append({
                                    'Cancer Type': cancer_type,
                                    'Project ID': project_id,
                                    'Primary Tumor': primary_tumor_count,
                                    'Solid Tissue Normal': solid_tissue_normal_count,
                                    'Blood Derived Normal': blood_derived_normal_count,
                                    'Bone Marrow Normal': bone_marrow_normal_count,
                                    'Primary Blood Derived Cancer - Bone Marrow': primary_blood_derived_cancer_bone_marrow_count,
                                    'Primary Blood Derived Cancer - Peripheral Blood': primary_blood_derived_cancer_peripheral_blood_count
                                })
                            else:
                                summary.append({
                                    'Cancer Type': cancer_type,
                                    'Project ID': project_id,
                                    'Primary Tumor': primary_tumor_count,
                                    'Solid Tissue Normal': solid_tissue_normal_count
                                })

    if summary:
        summary_df = pd.DataFrame(summary)
        summary_df.to_csv(output_file, index=False)
        print(f"Summary file created at: {output_file}")
    else:
        print("No data to write to summary file")

# Example usage
input_folder = 'Z:/07_ANC-Pipeline/~Data_Files_Extracted'
output_file = 'Z:/07_ANC-Pipeline/~Data_Files_Extracted/summary_stats_v1.csv'
process_cancer_folders(input_folder, output_file)