import time
from typing import List
from fastapi import HTTPException
import networkx as nx
import pandas as pd
import ray
from tqdm import tqdm
from database.db_context import DatabaseContext
from database.models.gene_model import GeneRead
from database.models.mapped_edge_model import MappedEdgeRead








@ray.remote
def dijkstra_remote(chunk_start, chunk_end, graph: nx.DiGraph, list_of_edges_to_search: List[dict]):
    try:
        edges_found = [] 
        # edges_not_found = []

        # Get list of nodes in the chunk
        list_of_edges_to_search_chunk = list_of_edges_to_search[chunk_start:chunk_end]

        for edge_to_search in list_of_edges_to_search_chunk:
            shortest_paths = find_shortest_paths_between_nodes(graph, edge_to_search)
            if shortest_paths:
                edges_found.append(shortest_paths)
        return {'edges_found': edges_found}
    except Exception as e:
        return {'error': str(e)}


def find_edges_with_dijkstra(mapped_edges_list: List[dict], list_of_edges_to_search: List[dict]):
    print("[Service] find_edges_with_dijkstra")

    if not mapped_edges_list:
        raise Exception("No mapped edges found in the file. Please ensure you're uploading the correct Mapped_Edges_File.csv from STEP_02.")
    
    if not list_of_edges_to_search:
        raise Exception("No edges to search found in the file. Please ensure you're uploading the correct Edges_To_Search_File.csv from STEP_06.")
    
    # # Get list of nodes from the mapped edges list
    # set_of_nodes = set()
    # for edge in mapped_edges_list:
    #     set_of_nodes.add(frozenset({"id": edge["Source_Node_Id"], "name": edge["Source_Node"]}.items()))
    #     set_of_nodes.add(frozenset({"id": edge["Target_Node_Id"], "name": edge["Target_Node"]}.items()))

    # # Convert set of nodes to list of nodes
    # list_of_nodes = [dict(node) for node in set_of_nodes]

    # Create graph
    graph = nx.DiGraph()
    for edge in mapped_edges_list:
        graph.add_edge(
            edge["Source_Node_Id"], 
            edge["Target_Node_Id"], 
            attr_dict=edge, 
            interaction_type=edge["Interaction_Type"], 
            source_node_name=edge["Source_Node"], 
            target_node_name=edge["Target_Node"], 
            weight=1
        )  # Using 1 as default weight since interaction_type is a string

    
    
    graph_ref = ray.put(graph)
    list_of_edges_to_search_ref = ray.put(list_of_edges_to_search)

    # # Determine chunk size
    if len(list_of_edges_to_search) < 500:
        chunk_size = max(1, len(list_of_edges_to_search))
    else:
        chunk_size = max(1, len(list_of_edges_to_search) // 500)

    # Launch parallel tasks
    parallel_tasks = []
    for i in range(0, len(list_of_edges_to_search), chunk_size):
        chunk_start = i
        chunk_end = min(i + chunk_size, len(list_of_edges_to_search))
        parallel_tasks.append(dijkstra_remote.remote(chunk_start, chunk_end, graph_ref, list_of_edges_to_search_ref))


    
    # Process results with progress tracking
    edges_found = []
    total_tasks = len(parallel_tasks)
    tasks_failed = 0
    
    # Setup progress tracking
    pbar = tqdm(total=total_tasks, dynamic_ncols=False, ncols=80, position=0)
    status_bar = tqdm(bar_format='{desc}', position=1, leave=True)
    try:
        while parallel_tasks:
            done, parallel_tasks = ray.wait(parallel_tasks, num_returns=1)
            completed_task = done[0]
            
            # Process completed chunk
            result = ray.get(completed_task)
            if 'error' in result:
                tasks_failed += 1
                print(f"Error: {result['error']}")
            else:
                edges_found.extend(result['edges_found'])
                # edges_not_found.extend(result['edges_not_found'])
        
            # Update status bars
            status = f"Chunks Processed: {pbar.n}/{total_tasks} | Chunks Failed: {tasks_failed}/{total_tasks} | Time: {pbar.format_interval(pbar.last_print_t - pbar.start_t)}"
            status_bar.set_description_str(status)
            pbar.update(1)
    
        pbar.close()
        status_bar.close()
        
    except Exception as e:
        print(f"Error: {e}")
        raise Exception(f"Error: {e}")
    
    print(f"Total paths found: {len(edges_found)}")

    edges_found_df = pd.DataFrame(edges_found)
    # edges_not_found_df = pd.DataFrame(edges_not_found)
    
    return edges_found_df


def find_shortest_paths_between_nodes(graph: nx.DiGraph, edge_to_search: dict):
    try:
        # Find shortest path between source and target nodes
        path = nx.shortest_path(graph, edge_to_search["Source_Node_Id"], edge_to_search["Target_Node_Id"])
        if len(path) == 0:
            return None
        if len(path) >= 1:
            return {
                'Source_Node_Id': path[0],
                'Target_Node_Id': path[-1],
                'Source_Node': edge_to_search["Source_Node"],
                'Target_Node': edge_to_search["Target_Node"],
                'Path_Nodes': path,
                'Path_Length': len(path)
            }  
    except (nx.NetworkXNoPath, nx.NodeNotFound) as e:
        return {
            'Source_Node_Id': edge_to_search["Source_Node_Id"],
            'Target_Node_Id': edge_to_search["Target_Node_Id"],
            'Source_Node': edge_to_search["Source_Node"],
            'Target_Node': edge_to_search["Target_Node"],
            'Path_Nodes': [],
            'Path_Length': 0
        }
    except Exception as e:
        raise Exception(f"Error in find_shortest_paths_between_nodes: {e}")