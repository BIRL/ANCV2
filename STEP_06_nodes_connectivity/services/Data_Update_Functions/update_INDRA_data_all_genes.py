import requests
import pandas as pd
import os
import json
import concurrent.futures
from file_paths_enum import file_paths

# Set to True to display processing messages, False to suppress
DISPLAY_PROCESSING_MESSAGES = True

def log_message(message):
    """
    Helper function to display messages based on the DISPLAY_PROCESSING_MESSAGES flag.
    Args:
        message (str): Message to display.
    """
    if DISPLAY_PROCESSING_MESSAGES:
        print(message)

def extract_statement_data(statements):
    """
    Processes the 'statements' field from the JSON response and extracts relevant data.
    
    Args:
        statements (list): List of statements from the INDRA JSON response.
    
    Returns:
        list: A list of dictionaries with processed data, including source node, target node,
              interaction type, description, reference, and source.
    """
    extracted_data = []
    
    # Define type mapping for standardized interaction types (case-insensitive)
    type_mapping = {
        'decreaseamount': 'Inhibits',
        'increaseamount': 'Activates',
        'inhibition': 'Inhibits',
        'activation': 'Activates',
        'activeform': 'Activates',
        'gef': 'Activates',
        'gap': 'Inhibits',
        'gtpactivation': 'Activates',
        'ubiquitination': 'Inhibits'
    }

    for statement in statements:
        try:
            # Get and standardize statement type
            statement_type = statement.get('type', '').lower()
            statement_type = type_mapping.get(statement_type, statement_type)
            
            # Initialize source and target nodes
            source_node, target_node = None, None
            
            # Extract source and target based on statement type
            if statement_type == "phosphorylation":
                source_node = statement.get('enz', {}).get('name')
                target_node = statement.get('sub', {}).get('name')
            else:
                source_node = statement.get('subj', {}).get('name')
                target_node = statement.get('obj', {}).get('name')
            
            # Gather evidence information
            evidence_list = statement.get('evidence', [])
            for evidence in evidence_list:
                reference = evidence.get('pmid')
                description = evidence.get('text')

                # Append extracted data as a dictionary
                extracted_data.append({
                    'Source Node': source_node,
                    'Target Node': target_node,
                    'Interaction Type': statement_type,
                    'Description': description,
                    'Reference': reference,
                    'Source': 'INDRA'  # Constant source indicator
                })
        except Exception as e:
            log_message(f"Error extracting data for statement: {e}")

    return extracted_data

def process_gene_request(gene, json_directory, csv_directory, save_as_csv=True):
    """
    Processes a single gene by sending a request to the INDRA API and handling the response.
    
    Args:
        gene (str): The gene name for which data is requested.
        json_directory (str): Directory path to save JSON responses.
        csv_directory (str): Directory path to save processed CSV files.
        save_as_csv (bool): Whether to save processed data as a CSV file.
    
    Returns:
        pd.DataFrame: DataFrame of processed data for the gene, or None if an error occurs.
    """
    output_file_path_json = os.path.join(json_directory, f'{gene}_data.json')
    url = 'http://api.indra.bio:8000/bel/process_pybel_neighborhood'
    headers = {'accept': 'application/json', 'Content-Type': 'application/json'}
    data = {'genes': [gene]}
    
    try:
        # Send API request
        log_message(f"Sending POST request for gene: {gene}...")
        response = requests.post(url, headers=headers, json=data)

        if response.status_code == 200:
            log_message(f"Request successful for gene: {gene}. Parsing JSON response...")
            json_data = response.json()
            
            # Save JSON data to file (Comment out this block to stop saving JSON files)
            with open(output_file_path_json, 'w') as json_file:
                json.dump(json_data, json_file, indent=4)
            log_message(f"JSON file saved successfully for gene: {gene}.")
            
            # Extract and process JSON statements into a DataFrame
            statements = json_data.get("statements", [])
            extracted_data = extract_statement_data(statements)
            df = pd.DataFrame(extracted_data)
            df = df.dropna(subset=['Source Node', 'Target Node'])  # Remove rows with empty nodes
            
            # Add source column and save processed data as CSV
            df['Source'] = 'INDRA'
            if save_as_csv:
                output_file_path_csv = os.path.join(csv_directory, f'{gene}_data.csv')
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
    Sends requests to the INDRA API for a list of genes concurrently,
    processes each JSON response, and optionally saves processed data as CSV files.

    Args:
        genes (list): List of gene names to process.
        json_directory (str): Directory for saving JSON responses.
        csv_directory (str): Directory for saving CSV files.
        save_as_csv (bool): If True, saves the processed data as CSV files.
    
    Returns:
        list: A list of DataFrames with processed data for each gene.
    """
    results = []  # List to store processed DataFrames

    # Process genes concurrently using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_to_gene = {
            executor.submit(process_gene_request, gene, json_directory, csv_directory, save_as_csv): gene
            for gene in genes
        }

        # Collect results as each future completes
        for future in concurrent.futures.as_completed(future_to_gene):
            gene = future_to_gene[future]
            try:
                result = future.result()
                if result is not None:
                    results.append(result)
            except Exception as e:
                log_message(f"An error occurred while processing gene {gene}: {e}")

    return results  # List of processed DataFrames

def acquire_all_gene_data_from_INDRA(genes_df: pd.DataFrame):
    """
    Reads the 'Node List' column from a DataFrame and processes each gene by
    sending requests to the INDRA API, saving JSON and/or CSV files as configured.

    Args:
        genes_df (pd.DataFrame): DataFrame containing gene names in the 'Node List' column.
    """
    try:
        # Validate the presence of the 'Node List' column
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

        # Clear existing files in the directories
        for directory in [json_directory, csv_directory]:
            for filename in os.listdir(directory):
                file_path = os.path.join(directory, filename)
                if os.path.isfile(file_path):
                    os.remove(file_path)

        # Send requests to INDRA API for each gene
        send_INDRA_requests(genes, json_directory, csv_directory)

    except Exception as e:
        log_message(f"An error occurred while processing genes: {e}")
