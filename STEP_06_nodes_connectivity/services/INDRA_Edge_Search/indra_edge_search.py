import datetime
import math
import os
import sys
import traceback
import zlib

# Get the absolute path to the project root (ANC-Pipeline directory)
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
# Insert the project root at the beginning of sys.path to ensure local imports work correctly
sys.path.insert(0, project_root)

import pybel
import csv

from indra.sources.bel.api import process_pybel_graph
from typing import List

import ray

from database.db_context import DatabaseContext
from database.models.gene_model import GeneRead
from database.models.mapped_edge_model import MappedEdgeCreate
from tqdm import tqdm

from STEP_06_nodes_connectivity.services.INDRA_Edge_Search.edge_type_enum import EdgeTypeEnum

import logging
logging.getLogger("httpx").setLevel(logging.WARNING)


# File path for the INDRA data .gz file
INDRA_DATA_FILE_PATH = "STEP_06_nodes_connectivity/services/INDRA_Edge_Search/data/large_corpus.bel.nodelink.json.gz"


def load_indra_statements(INDRA_DATA_FILE_PATH):
    """
    Load INDRA statements from a file and return them as a list.

    :param INDRA_DATA_FILE_PATH: Path to the gzipped BEL nodelink JSON file.
    :return: List of INDRA statements.
    """
    try:
        with open(INDRA_DATA_FILE_PATH, 'rb') as f:
            contentb = zlib.decompress(f.read(), zlib.MAX_WBITS | 32)
            content = contentb.decode('utf-8')
            graph = pybel.from_nodelink_jsons(content)
            indra_pb = process_pybel_graph(graph)
        return indra_pb.statements
    except Exception as e:
        raise Exception(f"Error loading INDRA statements: {str(e)}")


def match_gene_with_genes_in_db(search_Str: str) -> List[GeneRead] | None:
    """
    Match a subject string with genes in the database by searching through gene names,
    uniprot names, alternative names, and associated protein names.

    :param subject_str: The string to search for in the database.
    :return: List of matching GeneRead objects or None if no matches found.
    """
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
    
    #if no match found, lets find a matching alternative name in the protein
    protein_by_alternative_name = db.protein.get_protein_by_alt_names(search_Str, case_sensitive=False)
    if protein_by_alternative_name:
        genes_related_to_protein = db.gene_protein.get_genes_by_protein_id(protein_by_alternative_name.id)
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


def search_INDRA(search_strings: List[str], statements) -> List[dict]:
    """
    Search for INDRA statements that contain any of the specified search strings.

    :param search_strings: List of strings to search for in the statements.
    :param statements: List of INDRA statements to search within.
    :return: List of filtered INDRA statements that contain the search strings.
    """
    try:
        filtered_stmts = []
        filter_names = set(search_strings)
        for stmt in statements:
            found = False
            for agent in stmt.agent_list():
                if agent is not None:
                    if agent.name in filter_names:
                        found = True
            if found:
                filtered_stmts.append(stmt)

        return filtered_stmts
    except Exception as e:
        raise Exception(f"Error in search_INDRA for {search_strings}: {str(e)}")

def sort_statements_by_gene_and_str_searched(
    gene: GeneRead,
    str_searched: str,
    searched_stmts: List[dict],
    all_statements_found: List[dict]
):
    """
    Sort and group INDRA statements by gene and the string used for searching.
    If a matching entry exists in all_statements_found, update its statements.
    Otherwise, create a new entry.

    :param gene: GeneRead object representing the gene.
    :param str_searched: The string used to search INDRA statements.
    :param searched_stmts: List of statements found for this search.
    :param all_statements_found: List of all found statement dictionaries to update.
    :return: None (modifies all_statements_found in place)
    """
    try:
        dict_found = False
        for stmt_dict in all_statements_found:
            # Check if both gene and search string match
            if stmt_dict['gene_obj'].id == gene.id and stmt_dict['str_searched'] == str_searched:
                # Update the statement list for the matching entry
                stmt_dict['statement'] = searched_stmts
                dict_found = True
                break

        if not dict_found:
            # If no matching entry, create a new one
            stmt_dict = {
                'gene_obj': gene,
                'str_searched': str_searched,
                'statement': searched_stmts
            }
            all_statements_found.append(stmt_dict)
    except Exception as e:
        raise Exception(f"Error in sort_statements_by_gene_and_str_searched for gene '{getattr(gene, 'name', 'unknown')}', str_searched '{str_searched}': {str(e)}")

    


