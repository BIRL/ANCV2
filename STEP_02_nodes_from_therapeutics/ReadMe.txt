Project Overview
This document explains the flow of the code that processes clinical trials and drug data, merges data from various sources, and provides the user with detailed and summarized outputs in the form of JSON and CSV files.

The system performs the following operations:

Aggregating Existing Data: Reads a drug dataset (aggregator DataFrame).
Fetching Data from Clinical Trials: Fetches clinical trials data using the ClinicalTrials API based on specific cancer types and conditions.
Merging Data: Merges the clinical trials data with the existing aggregator DataFrame to consolidate information.
Target Mapping: For the merged data, it maps targets to drugs using DrugBank, TTD (Therapeutic Target Database), and PanDrugs sources.
Generating Detailed and Summary Outputs: The merged data is processed into two outputs:
A detailed CSV file that contains the full information.
A summarized CSV file that contains unique nodes (drug targets) and their sources.
Code Structure and Flow
Step 1: Aggregator DataFrame
The code starts with an existing drug dataset, which is read as a DataFrame (aggregator_df). This dataset serves as the base for merging new information and performing further data analysis.

The aggregator_df is loaded from a predefined file location (file_paths['therapeutics_drug_file']).

Step 2: Acquiring Clinical Trials Data
Clinical trial data is fetched from the ClinicalTrials API based on the cancer types defined in the request. The clinical trial data is filtered for relevant cancer types and trial phases (Phase I, II, III, IV). The fetched data includes the drug names, phases of trials, and other relevant fields, which are processed and stored in a DataFrame (clinical_trials_df).

The acquire_data_from_clinical_trials() function handles this operation. It retrieves data through multiple threads for faster processing using the ThreadPoolExecutor. The data is then transformed into a usable format using Pandas.

Step 3: Merging Clinical Trials Data with Aggregator Data
After fetching clinical trials data, it is merged with the original aggregator data (aggregator_df). The merging operation appends the clinical trials information to the aggregator DataFrame while updating existing entries based on matching drug names.

The merging is handled by the merge_aggregator_clinical_trials() function. The merged data is saved back as a CSV file for future use.

Step 4: Mapping Drug Targets
The code performs three separate operations for fetching and mapping drug targets:

DrugBank Targets: Fetches drug targets from the DrugBank database. The function process_drugbank_and_update_original_drug_file() loads multiple DrugBank files, filters them for human-related data, and maps the targets to the drugs in the aggregator DataFrame.
TTD Targets: Fetches drug targets from the Therapeutic Target Database (TTD). The function process_ttd_and_update_original_drug_df() reads the TTD data and maps the corresponding drug targets to the existing drug names.
PanDrugs Targets: Uses the PanDrugs API to fetch drug targets for the drugs in the aggregator DataFrame. The function update_original_drug_df_with_pandrugs() handles this mapping.
Each of these steps updates the original drug data with respective targets from DrugBank, TTD, and PanDrugs, adding target-related information to the appropriate columns.

Step 5: Filtering Data Based on User Input
The user provides input through the API in the form of a JSON request. This input includes:

Cancer Type: A specific cancer type (e.g., Breast Cancer, Lung Cancer).
FDA Approval Status: Whether to include FDA-approved therapies.
Therapy Category: Categories like Chemotherapy, Targeted Therapy, Immunotherapy, Hormonal Therapy, or Unclassified.
Clinical Trials: Whether to include data from clinical trials.
Phases: The clinical trial phases to filter by (Early Phase I, Phase I, Phase II, etc.).
The filtering is performed by the filter_therapeutics_df() function, which takes the DataFrame and filters the data based on the user’s request. It considers both FDA-approved drugs and clinical trial data.

Step 6: Reordering the Columns
Once the filtered DataFrame is created, the columns are reordered to ensure a specific format. The reorder_columns() function reorders the columns as follows:

DRUG_NAME
CATEGORY
FDA_APPROVED_FOR_CANCER_TYPE
CLINICAL_TRIAL_FOR_CANCER_TYPE
CLINICAL_TRIAL_PHASE
SOURCE
DRUG_TARGET_PANDRUGS
DRUG_TARGET_TTD
DRUG_TARGET_DRUGBANK
Step 7: Summarizing Data
The system generates a summary DataFrame (summary_df), which extracts unique nodes (drug targets) from PanDrugs, TTD, and DrugBank. Each unique target is aggregated along with its source(s). The summary shows which database each target came from (e.g., TTD, DrugBank, or PanDrugs).

This is handled by the summary_df() function, which outputs a DataFrame with two columns: Node List and Node Source.

Step 8: Output Generation
Finally, the filtered and summarized data is returned in two formats:

JSON Format: If requested, the detailed and summary data is converted into a JSON object and returned via the API.
CSV Format: If the user requests CSV files, both the detailed and summary data are saved as CSV files and provided as a downloadable ZIP archive.
The create_zip_response() function generates a ZIP file containing both the detailed and summary CSVs.

API Endpoints
1. /get-therapeutics-data/
Method: POST
Description: Filters therapeutic data based on user input and returns detailed and summarized information as JSON or CSV.
Parameters: Cancer type, FDA approval status, therapy category, clinical trials, phases.
Output: JSON or ZIP file containing detailed and summary CSVs.
2. /Upload_therapeutics_data_and_processing/
Method: POST
Description: Allows users to upload therapeutics drug data, merges it with clinical trials data, and processes drug names.
Output: CSV file with the updated drug data.
3. /Update_therapeutics_df_with_Pandrugs/
Method: POST
Description: Updates the drug data with PanDrugs targets.
Output: Confirmation message.
4. /Update_therapeutics_df_with_TTD/
Method: POST
Description: Updates the drug data with TTD targets using the uploaded TTD file.
Output: Confirmation message.
5. /Update_therapeutics_df_with_drugbank/
Method: POST
Description: Uploads DrugBank files and updates the drug data with DrugBank targets.
Output: Confirmation message.
Pydantic Schema
The Pydantic schema (DruggableNodesRequest) defines the structure of the API request input:

cancer_type: Specifies the type of cancer.
fda_approved: Whether to include FDA-approved therapies.
category: List of therapy categories (optional).
clinical_trial: Whether to include clinical trials data.
phases: List of clinical trial phases (optional).
response_as_csv_file: Specifies whether the response should be a CSV file.
Output
JSON Object
The system returns a JSON response containing the following:

detail: The detailed therapeutic data.
summary: The summarized drug targets and sources.
CSV Files
The system generates two CSV files:

Detailed File: Contains full information about the drugs, targets, and sources.
Summary File: Contains unique nodes (drug targets) and their corresponding sources (e.g., DrugBank, TTD, PanDrugs).
Conclusion
The system processes therapeutic and clinical trials data, merges it, maps drug targets from multiple sources (DrugBank, TTD, PanDrugs), and returns the results in both JSON and CSV formats based on user input.