import json
import ast
from fastapi import HTTPException
import numpy as np
import pandas as pd
import ray
from typing import List, Dict, Any, Set
import time
from tqdm import tqdm

# Absolute imports from project root
from Ray_Cluster.ray_helper_functions import close_ray_cluster, init_ray_cluster
from STEP_07_Exhautive_Boolean_Modeling.enums import BooleanModelingMethodEnum
from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import Network, NetworkEdge, NetworkNode
from STEP_07_Exhautive_Boolean_Modeling.services.generate_network.create_network_edges import convert_edges_to_network_edges, process_edges_parallel
from STEP_07_Exhautive_Boolean_Modeling.services.generate_network.create_network_nodes import convert_nodes_to_network_nodes, process_nodes_parallel_actor
from database.db_context import DatabaseContext
from database.models.gene_model import GeneRead
from database.models.mapped_edge_model import MappedEdgeRead
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.helper_fucns import get_array_chunks
from utilities import utils
from utilities.custom_exceptions import NotFoundException


def deal_with_contradictory_edges(mapped_edges_df: pd.DataFrame) -> pd.DataFrame:
    """
    Deal with contradictory edges in dataframe.
    If there are multiple edges with the same highest evidence count, select the edge with the lowest Id (deterministic).
    If there is only one edge with the highest evidence count, select it.
    Remove the other edges from dataframe.
    Return the dataframe with the selected edge.

    Args:
        mapped_edges_df: pd.DataFrame
            The dataframe with the mapped edges.

    Returns:
        pd.DataFrame
            The dataframe with the selected edge.
    """
    try:
        #get unique source node and target node pairs from mapped edges dataframe
        unique_source_target_pairs = mapped_edges_df[["Source_Node_Id", "Target_Node_Id"]].drop_duplicates()

        #for each unique source node and target node pair, get all edges between them
        for index, row in unique_source_target_pairs.iterrows():
            Source_Node_Id = row["Source_Node_Id"]
            Target_Node_Id = row["Target_Node_Id"]
            #get all edges between source and target nodes
            edges_between_source_and_target = mapped_edges_df[(mapped_edges_df["Source_Node_Id"] == Source_Node_Id) & (mapped_edges_df["Target_Node_Id"] == Target_Node_Id)]

            if len(edges_between_source_and_target) > 1:
                #calculate the evidence count for each edge
                #evidence count is the number of evidences in the edge
                evidence_counts = []
                for index, row in edges_between_source_and_target.iterrows():
                    evidence_count = 0
                    
                    # Get the Info_Source value
                    info_source_raw = row.Info_Source
                    
                    # Handle different types of Info_Source
                    if isinstance(info_source_raw, dict):
                        # If it's already a dictionary, use it directly
                        info_source = info_source_raw
                    elif isinstance(info_source_raw, str):
                        # Clean the Info_Source string by removing problematic characters
                        cleaned_info_source = info_source_raw
                        # Remove non-breaking spaces and other problematic characters
                        cleaned_info_source = cleaned_info_source.replace('\xa0', ' ')  # non-breaking space
                        cleaned_info_source = cleaned_info_source.replace('\u00a0', ' ')  # another non-breaking space variant
                        cleaned_info_source = cleaned_info_source.replace('\r', '')  # carriage return
                        cleaned_info_source = cleaned_info_source.replace('\t', ' ')  # tab
                        # Remove any other control characters except newlines
                        cleaned_info_source = ''.join(char for char in cleaned_info_source if ord(char) >= 32 or char in '\n\r')
                        
                        try:
                            # Try JSON parsing first (more robust for JSON data)
                            info_source = json.loads(cleaned_info_source)
                        except (json.JSONDecodeError, TypeError):
                            try:
                                # Fallback to ast.literal_eval for Python literals
                                info_source = ast.literal_eval(cleaned_info_source)
                            except (ValueError, SyntaxError) as e:
                                # If both parsing methods fail, create a default structure
                                print(f"Warning: Could not parse Info_Source for edge {row.get('Id', 'unknown')}: {str(e)}")
                                info_source = {"references": []}
                    else:
                        # If it's neither dict nor string, create a default structure
                        print(f"Warning: Unexpected Info_Source type for edge {row.get('Id', 'unknown')}: {type(info_source_raw)}")
                        info_source = {"references": []}
                    
                    # Calculate evidence count
                    try:
                        if isinstance(info_source, dict) and "references" in info_source:
                            for source in info_source["references"]:
                                if isinstance(source, dict) and "evidences" in source:
                                    evidence_count += len(source["evidences"])
                    except (KeyError, TypeError, AttributeError) as e:
                        # If the structure is unexpected, set evidence count to 0
                        print(f"Warning: Error calculating evidence count for edge {row.get('Id', 'unknown')}: {str(e)}")
                        evidence_count = 0
                    
                    evidence_counts.append(evidence_count)
                
                max_evidence = np.max(evidence_counts)
                tied_positions = np.where(evidence_counts == max_evidence)[0]
                tied_edges = edges_between_source_and_target.iloc[tied_positions]
                # Deterministic tie-break: lowest edge Id among equal-evidence candidates
                selected_edge = tied_edges.loc[tied_edges["Id"].idxmin()]
                        
                #remove the other edges from dataframe
                #remove the edges that are not the selected edge
                edges_to_remove = edges_between_source_and_target[edges_between_source_and_target["Id"] != selected_edge["Id"]]
                mapped_edges_df = mapped_edges_df[~mapped_edges_df.isin(edges_to_remove).all(axis=1)]
                
        #return the dataframe with the selected edge
        return mapped_edges_df

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error dealing with contradictory edges: {str(e)}"
        )




utils.log_execution_time
def get_network_object(mapped_edges_df: pd.DataFrame, boolean_modelling_method: BooleanModelingMethodEnum, req_interaction_types: List[str] = None) -> Network:
  
    try:
        #get all genes from database
        db = DatabaseContext()
        
        network_edges_list: List[NetworkEdge] = []
        
        #get all mapped edges from database
        mapped_edges_db = db.mapped_edges.list_all_edges()
        #filter mapped edges based on interaction types for both dataframe and database
        if req_interaction_types is not None:
            mapped_edges_df = mapped_edges_df[mapped_edges_df["Interaction_Type"].isin(req_interaction_types)]
            #deal contradictory edges in dataframe
            mapped_edges_df = deal_with_contradictory_edges(mapped_edges_df)


        #convert list of mapped edges to list of network_edges using parallel processing
        network_edges_list = convert_edges_to_network_edges(mapped_edges_df, mapped_edges_db)
        if len(network_edges_list) == 0:
            raise NotFoundException(
                detail="Network object cannot be created as no mapped edges were found"
            )

        #convert list of genes to list of network_nodes using parallel processing
        genes_from_db = db.gene.list_genes()
        network_nodes_list = convert_nodes_to_network_nodes(network_edges_list, genes_from_db)
        if len(network_nodes_list) == 0:
            raise NotFoundException(
                detail="Network object cannot be created as no mapped nodes were found"
            )

        network = Network(
            name="Network", 
            description="", 
            nodes=network_nodes_list, 
            edges=network_edges_list,
            rules=[],
            boolean_modelling_method=boolean_modelling_method
        )

        return network
    
    except NotFoundException as not_found_exception:
        raise not_found_exception

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating network object: {str(e)}"
        )


