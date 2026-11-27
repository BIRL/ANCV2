#load the processed csv file
import datetime
import os
import sys
from typing import List
import pandas as pd
from tqdm import tqdm

# Get the absolute path to the current working directory (project root)
project_root = os.path.abspath("")
# Insert the project root at the beginning of sys.path to ensure local imports work correctly
sys.path.insert(0, project_root)

from database.db_context import DatabaseContext
from database.models.gene_model import GeneRead
from database.models.mapped_edge_model import MappedEdgeCreate
from STEP_06_nodes_connectivity.services.INDRA_Edge_Search.edge_type_enum import EdgeTypeEnum

PROCESSED_FILE_PATH = "STEP_06_nodes_connectivity/services/save_edges_from_processed_csv/concatenated_interactions_v1 (1).csv"
LOG_FILE_PATH = "STEP_06_nodes_connectivity/services/save_edges_from_processed_csv/processing_log.csv"

def load_processed_csv(file_path):
    # Validate that the file exists
    if not os.path.exists(file_path):
        raise ValueError(f"File does not exist: {file_path}")
    # Validate that the file is a CSV file
    if not file_path.lower().endswith('.csv'):
        raise ValueError(f"File is not a CSV file: {file_path}")
    df = pd.read_csv(file_path)
    
    validate_columns(df)

    return df

def validate_columns(df):
    required_columns = [
        'Source Node',
        'Target Node',
        'Interaction Type',
        'Description',
        'Reference',
        'Source'
    ]
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

def create_log_dataframe(df):
    """
    Create a copy of the original dataframe and add a Status column if it doesn't exist.
    """
    log_df = df.copy()
    if 'Status' not in log_df.columns:
        log_df['Status'] = 'Not Processed'
    return log_df

def save_log_dataframe(log_df, file_path):
    """
    Save the log dataframe to a CSV file.
    """
    log_df.to_csv(file_path, index=False)
    print(f"Log file saved to: {file_path}")

def update_row_status(log_df, index, status):
    """
    Update the status of a specific row in the log dataframe.
    """
    log_df.at[index, 'Status'] = status
    return log_df

def match_gene_with_genes_in_db(search_Str: str) -> List[GeneRead] | None:
    try:
        db = DatabaseContext()

        # Search for the gene by its name, uniprot name, or alternative names in the database
        gene_by_name = db.gene.get_gene_by_name(search_Str, case_sensitive=False)
        if gene_by_name:
                return [gene_by_name]

        gene_by_uniprot_name = db.gene.get_gene_by_uniprot_name(search_Str, case_sensitive=False)
        if gene_by_uniprot_name:
                return [gene_by_uniprot_name]

        gene_by_alternative_name = db.gene.get_by_alt_name(search_Str, case_sensitive=False)
        if gene_by_alternative_name:
            return [gene_by_alternative_name]

        #if no match found, lets find a matching protien name
        gene_by_protein_name = db.protein.get_protein_by_name(search_Str, case_sensitive=False)
        if gene_by_protein_name:
             genes_related_to_protein = db.gene_protein.get_genes_by_protein_id(gene_by_protein_name.id)
             return genes_related_to_protein
        
         #if no match found, lets find a matching uniprot primary id in the protein
        protein_by_uniprot_primary_id = db.protein.get_protein_by_uniprot_primary_id(search_Str, case_sensitive=False)
        if protein_by_uniprot_primary_id:
            genes_related_to_protein = db.gene_protein.get_genes_by_protein_id(protein_by_uniprot_primary_id.id)
            return genes_related_to_protein

        #if no match found, lets find a matching uniprot secondary id in the protein
        protein_by_uniprot_secondary_id = db.protein.get_protein_by_uniprot_primary_id(search_Str, case_sensitive=False)
        if protein_by_uniprot_secondary_id:
            genes_related_to_protein = db.gene_protein.get_genes_by_protein_id(protein_by_uniprot_secondary_id.id)
            return genes_related_to_protein

        return None
    except Exception as e:
        print(f"Error in match_gene_with_genes_in_db for '{search_Str}': {str(e)}")
        return None

def save_extracted_edges_to_db(source_node: GeneRead, target_node: GeneRead, edge_type: str, source: str, evidences: List[dict]):
    """
    Save the extracted edges to the database.

    :param source_node: Source node object.
    :param target_node: Target node object.
    :param edge_type: Type of the interaction.
    :param evidences: List of evidence dictionaries for the interaction.
    """
    try:
        db = DatabaseContext()
        new_mapped_edge = MappedEdgeCreate(
            source_node=source_node.name,
            source_node_id=source_node.id,
            target_node=target_node.name,
            target_node_id=target_node.id,
            interaction_type=edge_type, 
            info_source={
                "references":[{
                    "source": source,
                    "evidences": evidences
                }]
            },
            description="updated on " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " from INDRA data",
        )

        # Check if an edge already exists between the source and target nodes
        existing_edge = db.mapped_edges.get_edges_by_source_target_interaction(source_node.id, target_node.id, edge_type)
        if existing_edge:
            # If an existing edge is found, update it by adding the new evidence
            db.mapped_edges.add_new_source_info_to_existing_edge(existing_edge[0], new_source=source, new_evidences=evidences)
            # Create a new edge with the updated information
            #db.mapped_edges.create_edge(new_mapped_edge)
        else:
            # If no existing edge, create a new one
            db.mapped_edges.create_edge(new_mapped_edge)
    except Exception as e:
        raise Exception(f"Error saving extracted edge to database: {str(e)}")



