import requests
import pandas as pd
import concurrent.futures
from tqdm import tqdm
import os


def log_message(message):
    """Helper function to display messages."""
    print(message)

def extract_interaction_details_from_statements(statements):
    """Extracts interaction details from the 'statements' field in the INDRA API response."""
    extracted_data = []

    # Extended lists for terms in evidence text
    activation_terms = ['activation', 'induction', 'increase', 'elevation', 'enhancement', 'upregulation']
    inhibition_terms = ['inhibition', 'reduce', 'decrease', 'downregulation', 'suppression', 'reduction']

    for statement in statements:
        try:
            # Skip the statement if belief is not 1
            if statement.get('belief', 0) != 1:
                continue

            # Get the statement type
            statement_type = statement.get('type', '').lower()

            source_node, target_node = None, None
            interaction_type = None

            if statement_type == "phosphorylation":
                # Special handling for phosphorylation
                source_node = statement.get('enz', {}).get('name')
                target_node = statement.get('sub', {}).get('name')

                # Analyze evidence text for classification
                classified = False
                for evidence in statement.get('evidence', []):
                    evidence_text = evidence.get('text', '').lower()

                    if any(term in evidence_text for term in activation_terms):
                        interaction_type = 'Activates'
                        classified = True
                        break
                    elif any(term in evidence_text for term in inhibition_terms):
                        interaction_type = 'Inhibits'
                        classified = True
                        break

                # Skip the result if no activation/inhibition terms are found
                if not classified:
                    continue

            else:
                # General handling for other types
                source_node = statement.get('subj', {}).get('name')
                target_node = statement.get('obj', {}).get('name')
                interaction_type = {
                    'decreaseamount': 'Inhibits',
                    'increaseamount': 'Activates',
                    'inhibition': 'Inhibits',
                    'activation': 'Activates',
                    'activeform': 'Activates',
                    'gtpactivation': 'Activates',
                    'ubiquitination': 'Inhibits'
                }.get(statement_type)

            # Skip if no valid source, target, or interaction type is found
            if not source_node or not target_node or not interaction_type:
                continue

            # Collect evidence details
            for evidence in statement.get('evidence', []):
                reference = evidence.get('pmid')
                description = evidence.get('text')

                # Append extracted data
                extracted_data.append({
                    'Source Node': source_node,
                    'Target Node': target_node,
                    'Interaction Type': interaction_type,
                    'Description': description,
                    'Reference': reference,
                    'Source': 'INDRA'
                })

        except Exception as e:
            log_message(f"Error extracting data for statement: {e}")

    return extracted_data


def fetch_indra_interactions_for_single_gene(gene):
    """Fetches interaction data for a single gene from the INDRA API."""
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
            extracted_data = extract_interaction_details_from_statements(statements)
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

def fetch_indra_interactions_for_multiple_genes(genes):
    """Fetches interaction data for a list of genes using multiple threads with a single progress bar."""
    max_workers = 10  # Define the maximum number of workers for threading
    results = []
    total_genes = len(genes)

    # Initialize the progress bar
    with tqdm(total=total_genes, desc="Fetching INDRA Data", unit="gene") as progress_bar:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_gene = {executor.submit(fetch_indra_interactions_for_single_gene, gene): gene for gene in genes}

            for future in concurrent.futures.as_completed(future_to_gene):
                gene = future_to_gene[future]
                try:
                    result_df = future.result()
                    if result_df is not None:
                        results.append(result_df)
                except Exception as e:
                    # Log the error, but do not reinitialize the bar
                    log_message(f"An error occurred while processing gene {gene}: {e}")
                finally:
                    # Update the progress bar once per gene
                    progress_bar.update(1)

    return results


def fetch_and_process_interaction_data(input_genes_df, gene_column="gene_name", output_csv_path=None, output_json_path=None):
    """
    Fetches and processes interaction data for genes and creates a consolidated output DataFrame.
    Optionally saves the output to CSV and JSON files.

    Args:
        input_genes_df (pd.DataFrame): Input DataFrame containing genes.
        gene_column (str): Column name with gene names.
        output_csv_path (str, optional): Path to save the resulting DataFrame as a CSV file.
        output_json_path (str, optional): Path to save the resulting data as a JSON file.

    Returns:
        pd.DataFrame: Processed DataFrame containing interaction data.
    """
    if gene_column not in input_genes_df.columns:
        raise ValueError(f"Column '{gene_column}' not found in the input DataFrame.")

    # Extract unique, non-null genes
    genes = input_genes_df[gene_column].dropna().unique()
    log_message(f"Fetching interaction data for {len(genes)} genes...")

    # Fetch interaction data for genes
    gene_dataframes = fetch_indra_interactions_for_multiple_genes(genes)

    # Concatenate all resulting DataFrames
    if gene_dataframes:
        output_df = pd.concat(gene_dataframes, ignore_index=True)
        log_message("Data fetching and processing complete.")

        # Optionally save the output to a CSV file
        if output_csv_path:
            output_df.to_csv(output_csv_path, index=False)
            log_message(f"Output saved to CSV file at: {output_csv_path}")

        # Optionally save the output to a JSON file
        if output_json_path:
            output_df.to_json(output_json_path, orient="records", indent=4)
            log_message(f"Output saved to JSON file at: {output_json_path}")

        return output_df
    else:
        log_message("No interaction data fetched for the provided genes.")
        return pd.DataFrame()
   

input_genes_df = pd.DataFrame({'gene_name': ['TP53', 'EGFR', 'BRCA1']})

output_df = fetch_and_process_interaction_data(
    input_genes_df,
    gene_column="gene_name",
    output_csv_path="indra_interactions_output.csv",
    output_json_path="indra_interactions_output.json"
)