def search_genes_in_indra(gene: GeneRead, indra_statements):
    """
    Search for INDRA statements related to a given gene using its name, uniprot name,
    alternative names, and associated protein names. Handles exceptions and logs errors.

    :param gene: GeneRead object representing the gene to search for.
    :param indra_statements: List of INDRA statements to search within.
    :return: List of dictionaries containing gene and statement information.
    """
    all_statements_found = []
    db = DatabaseContext()
    
    try:
        # Search for gene by its name in INDRA statements
        statements = search_INDRA([gene.name], indra_statements)
        if statements:
           sort_statements_by_gene_and_str_searched(gene, gene.name, statements, all_statements_found)       
    except Exception as e:
        raise Exception(f"Error searching INDRA by gene name '{gene.name}': {str(e)}")

    try:
        # Search for gene by its uniprot name in INDRA statements
        if gene.uniprot_name != gene.name:  # Avoid searching if uniprot name is the same as gene name
            statements = search_INDRA([gene.uniprot_name], indra_statements)
            if statements:
                sort_statements_by_gene_and_str_searched(gene, gene.uniprot_name, statements, all_statements_found)
    except Exception as e:
        raise Exception(f"Error searching INDRA by uniprot name '{gene.uniprot_name}': {str(e)}")

    try:
        # Search for gene by its alternative names in INDRA statements
        for alt_name in gene.alternative_names:
            # Avoid searching if alternative name is the same as gene name or uniprot name
            if alt_name != gene.name and alt_name != gene.uniprot_name:
                statements = search_INDRA([alt_name], indra_statements)
                if statements:
                    sort_statements_by_gene_and_str_searched(gene, alt_name, statements, all_statements_found)
    except Exception as e:
        raise Exception(f"Error searching INDRA by alternative names '{gene.alternative_names}': {str(e)}")

    try:
        # Search for gene by its associated protein names in INDRA statements
        proteins = db.gene_protein.get_proteins_by_gene_id(gene.id)
        for protein in proteins:
            # Search for protein by its name in INDRA statements
            statements = search_INDRA([protein.name], indra_statements)
            if statements:
                # Get all genes related to the protein
                related_genes = db.gene_protein.get_genes_by_protein_id(protein.id)
                for related_gene in related_genes:
                    # Sort statements by related gene and protein name
                    sort_statements_by_gene_and_str_searched(related_gene, protein.name, statements, all_statements_found)
            
            # Search for gene by its associated protein with alternative names   
            for alt_name in protein.alternate_names:
                statements = search_INDRA([alt_name], indra_statements)
                if statements:
                    related_genes = db.gene_protein.get_genes_by_protein_id(protein.id)
                    for related_gene in related_genes:
                        sort_statements_by_gene_and_str_searched(related_gene, alt_name, statements, all_statements_found)
            
            #Search for gene by its uniprot primary id
            statements = search_INDRA([protein.uniprot_primary_id], indra_statements)
            if statements:
                related_genes = db.gene_protein.get_genes_by_protein_id(protein.id)
                for related_gene in related_genes:
                    sort_statements_by_gene_and_str_searched(related_gene, protein.uniprot_primary_id, statements, all_statements_found)
            
            #Search for gene by its uniprot secondary id
            for uniprot_secondary_id in protein.uniprot_secondary_ids:
                statements = search_INDRA([uniprot_secondary_id], indra_statements)
                if statements:
                    related_genes = db.gene_protein.get_genes_by_protein_id(protein.id)
                    for related_gene in related_genes:
                        sort_statements_by_gene_and_str_searched(related_gene, uniprot_secondary_id, statements, all_statements_found)

            

            
    except Exception as e:
        raise Exception(f"Error retrieving proteins for gene '{gene.name}': {str(e)}")

    return all_statements_found