#main function
def main():
    try:
        df = load_processed_csv(PROCESSED_FILE_PATH)
        print(df.head())

        # Create log dataframe with Status column
        log_df = create_log_dataframe(df)
        
        # Read each row of the dataframe and access column values
        for index, row in tqdm(df.iterrows(), total=len(df), desc="Processing rows", unit="row"):
            try:
                status = "Processed"
                
                source_node = row['Source Node']
                target_node = row['Target Node']
                interaction_type = row['Interaction Type']
                description = row['Description']
                reference = row['Reference']
                source = row['Source']

                
                print(f"\n\nSource node: {source_node} Target node: {target_node}")


                #map source node in database
                source_nodes_in_db = match_gene_with_genes_in_db(source_node)
                if source_nodes_in_db:
                    print(f"Source node {source_node} found in database")
                    for source_node_in_db in source_nodes_in_db:
                        print(f"Source node in db: {source_node_in_db.name}")
                else:
                    print(f"Source node {source_node} not found in database")
                    status = "Source node not found in database"
                    log_df = update_row_status(log_df, index, status)
                    continue

                #map target node in database
                target_nodes_in_db = match_gene_with_genes_in_db(target_node)
                if target_nodes_in_db:
                    print(f"Target node {target_node} found in database")
                    for target_node_in_db in target_nodes_in_db:
                        print(f"Target node in db: {target_node_in_db.name}")
                else:
                    print(f"Target node {target_node} not found in database")
                    status = "Target node not found in database"
                    log_df = update_row_status(log_df, index, status)
                    continue

                #Get evidences from the reference
                evidences = []
                try:
                    if pd.isna(description) or description == '':
                        description = 'No description'

                        
                    if source == 'OmniPath':
                        ref_ids = reference.split(';')
                        for ref_id in ref_ids:
                            evidences.append({'ref_id': ref_id, 'text': description})

                    elif source == 'Signor':
                        if reference != 'Other' and reference != '':
                            ref_id = reference
                            evidences.append({'ref_id': ref_id, 'text': description})
                            
                    elif source == 'TRRUST':
                        ref_ids = reference.split(';')
                        for ref_id in ref_ids:
                            evidences.append({'ref_id': ref_id, 'text': description})

                    print(f"Evidences: {evidences}")
                except Exception as e:
                    error_status = f"Error processing evidences: {str(e)}"
                    log_df = update_row_status(log_df, index, error_status)
                    print(f"Error processing evidences for row {index}: {str(e)}")
                    continue

                try:
                    if interaction_type == "Activates/Inhibits":
                        #Save as activation
                        for source_node_in_db in source_nodes_in_db:
                            for target_node_in_db in target_nodes_in_db:
                                #Save the edge to the database
                                save_extracted_edges_to_db(source_node_in_db, target_node_in_db, "Activates", source, evidences)  
                                print(f"Edge saved to database: {source_node_in_db.name} -> {target_node_in_db.name}")

                        #Save as inhibition
                        for source_node_in_db in source_nodes_in_db:
                            for target_node_in_db in target_nodes_in_db:
                                #Save the edge to the database
                                save_extracted_edges_to_db(source_node_in_db, target_node_in_db, "Inhibits", source, evidences)  
                                print(f"Edge saved to database: {source_node_in_db.name} -> {target_node_in_db.name}")

                    else:
                        for source_node_in_db in source_nodes_in_db:
                            for target_node_in_db in target_nodes_in_db:
                                #Save the edge to the database
                                save_extracted_edges_to_db(source_node_in_db, target_node_in_db, interaction_type, source, evidences)  
                                print(f"Edge saved to database: {source_node_in_db.name} -> {target_node_in_db.name}")
                    
                    # Update status to success
                    log_df = update_row_status(log_df, index, "Successfully processed")
                    
                except Exception as e:
                    error_status = f"Error saving to database: {str(e)}"
                    log_df = update_row_status(log_df, index, error_status)
                    print(f"Error saving to database for row {index}: {str(e)}")
                    continue

                # Save log file periodically (every 100 rows)
                if index % 100 == 0:
                    try:
                        save_log_dataframe(log_df, LOG_FILE_PATH)
                        print(f"Progress: Processed {index + 1} rows out of {len(df)}")
                    except Exception as e:
                        print(f"Error saving log file at row {index}: {str(e)}")

            except Exception as e:
                error_status = f"Unexpected error: {str(e)}"
                log_df = update_row_status(log_df, index, error_status)
                print(f"\033[91mUnexpected error processing row {index}: {str(e)}\033[0m")
                continue

        # Save final log file
        try:
            save_log_dataframe(log_df, LOG_FILE_PATH)
            print(f"Processing complete. Final log saved to: {LOG_FILE_PATH}")
        except Exception as e:
            print(f"Error saving final log file: {str(e)}")
        
        # Print summary statistics
        try:
            status_counts = log_df['Status'].value_counts()
            print("\nProcessing Summary:")
            for status, count in status_counts.items():
                print(f"{status}: {count}")
        except Exception as e:
            print(f"Error generating summary statistics: {str(e)}")
            
    except Exception as e:
        print(f"Critical error in main function: {str(e)}")
        raise

if __name__ == "__main__":
    main()