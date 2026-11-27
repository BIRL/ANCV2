import requests
import pandas as pd
import concurrent.futures
from tqdm import tqdm
import os


def log_message(message):
    """Helper function to display messages."""
    print(message)


def read_genes_from_csv(file_path, gene_column="gene_name"):
    """
    Reads a list of gene names from a CSV file.
    Args:
        file_path (str): Path to the CSV file.
        gene_column (str): Column name containing gene names.
    Returns:
        list: List of unique gene names.
    """
    try:
        df = pd.read_csv(file_path)
        if gene_column not in df.columns:
            raise ValueError(f"Column '{gene_column}' not found in the input CSV.")
        return df[gene_column].dropna().unique().tolist()
    except Exception as e:
        log_message(f"Error reading input CSV file: {e}")
        return []


def extract_interaction_details_from_statements(statements):
    """Extracts interaction details from the 'statements' field in the INDRA API response."""
    extracted_data = []

    activation_terms = ['activation', 'induction', 'increase', 'elevation', 'enhancement', 'upregulation']
    inhibition_terms = ['inhibition', 'reduce', 'decrease', 'downregulation', 'suppression', 'reduction']

    for statement in statements:
        try:
            if statement.get('belief', 0) != 1:
                continue

            statement_type = statement.get('type', '').lower()
            source_node, target_node, interaction_type = None, None, None

            if statement_type == "phosphorylation":
                source_node = statement.get('enz', {}).get('name')
                target_node = statement.get('sub', {}).get('name')

                for evidence in statement.get('evidence', []):
                    evidence_text = evidence.get('text', '').lower()
                    if any(term in evidence_text for term in activation_terms):
                        interaction_type = 'Activates'
                        break
                    elif any(term in evidence_text for term in inhibition_terms):
                        interaction_type = 'Inhibits'
                        break
                if not interaction_type:
                    continue
            else:
                source_node = statement.get('subj', {}).get('name')
                target_node = statement.get('obj', {}).get('name')
                interaction_type = {
                    'decreaseamount': 'Inhibits',
                    'increaseamount': 'Activates',
                    'inhibition': 'Inhibits',
                    'activation': 'Activates',
                }.get(statement_type)

            if source_node and target_node and interaction_type:
                for evidence in statement.get('evidence', []):
                    extracted_data.append({
                        'Source Node': source_node,
                        'Target Node': target_node,
                        'Interaction Type': interaction_type,
                        'Description': evidence.get('text', ''),
                        'Reference': evidence.get('pmid'),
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
            return extract_interaction_details_from_statements(statements)
        else:
            log_message(f"Error: {response.status_code} for gene: {gene}")
            return []
    except Exception as e:
        log_message(f"An error occurred for gene {gene}: {e}")
        return []


def fetch_indra_interactions(genes, output_csv_path=None):
    """
    Fetches interactions for a list of genes using multiple threads.
    Args:
        genes (list): List of gene names to process.
        output_csv_path (str): Path to save the resulting interactions as a CSV file.
    Returns:
        pd.DataFrame: Consolidated DataFrame of interactions.
    """
    results = []
    max_workers = 10  # Number of threads to use
    with tqdm(total=len(genes), desc="Fetching INDRA Data", unit="gene") as progress_bar:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_gene = {executor.submit(fetch_indra_interactions_for_single_gene, gene): gene for gene in genes}

            for future in concurrent.futures.as_completed(future_to_gene):
                gene = future_to_gene[future]
                try:
                    result = future.result()
                    if result:
                        results.extend(result)
                except Exception as e:
                    log_message(f"Error processing gene {gene}: {e}")
                finally:
                    progress_bar.update(1)

    # Create DataFrame from results
    output_df = pd.DataFrame(results)
    if not output_df.empty and output_csv_path:
        output_dir = os.path.dirname(output_csv_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        output_df.to_csv(output_csv_path, index=False)
        log_message(f"Output saved to CSV file at: {output_csv_path}")

    return output_df




def main(input_csv_path, gene_column, output_csv_path):
    """Main function to fetch and process INDRA interaction data."""
    try:
        # Step 1: Read genes from the input CSV file
        genes = read_genes_from_csv(input_csv_path, gene_column)
        if not genes:
            log_message("No valid genes found in the input CSV.")
            return

        # Step 2: Fetch interaction data and save to a CSV file
        fetch_indra_interactions(genes, output_csv_path)
    except Exception as e:
        log_message(f"Error in main function: {e}")


if __name__ == "__main__":
    # Input and output file paths
    input_csv_path = "Sending_Request_to_INDRA/Node_List.csv"  # Input file with gene names
    output_csv_path = "Sending_Request_to_INDRA/indra_interactions_output.csv"  # Output file for interactions

    main(input_csv_path=input_csv_path, gene_column="gene_name", output_csv_path=output_csv_path)