def extract_type_from_stmt(stmt, all_edges_type):
    """
    Extract and map the interaction type from an INDRA statement to a custom edge type.

    :param stmt: Dictionary containing the INDRA statement information.
    :return: Mapped interaction type as EdgeTypeEnum or None if no mapping found.
    """
    try:
        interaction_type = stmt['type'].lower()
        if interaction_type not in all_edges_type:
            all_edges_type.append(interaction_type)

        # Mapping INDRA statement types to custom interaction types
        type_mapping = {
            'decreaseamount': EdgeTypeEnum.INHIBITS,
            'increaseamount': EdgeTypeEnum.ACTIVATES,
            'inhibition': EdgeTypeEnum.INHIBITS,
            'activation': EdgeTypeEnum.ACTIVATES,
            'gef': EdgeTypeEnum.ACTIVATES,
            'gap': EdgeTypeEnum.INHIBITS,
            'gtpactivation': EdgeTypeEnum.ACTIVATES,
            'ubiquitination': EdgeTypeEnum.INHIBITS,
            'phosphorylation': EdgeTypeEnum.PHOSPHORYLATES,
        }

        mapped_interaction_type = type_mapping.get(interaction_type, None)
        return mapped_interaction_type
    except Exception as e:
        raise Exception(f"Error extracting interaction type from statement: {str(e)}")

def extract_source_target_nodes(gene_obj, str_searched, stmt):
    """
    Extract source and target nodes from an INDRA statement based on the searched string.

    :param gene_obj: GeneRead object representing the gene being searched.
    :param str_searched: The string that was used to search for the statement.
    :param stmt: Dictionary containing the INDRA statement information.
    :return: Tuple of (source_nodes, target_nodes) as lists of GeneRead objects.
    """
    source_node = []
    target_node = []
    try:
        

        # Check if the searched string matches the enzyme, subject, or object in the statement
        # and map them to the corresponding nodes in the database
        if 'enz' in stmt:
            if stmt.get('enz', None) == str_searched:
                target_node_name = stmt['sub']['name']
                mapped_target_nodes = match_gene_with_genes_in_db(target_node_name)
                if mapped_target_nodes:
                    source_node.append(gene_obj)
                    target_node.extend(mapped_target_nodes)

            elif stmt.get('enz', None) != str_searched:
                source_node_name = stmt['sub']['name']
                mapped_source_nodes = match_gene_with_genes_in_db(source_node_name)
                if mapped_source_nodes:
                    target_node.append(gene_obj)
                    source_node.extend(mapped_source_nodes)

        # Check if the searched string matches the subject in the statement
        # and map them to the corresponding nodes in the database
        else:
            if 'subj' in stmt and 'obj' in stmt:
                subject_name = stmt['subj']['name']
                if subject_name == str_searched:
                    target_node_name = stmt['obj']['name']
                    mapped_target_nodes = match_gene_with_genes_in_db(target_node_name)
                    if mapped_target_nodes:
                        source_node.append(gene_obj)
                        target_node.extend(mapped_target_nodes)
                else:
                    object_name = stmt['obj']['name']
                    if object_name == str_searched:
                        source_node_name = stmt['subj']['name']
                        mapped_source_nodes = match_gene_with_genes_in_db(source_node_name)
                        if mapped_source_nodes:
                            source_node.extend(mapped_source_nodes)
           

        return source_node, target_node
    except Exception as e:
        raise Exception(f"Error extracting source/target nodes from statement: {str(e)}")

def extract_evidence_info(stmt):
    """
    Extract evidence information from an INDRA statement.

    :param stmt: Dictionary containing the INDRA statement information.
    :return: List of evidence dictionaries containing PMIDs and text descriptions.
    """
    evidences = []
    try:
        # Extract evidence if available
        if 'evidence' in stmt:
            evidence_list = stmt['evidence']
            if evidence_list:
                # If evidence is a list, iterate through it
                for evidence in evidence_list:
                    pmid = evidence.get('pmid', '')
                    text = evidence.get('text', '')
                    if text and pmid:
                        evidences.append({
                            "pmids": pmid,
                            "text": text
                        })
        return evidences
    except Exception as e:
        raise Exception(f"Error extracting evidence info from statement: {str(e)}")

