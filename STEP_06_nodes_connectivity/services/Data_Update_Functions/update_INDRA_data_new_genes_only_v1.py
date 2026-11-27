import os
import requests
import pandas as pd
import concurrent.futures
from fastapi import HTTPException
from file_paths_enum import file_paths

# Set to True to display processing messages, False to suppress
DISPLAY_PROCESSING_MESSAGES = True

def log_message(message):
    """Helper function to display messages based on the DISPLAY_PROCESSING_MESSAGES flag."""
    if DISPLAY_PROCESSING_MESSAGES:
        print(message)

def extract_statement_data(statements):
    """Processes the 'statements' field from the JSON response and extracts relevant data."""
    extracted_data = []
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
            statement_type = statement.get('type', '').lower()
            mapped_type = type_mapping.get(statement_type, statement_type)

            source_node, target_node = None, None
            if mapped_type == "phosphorylation":
                source_node = statement.get('enz', {}).get('name')
                target_node = statement.get('sub', {}).get('name')
            else:
                source_node = statement.get('subj', {}).get('name')
                target_node = statement.get('obj', {}).get('name')

            if source_node and target_node:
                for evidence in statement.get('evidence', []):
                    reference = evidence.get('pmid')
                    description = evidence.get('text')
                    extracted_data.append({
                        'Source Node': source_node,
                        'Target Node': target_node,
                        'Interaction Type': mapped_type,
                        'Description': description,
                        'Reference': reference,
                        'Source': 'INDRA'
                    })
        except Exception as e:
            log_message(f"Error extracting data for statement: {e}")

    return extracted_data

def fetch_indra_data_for_gene(gene):
    """Fetch INDRA data for a single gene using the INDRA API."""
    url = 'http://api.indra.bio:8000/bel/process_pybel_neighborhood'
    headers = {'accept': 'application/json', 'Content-Type': 'application/json'}
    data = {'genes': [gene]}

    try:
        log_message(f"Sending POST request for gene: {gene}...")
        response = requests.post(url, headers=headers, json=data)

        if response.status_code == 200:
            log_message(f"Request successful for gene: {gene}.")
            json_data = response.json()
            statements = json_data.get("statements", [])
            extracted_data = extract_statement_data(statements)
            if extracted_data:
                return pd.DataFrame(extracted_data)
            else:
                log_message(f"No data extracted for gene: {gene}.")
                return None
        else:
            log_message(f"Error: {response.status_code} for gene: {gene}")
            return None
    except Exception as e:
        log_message(f"An error occurred for gene {gene}: {e}")
        return None

def filter_new_genes(genes):
    """Filter the list of genes by checking the concatenated DataFrame for existing INDRA entries."""
    concatenated_file_path = os.path.join(file_paths["Concatenated_Interactions_Data"], 'concatenated_interactions.csv')

    if os.path.exists(concatenated_file_path):
        existing_df = pd.read_csv(concatenated_file_path)
        existing_genes = set(existing_df[existing_df['Source'] == 'INDRA']['Source Node'])
        new_genes = [gene for gene in genes if gene not in existing_genes]
        log_message(f"Filtered {len(genes) - len(new_genes)} existing genes. New genes to fetch: {len(new_genes)}.")
        return new_genes
    else:
        log_message("Concatenated interactions file not found. Fetching data for all genes.")
        return genes

def process_and_concatenate_indra_data(new_dataframes):
    """
    Concatenate the new INDRA DataFrames with the existing concatenated interactions DataFrame.
    """
    concatenated_file_path = os.path.join(file_paths["Concatenated_Interactions_Data"], 'concatenated_interactions.csv')

    try:
        if not new_dataframes:
            log_message("No new dataframes to concatenate. Skipping update.")
            return pd.DataFrame()

        # Load the existing concatenated DataFrame if it exists
        if os.path.exists(concatenated_file_path):
            existing_df = pd.read_csv(concatenated_file_path)
        else:
            existing_df = pd.DataFrame()

        # Concatenate the new data with existing data
        new_data_df = pd.concat(new_dataframes, ignore_index=True)
        final_df = pd.concat([existing_df, new_data_df], ignore_index=True)

        # Save the updated DataFrame
        final_df.to_csv(concatenated_file_path, index=False)
        log_message(f"Updated concatenated data saved to {concatenated_file_path}")

        return new_data_df

    except Exception as e:
        log_message(f"An error occurred while processing and concatenating INDRA data: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing INDRA data: {str(e)}")


def send_indra_requests_for_new_genes(genes):
    """Fetch and process INDRA data for a list of new genes."""
    new_genes = filter_new_genes(genes)
    results = []

    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_to_gene = {executor.submit(fetch_indra_data_for_gene, gene): gene for gene in new_genes}

        for future in concurrent.futures.as_completed(future_to_gene):
            gene = future_to_gene[future]
            try:
                result_df = future.result()
                if result_df is not None:
                    results.append(result_df)
            except Exception as e:
                log_message(f"An error occurred while processing gene {gene}: {e}")

    if results:
        process_and_concatenate_indra_data(results)

def acquire_new_gene_data_from_indra(genes_df: pd.DataFrame):
    """Main function to acquire new gene data from INDRA based on the 'Node List' column."""
    try:
        if 'Node List' not in genes_df.columns:
            log_message("Error: 'Node List' column not found in the DataFrame.")
            return

        genes = genes_df['Node List'].dropna().tolist()
        send_indra_requests_for_new_genes(genes)

    except Exception as e:
        log_message(f"An error occurred while processing genes: {e}")
