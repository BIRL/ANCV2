import requests
import pandas as pd
import os
import json
import concurrent.futures
from file_paths_enum import file_paths

# Set to True to display processing messages, False to suppress
DISPLAY_PROCESSING_MESSAGES = True

def log_message(message):
    """Helper function to display messages based on the DISPLAY_PROCESSING_MESSAGES flag."""
    if DISPLAY_PROCESSING_MESSAGES:
        print(message)

def extract_statement_data(statements):
    """
    Processes the 'statements' field from the JSON response and extracts relevant data.
    
    Args:
        statements (list): List of statements from the INDRA JSON response.
    
    Returns:
        list: Processed data with source node, target node, type, description, reference, and source.
    """
    extracted_data = []
    
    # Define type_mapping inside the function with lowercase keys for case-insensitivity
    type_mapping = {
        'decreaseamount': 'Inhibits',
        'increaseamount': 'Activates',
        'inhibition': 'Inhibits',
        'activation': 'Activates',
        'activeform': 'Activates',
        'gef': 'Activates',
        'gap': 'Inhibits',
        'gtpactivation': 'Activates',
        'ubiquitination': 'Inhibits',
    }

    for statement in statements:
        try:
            # Convert statement_type to lowercase for case-insensitive matching
            statement_type = statement.get('type', '').lower()
            
            # Initialize variables for source and target nodes
            source_node = None
            target_node = None
            
            if statement_type == "phosphorylation":
                # For Phosphorylation, extract from 'enz' as source and 'sub' as target
                enz = statement.get('enz', {})
                source_node = enz.get('name')
                subj = statement.get('sub', {})
                target_node = subj.get('name')
            else:
                # For other types, extract from 'subj' as source and 'obj' as target
                subj = statement.get('subj', {})
                source_node = subj.get('name')
                obj = statement.get('obj', {})
                target_node = obj.get('name')
            
            # Use case-insensitive mapping
            mapped_type = type_mapping.get(statement_type, statement_type)
            if mapped_type != "review":
                statement_type = mapped_type
            
            # Extract evidence info
            evidence_list = statement.get('evidence', [])
            for evidence in evidence_list:
                reference = evidence.get('pmid')
                description = evidence.get('text')

                extracted_data.append({
                    'Source Node': source_node,
                    'Target Node': target_node,
                    'Interaction Type': statement_type,
                    'Description': description,
                    'Reference': reference,
                    'Source': 'INDRA'  # Add 'Source' column with constant value 'INDRA'
                })
        except Exception as e:
            log_message(f"Error extracting data for statement: {e}")

    return extracted_data

def process_gene_request(gene, json_directory, csv_directory, save_as_csv=True):
    """
    Processes a single gene by sending a request to the INDRA API and handling the response.
    
    Args:
        gene (str): Gene name for which data is requested.
        json_directory (str): Directory path to save JSON responses.
        csv_directory (str): Directory path to save processed CSV files.
        save_as_csv (bool): If True, saves the processed data as CSV files. Defaults to True.

    Returns:
        DataFrame or None: Processed DataFrame or None if no data is available.
    """
    output_file_path_json = os.path.join(json_directory, f'{gene}_data.json')
    output_file_path_csv = os.path.join(csv_directory, f'{gene}_data.csv')

    # Skip API call if both JSON and CSV files already exist
    if os.path.exists(output_file_path_json) and os.path.exists(output_file_path_csv):
        log_message(f"Data for gene {gene} already exists. Skipping API request.")
        return None

    # API request setup
    url = 'http://api.indra.bio:8000/bel/process_pybel_neighborhood'
    headers = {'accept': 'application/json', 'Content-Type': 'application/json'}
    data = {'genes': [gene]}
    
    try:
        log_message(f"Sending POST request for gene: {gene}...")
        response = requests.post(url, headers=headers, json=data)

        if response.status_code == 200:
            log_message(f"Request successful for gene: {gene}. Parsing JSON response...")
            json_data = response.json()
            
            # Save JSON file (this can be commented out to stop saving JSON files)
            with open(output_file_path_json, 'w') as json_file:
                json.dump(json_data, json_file, indent=4)
            log_message(f"JSON file saved successfully for gene: {gene}.")

            # Extract and process JSON data
            statements = json_data.get("statements", [])
            extracted_data = extract_statement_data(statements)
            
            df = pd.DataFrame(extracted_data)
            df = df.dropna(subset=['Source Node', 'Target Node'])  # Remove rows with empty source or target nodes
            df['Source'] = 'INDRA'  # Add 'Source' column with constant value 'INDRA'
            
            # Save CSV file
            if save_as_csv:
                df.to_csv(output_file_path_csv, index=False)
                log_message(f"Processed data saved as CSV file at {output_file_path_csv}")

            return df
        else:
            log_message(f"Error: {response.status_code} for gene: {gene}")
            return None
    except Exception as e:
        log_message(f"An error occurred for gene {gene}: {e}")
        return None

def send_INDRA_requests(genes, json_directory, csv_directory, save_as_csv=True):
    """
    Sends a request to the INDRA API for each gene in the provided list concurrently,
    processes each JSON response, and optionally saves the processed data as CSV files.

    Args:
        genes (list): The list of genes for which data is requested.
        json_directory (str): The directory where the JSON output will be saved.
        csv_directory (str): The directory where the CSV output will be saved.
        save_as_csv (bool): If True, saves the processed data as CSV files. Defaults to True.

    Returns:
        list: A list of DataFrames containing the processed response data for each gene.
    """
    results = []  # List to store processed DataFrames for each gene

    # Use ThreadPoolExecutor to process multiple genes concurrently
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_to_gene = {
            executor.submit(process_gene_request, gene, json_directory, csv_directory, save_as_csv): gene
            for gene in genes
        }

        # Collect results as they are completed
        for future in concurrent.futures.as_completed(future_to_gene):
            gene = future_to_gene[future]
            try:
                result = future.result()
                if result is not None:
                    results.append(result)
            except Exception as e:
                log_message(f"An error occurred while processing gene {gene}: {e}")

    return results  # Return list of processed DataFrames

def acquire_new_gene_data_from_INDRA(genes_df: pd.DataFrame):
    """
    Processes a DataFrame by reading the 'Node List' column and sending requests to the INDRA API.

    Args:
        genes_df (pd.DataFrame): The DataFrame containing gene names in the 'Node List' column.
    """
    try:
        if 'Node List' not in genes_df.columns:
            log_message("Error: 'Node List' column not found in the DataFrame.")
            return

        genes = genes_df['Node List'].dropna().tolist()

        # Define directories for JSON and CSV outputs
        json_directory = file_paths["INDRA_json_directory"]
        csv_directory = file_paths["INDRA_csv_directory"]

        # Create directories if they don't exist
        os.makedirs(json_directory, exist_ok=True)
        os.makedirs(csv_directory, exist_ok=True)

        # Fetch data from INDRA and process for each gene
        send_INDRA_requests(genes, json_directory, csv_directory)

    except Exception as e:
        log_message(f"An error occurred while processing genes: {e}")