def save_extracted_edges_to_db(source_node: GeneRead, target_node: GeneRead, edge_type: EdgeTypeEnum, evidences: List[dict]):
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
            interaction_type=edge_type.value, 
            info_source={
                "references":[{
                    "source": "INDRA",
                    "evidences": evidences
                }]
            },
            description="updated on " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " from INDRA data",
        )

        # Check if an edge already exists between the source and target nodes
        existing_edge = db.mapped_edges.get_edges_by_source_target_interaction(source_node.id, target_node.id, edge_type.value)
        if existing_edge:
            # If an existing edge is found, update it by adding the new evidence
            db.mapped_edges.add_new_source_info_to_existing_edge(existing_edge[0], new_source="INDRA", new_evidences=evidences)
            # Create a new edge with the updated information
            #db.mapped_edges.create_edge(new_mapped_edge)
        else:
            # If no existing edge, create a new one
            db.mapped_edges.create_edge(new_mapped_edge)
    except Exception as e:
        raise Exception(f"Error saving extracted edge to database: {str(e)}")

def process_all_statements(all_statements_found):
    """
    Process all found INDRA statements and save them to the database.

    :param all_statements_found: List of dictionaries containing gene and statement information.
    :return: Number of edges saved or updated in the database.
    """
    try:
        save_update_count = 0
        all_edges_type = []
        for stmt_info in all_statements_found:
          
            gene_obj = stmt_info['gene_obj']
            str_searched = stmt_info['str_searched']
            
            for stmt in stmt_info['statement']:
                
                stmt = stmt.to_json()  # Convert INDRA statement to JSON format

                # Extract the interaction type from the statement
                edge_type = extract_type_from_stmt(stmt, all_edges_type)
                if not edge_type:
                    continue
                
                # Extract source and target nodes from the statement
                source_node, target_node = extract_source_target_nodes(gene_obj, str_searched, stmt)
                if not source_node or not target_node:
                    continue

                # Extract evidence information from the statement
                evidences = extract_evidence_info(stmt)
                if not evidences:
                    continue

                # Save the extracted edge to the database for all source-target pairs
                for source in source_node:
                    for target in target_node:
                        save_extracted_edges_to_db(source, target, edge_type, evidences)
                        save_update_count += 1
                        
        return save_update_count, all_edges_type
    except Exception as e:
        #print the stack trace of the error
        print(f"Error processing INDRA statement for gene '{gene_obj.name}': {str(e)}")
        print(traceback.format_exc())


def read_processed_genes(status_csv_path):
    """
    Read the gene status CSV file and return a set of gene IDs that have been successfully processed.
    
    :param status_csv_path: Path to the CSV file containing gene processing status.
    :return: Set of gene IDs that have been successfully processed.
    """
    processed_genes = set()
    if os.path.exists(status_csv_path):
        with open(status_csv_path, mode='r', newline='') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                if row['status'] == 'processed':
                    processed_genes.add(row['gene_id'])
    return processed_genes

@ray.remote
def process_genes_batch(batch_start, batch_end, genes_to_process, indra_statements):
    """
    Process a batch of genes through INDRA edge search.
    
    :param batch_start: Start index of the batch.
    :param batch_end: End index of the batch.
    :param genes_to_process: List of genes to process.
    :param indra_statements: Loaded INDRA statements.
    :return: List of dictionaries containing processing results for each gene.
    """

    # Get the genes to process for this batch
    genes_to_process = genes_to_process[batch_start:batch_end]

    #batch results
    batch_results = []
    all_edges_type = set()
    for gene in genes_to_process:
        save_update_count = 0
        try:
           
            all_statements_found = search_genes_in_indra(gene, indra_statements)
        
            if all_statements_found:
                save_update_count, edges_types = process_all_statements(all_statements_found)
                batch_results.append({
                    'gene_id': gene.id,
                    'gene_name': gene.name,
                    'status': 'processed',
                    'details': 'INDRA statements found: ' + str(len(all_statements_found)) + '. No of edges saved: ' + str(save_update_count)
                })
                all_edges_type.update(edges_types)
            else:
                batch_results.append({
                    'gene_id': gene.id,
                    'gene_name': gene.name,
                    'status': 'processed',
                    'details': 'No INDRA statements found'
                })
        except Exception as e:
            batch_results.append({
                'gene_id': gene.id,
                'gene_name': gene.name,
                'status': 'exception',
                'details': str(e)
            })
        
        
    
    return batch_results, all_edges_type


