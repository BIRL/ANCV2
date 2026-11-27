import os
import requests
import json
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from file_paths_enum import file_paths

def config():
    """
    Returns the configuration dictionary for the clinical trials processing.
    """
    return {
        'base_url': "https://clinicaltrials.gov/api/v2/studies",
        'base_params': {
            'format': 'json',
            'markupFormat': 'markdown',
            'query.term': 'AREA[InterventionType]Drug',
            'filter.overallStatus': 'ACTIVE_NOT_RECRUITING|COMPLETED|ENROLLING_BY_INVITATION|RECRUITING|NOT_YET_RECRUITING',
            'pageSize': '1000'  # Set to the maximum page size
        },
        'fields': ["NCTId", "Condition", "InterventionName", "Phase", "InterventionType"],
        'terms_dict': {
            "Adrenal Gland": ["Adrenal Gland Cancer"],
            "Bile Duct": ["Bile Duct Cancer"],
            "Bladder": ["Bladder Cancer"],
            "Bone Marrow and Blood": ["Bone Marrow Cancer", "Blood Cancer", "Bone Marrow and Blood Cancer"],
            "Bone": ["Bone Cancer"],
            "Brain": ["Brain Cancer"],
            "Breast": ["Breast Cancer"],
            "Cervix": ["Cervix Cancer", "Cervical Cancer"],
            "Colorectal": ["Colorectal Cancer"],
            "Esophagus": ["Esophageal Cancer"],
            "Eye": ["Eye Cancer"],
            "Head and Neck": ["Head and Neck Cancer"],
            "Kidney": ["Kidney Cancer"],
            "Liver": ["Liver Cancer"],
            "Lung": ["Lung Cancer"],
            "Lymph Nodes": ["Lymph Nodes Cancer"],
            "Nervous System": ["Nervous System Cancer"],
            "Ovary": ["Ovary Cancer", "Ovarian Cancer"],
            "Pancreas": ["Pancreatic Cancer"],
            "Pleura": ["Pleural Cancer"],
            "Prostate": ["Prostate Cancer"],
            "Soft Tissue": ["Soft Tissue Cancer"],
            "Skin": ["Skin Cancer"],
            "Stomach": ["Stomach Cancer"],
            "Testis": ["Testes Cancer", "Testicular Cancer"],
            "Thymus": ["Thymus Cancer"],
            "Thyroid": ["Thyroid Cancer"],
            "Uterus": ["Uterine Cancer"]
        }
    }

# Function to fetch data from API, convert to DataFrame, and return it
def fetch_and_convert_to_dataframe(cancer_type, term, config):
    page_token = None
    fields_param = ",".join(config['fields'])  # Join the fields into a comma-separated string
    all_studies = []  # To store all studies data

    while True:
        # Set up the query parameters
        params = config['base_params'].copy()
        params['query.cond'] = term
        params['fields'] = fields_param
        if page_token:
            params['pageToken'] = page_token

        # Make the API request
        try:
            print(f"Fetching data for cancer type: {cancer_type}, term: {term}, pageToken: {page_token}")
            response = requests.get(config['base_url'], params=params)
            response.raise_for_status()
            data = response.json()

            # Collect the studies data
            if data.get('studies'):
                for study in data['studies']:
                    # Extract the phases (if present)
                    phases = ', '.join(study['protocolSection'].get('designModule', {}).get('phases', []))

                    # Extract drug names where the type is 'DRUG'
                    interventions = study['protocolSection'].get('armsInterventionsModule', {}).get('interventions', [])
                    drug_names = ', '.join([i['name'] for i in interventions if i.get('type') == 'DRUG'])

                    # Safely get the fields, handling cases where data is missing
                    study_data = {
                        'NCTId': study['protocolSection']['identificationModule'].get('nctId', None),
                        'Condition': ', '.join(study['protocolSection']['conditionsModule'].get('conditions', [])),
                        'InterventionName': drug_names,  # Using the extracted drug names
                        'Phase': phases,  # Using the extracted phases
                        'InterventionType': ', '.join(study['protocolSection'].get('interventionModule', {}).get('interventionType', [])),
                        'CancerType': cancer_type  # Adding cancer type to each row
                    }
                    all_studies.append(study_data)

            # Check for the next page token
            page_token = data.get('nextPageToken')
            if not page_token:
                break  # Exit the loop if no more pages are available

        except requests.exceptions.RequestException as e:
            print(f"An error occurred while fetching data for term: {term}: {e}")
            break

    # Convert the collected studies into a DataFrame
    return pd.DataFrame(all_studies)

# Function for multithreading
def fetch_cancer_type_data(cancer_type, terms, config):
    cancer_df = pd.DataFrame()
    for term in terms:
        term_df = fetch_and_convert_to_dataframe(cancer_type, term, config)
        if not term_df.empty:
            cancer_df = pd.concat([cancer_df, term_df], ignore_index=True)
    return cancer_df

