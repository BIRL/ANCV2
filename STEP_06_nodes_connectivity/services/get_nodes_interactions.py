import os
import pandas as pd
from fastapi import HTTPException
from file_paths_enum import file_paths
from STEP_06_nodes_connectivity.services.update_INDRA_data_new_genes_only_v1 import fetch_indra_data_for_gene, filter_new_genes, process_and_concatenate_indra_data, send_indra_requests_for_new_genes


# Helper function to log messages
DISPLAY_PROCESSING_MESSAGES = True

def log_message(message):
    if DISPLAY_PROCESSING_MESSAGES:
        print(message)

# Function to check genes in the concatenated DataFrame
def check_genes_in_concatenated_df(genes_df):
    concatenated_file_path = os.path.join(file_paths["Concatenated_Interactions_Data"], 'concatenated_interactions.csv')

    try:
        if not os.path.exists(concatenated_file_path):
            log_message("Concatenated file not found. Returning an empty DataFrame.")
            return pd.DataFrame(), genes_df['Node List'].dropna().tolist()

        concatenated_df = pd.read_csv(concatenated_file_path)
        detailed_results_df = pd.DataFrame()
        missing_genes = []

        # Iterate through each gene in the gene list
        for gene in genes_df['Node List'].dropna():
            found_rows = pd.DataFrame()
            gene_not_found = True

            # Check for each specific source type: Signor, Omnipath, TRRUST, INDRA
            for source_type in ["Signor", "Omnipath", "TRRUST", "INDRA"]:
                try:
                    source_check = concatenated_df[
                        ((concatenated_df['Source Node'] == gene) | (concatenated_df['Target Node'] == gene)) &
                        (concatenated_df['Source'] == source_type)
                    ]

                    if not source_check.empty:
                        log_message(f"Gene '{gene}' found in {source_type} database.")
                        found_rows = pd.concat([found_rows, source_check], ignore_index=True)
                        gene_not_found = False
                    else:
                        log_message(f"Gene '{gene}' not found in {source_type} database.")

                except Exception as e:
                    log_message(f"An error occurred while checking {source_type} for gene '{gene}': {e}")

            if gene_not_found:
                log_message(f"Gene '{gene}' not found in any source. Marking for INDRA API request.")
                missing_genes.append(gene)
            else:
                detailed_results_df = pd.concat([detailed_results_df, found_rows], ignore_index=True)

        log_message(f"Total missing genes for INDRA API request: {len(missing_genes)}")
        return detailed_results_df, missing_genes

    except Exception as e:
        log_message(f"An error occurred while checking genes in the concatenated DataFrame: {e}")
        raise HTTPException(status_code=500, detail=f"Error checking genes in concatenated DataFrame: {str(e)}")

def handle_missing_genes_from_indra(missing_genes, detailed_results_df):
    try:
        if not missing_genes:
            log_message("No missing genes to fetch from INDRA API.")
            return detailed_results_df


#this is a temporary adjustment for the sake of manuscript
        # send_indra_requests_for_new_genes(missing_genes)
        # new_data_df = process_and_concatenate_indra_data([])

        # if new_data_df.empty:
        #     log_message("No information was found for missing genes from INDRA API. Skipping update.")
        # else:
        #     detailed_results_df = pd.concat([detailed_results_df, new_data_df], ignore_index=True)

        return detailed_results_df

    except Exception as e:
        log_message(f"An error occurred while handling missing genes from INDRA: {e}")
        raise HTTPException(status_code=500, detail=f"Error handling missing genes from INDRA: {str(e)}")

# Function to create the summary DataFrame
def create_summary_df(detailed_results_df):
    try:
        summary_df = (
            detailed_results_df.groupby(['Source Node', 'Target Node'])['Source']
            .apply(lambda x: ', '.join(sorted(set(x))))
            .reset_index()
        )
        return summary_df

    except Exception as e:
        log_message(f"An error occurred while creating the summary DataFrame: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating summary DataFrame: {str(e)}")

# Function to generate the statistics DataFrame
def generate_statistics_df(summary_df):
    try:
        all_nodes = pd.concat([summary_df['Source Node'], summary_df['Target Node']]).unique()
        statistics_data = []

        for node in all_nodes:
            incoming_edges = summary_df[summary_df['Target Node'] == node].shape[0]
            outgoing_edges = summary_df[summary_df['Source Node'] == node].shape[0]
            statistics_data.append({'Node Name': node, 'Incoming Edges': incoming_edges, 'Outgoing Edges': outgoing_edges})

        statistics_df = pd.DataFrame(statistics_data)
        return statistics_df

    except Exception as e:
        log_message(f"An error occurred while generating the statistics DataFrame: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating statistics DataFrame: {str(e)}")

# Main function to process the gene list and update the result DataFrames
def process_gene_list_and_update(genes_df):
    try:
        if 'Node List' not in genes_df.columns:
            log_message("Error: 'Node List' column not found in the DataFrame.")
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

        detailed_results_df, missing_genes = check_genes_in_concatenated_df(genes_df)

        if missing_genes:
            detailed_results_df = handle_missing_genes_from_indra(missing_genes, detailed_results_df)

        summary_df = create_summary_df(detailed_results_df)
        statistics_df = generate_statistics_df(summary_df)

        return detailed_results_df, summary_df, statistics_df

    except Exception as e:
        log_message(f"An error occurred while processing the gene list: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