def log_processing_results(processing_results, status_csv_path):
    """
    Log the processing results to the CSV file.
    
    :param processing_results: List of dictionaries containing processing results.
    :param status_csv_path: Path to the status CSV file.
    """
    import pandas as pd

    # Create a DataFrame from the processing results
    df = pd.DataFrame(processing_results)

    # Ensure the columns are in the correct order
    df = df[['gene_id', 'gene_name', 'status', 'details']]

    # Append to the CSV file, creating it if it doesn't exist
    df.to_csv(status_csv_path, mode='a', header=not os.path.exists(status_csv_path), index=False)


def indra_edge_search():
    """
    Main function to perform INDRA edge search for all mapped genes in the database.
    This function loads genes from the database, filters out already processed genes,
    loads INDRA statements, and processes genes in parallel batches using Ray.
    
    :return: None
    """
    # Path for the gene status CSV file
    status_csv_path = os.path.join(os.path.dirname(__file__), 'gene_status.csv')

    # Get list of already processed genes
    processed_genes = read_processed_genes(status_csv_path)
    print(f"Found {len(processed_genes)} already processed genes")

    # Load all mapped genes from the database
    print("Loading all mapped genes from the database...")
    db = DatabaseContext()
    all_mapped_genes = db.gene.list_genes()

    # Filter out already processed genes    
    genes_to_process = [gene for gene in all_mapped_genes if str(gene.id) not in processed_genes]
    print(f"Skipping {len(processed_genes)} already processed genes")
    print(f"Will process {len(genes_to_process)} remaining genes")

    if not genes_to_process:
        print("All genes have been processed. Nothing to do.")
        return

    # Load all INDRA statements
    print("Loading INDRA statements...")
    indra_statements = load_indra_statements(INDRA_DATA_FILE_PATH)
    os.system('cls' if os.name == 'nt' else 'clear')

    print("Starting INDRA edge search for remaining mapped genes...")
    
    # Process the genes batch
    indra_statements_ray = ray.put(indra_statements)
    genes_to_process_ray = ray.put(genes_to_process)

    #calculate the batch size based on the number of processors available in ray cluster
    num_processors = ray.cluster_resources()['CPU']
    batch_size = max(1, int(math.ceil(len(genes_to_process) / 100)))
    parallel_tasks = []

    for i in range(0, len(genes_to_process), batch_size):
        batch_start = i
        batch_end = min(batch_start + batch_size, len(genes_to_process))

        parallel_tasks.append(process_genes_batch.remote(batch_start, batch_end, genes_to_process_ray, indra_statements_ray))
    

    #progress bar
    pbar = tqdm(total=len(genes_to_process), desc="Searching_INDRA_Statements_in_Parallel", dynamic_ncols=True, position=0)

    task_remaining = parallel_tasks[:]
    all_results = []
    all_edges_type = set()
    while task_remaining:
        if len(all_results) > 100:
            log_processing_results(all_results, status_csv_path)
            all_results = []


        done_tasks, task_remaining = ray.wait(task_remaining, num_returns=1, timeout=5.0)
        if not done_tasks:
                continue
        for task in done_tasks:
            try:
                results, edges_types = ray.get(task)
                
                all_results.extend(results)
                all_edges_type.update(edges_types)
                
                pbar.update(1)
            except ray.exceptions.RayTaskError as e:
                print(f"Error retrieving result for a task: {e}")
                pbar.update(1)

    #log the remaining results
    log_processing_results(all_results, status_csv_path)

    #log the edges types
    with open(os.path.join(os.path.dirname(__file__), 'edges_types.txt'), 'w') as f:
        for edge_type in all_edges_type:
            f.write(edge_type + '\n')
    print(f"All edges types: {all_edges_type}")


if __name__ == "__main__":
    try:
        ray.init(local_mode=False)
        indra_edge_search()
    except Exception as e:
        print(f"Error in INDRA edge search: {str(e)}")
        sys.exit(1)
    else:
        print("INDRA edge search completed successfully.")
        sys.exit(0)
    finally:
        print("Cleaning up resources...")
        # Perform any necessary cleanup here
        # For example, closing database connections or releasing resources
        pass
        print("Resources cleaned up.")