# Main function to control the flow using multithreading and return the processed DataFrame
def acquire_data_from_clinical_trials(config=config()):  # Change made here to call config() instead of passing the function
    # Create an empty DataFrame to hold all the merged data
    clinical_trials_df = pd.DataFrame()

    # Use ThreadPoolExecutor to fetch data concurrently
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = []
        for cancer_type, terms in config['terms_dict'].items():
            futures.append(executor.submit(fetch_cancer_type_data, cancer_type, terms, config))

        # As each future completes, merge its result into the clinical trial DataFrame
        for future in futures:
            cancer_df = future.result()
            if not cancer_df.empty:
                clinical_trials_df = pd.concat([clinical_trials_df, cancer_df], ignore_index=True)

    # Merge SOURCE and NCTId columns and drop unwanted columns
    clinical_trials_df['SOURCE'] = clinical_trials_df.apply(lambda x: f"Clinical Trial - {x['NCTId']}", axis=1)
    
    # Drop 'NCTId' and 'Condition' columns
    clinical_trials_df.drop(columns=['NCTId', 'Condition','InterventionType'], inplace=True)

    # Rename columns to match the format for further processing
    clinical_trials_df = clinical_trials_df.rename(columns={
        'InterventionName': 'DRUG_NAME',
        'CancerType': 'CLINICAL_TRIAL_FOR_CANCER_TYPE',
        'Phase': 'CLINICAL_TRIAL_PHASE'
    })

    # Save the clinical trials DataFrame as a CSV file
    processed_csv_path = file_paths['clinical_trials_data']
    clinical_trials_df.to_csv(processed_csv_path, index=False)
    print(f"Processed CSV file saved: {processed_csv_path}")

    # Return the clinical trials DataFrame for further processing
    return clinical_trials_df



def update_clinical_trial_category(aggregator_df: pd.DataFrame, clinical_trials_df: pd.DataFrame) -> pd.DataFrame: #found no drug which mapped 100%
    """
    Function to update the 'CATEGORY' column in clinical_trials_df based on matching 'DRUG_NAME' 
    from aggregator_df. If no match is found or category is missing, it assigns 'Unclassified'.

    Parameters:
    aggregator_df (pd.DataFrame): DataFrame containing drug names and their corresponding categories.
    clinical_trials_df (pd.DataFrame): DataFrame containing drug names where the category needs to be updated.

    Returns:
    pd.DataFrame: Updated clinical_trials_df with the 'CATEGORY' column filled.
    """
    # Initialize the CATEGORY column in clinical_trials_df with 'Unclassified'
    clinical_trials_df['CATEGORY'] = 'Unclassified'  # Default value for unmatched drugs

    # Create a dictionary from the aggregator dataframe for faster lookup
    aggregator_dict = aggregator_df.set_index('DRUG_NAME')['CATEGORY'].to_dict()

    # Update the CATEGORY column in clinical_trials_df
    clinical_trials_df['CATEGORY'] = clinical_trials_df['DRUG_NAME'].apply(
        lambda drug_name: aggregator_dict.get(drug_name, 'Unclassified')
    )

    return clinical_trials_df

    

def merge_aggregator_clinical_trials(aggregator_df, clinical_trials_df):
    """
    Merge clinical trials data (clinical_trials_df) into the aggregator file (aggregator_df).
    Append new rows from clinical_trials_df below the existing rows in aggregator_df.
    Ensure that existing rows from clinical_trials_df are updated without touching
    the original rows from aggregator_df.
    
    Args:
        aggregator_df (pd.DataFrame): The aggregator dataframe.
        clinical_trials_df (pd.DataFrame): The clinical trials dataframe.
    
    Returns:
        pd.DataFrame: Updated aggregator_df with clinical trials rows appended and updated.
    """
    
    merged_df = pd.concat([aggregator_df, clinical_trials_df], ignore_index=True);
    return merged_df    




if __name__ == "__main__":
    try:
        # Step 1: Acquire clinical trials data
        clinical_trials_df = acquire_data_from_clinical_trials()

        # Step 2: Load aggregator data
        aggregator_file_path = file_paths['therapeutics_drug_file']
        aggregator_df = pd.read_csv(aggregator_file_path)

        # Step 3: Update the CATEGORY column in the clinical trials dataframe based on aggregator data
        try:
            clinical_trials_df = update_clinical_trial_category(aggregator_df, clinical_trials_df)
            print("CATEGORY column updated successfully in the clinical trials dataframe.")
        except Exception as e:
            print(f"Error occurred while updating CATEGORY column in clinical trials dataframe: {str(e)}")

        # Step 4: Merge aggregator data with clinical trials data
        merged_df = merge_aggregator_clinical_trials(aggregator_df, clinical_trials_df)

        # Step 5: Save the merged DataFrame to a CSV file
        merged_csv_path = file_paths['therapeutics_drug_file']
        merged_df.to_csv(merged_csv_path, index=False)
        print(f"Merged data saved to {merged_csv_path}")

    except Exception as e:
        print(f"An error occurred during the process: {str(e)}")
