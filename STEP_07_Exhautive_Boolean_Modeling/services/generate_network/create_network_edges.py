from typing import List, Set as TypingSet
import pandas as pd
import ray
from sympy import Dict
from tqdm import tqdm

from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import NetworkEdge
from database.models.mapped_edge_model import MappedEdgeRead
from utilities import utils


@ray.remote
class NetworkEdges_ResultsAggregator:
    """
    Actor to aggregate unique NetworkEdge objects from parallel tasks.
    """
    def __init__(self):
        # Use a set to automatically handle duplicates based on NetworkEdge's hash/eq
        self.aggregated_edges: TypingSet[NetworkEdge] = set()
        self.errors: List[str] = []

    def add_edges(self, edges_from_chunk: List[NetworkEdge]):
        """Receives a list of edges from a task and adds them to the set."""
        # The update operation efficiently adds only new unique edges
        self.aggregated_edges.update(edges_from_chunk)
    
    def get_result(self) -> TypingSet[NetworkEdge]:
        """Returns the final set of unique edges."""
        return self.aggregated_edges    
    
    def record_error(self, error_message: str):
        """Records an error message from a failed task."""
        self.errors.append(error_message)

    def get_errors(self) -> List[str]:
        """Returns the list of errors from failed tasks."""
        return self.errors


@ray.remote
def process_and_update_edges(
    aggregator: ray.actor.ActorHandle,
    start_idx: int,
    end_idx: int,
    edges_list: List[Dict],
    mapped_edges_db: List[MappedEdgeRead]
) -> bool:
    """
    Processes a chunk of edges and sends them to the ResultsAggregator actor.
    
    Args:
        aggregator: Ray actor handle for the ResultsAggregator
        start_idx: Starting index of the chunk
        end_idx: Ending index of the chunk
        edges_list: List of edge dictionaries to process
        mapped_edges_db: List of all mapped edge objects
        
    Returns:
        bool: True if processing completed successfully, False otherwise
    """
    try:
        chunk_network_edges = []
        
        for idx in range(start_idx, end_idx):
            edge = edges_list[idx]
            mapped_edge = next((mapped_edge for mapped_edge in mapped_edges_db if mapped_edge.id == edge['Id']), None)
            if mapped_edge:
                chunk_network_edges.append(NetworkEdge(**mapped_edge.model_dump()))
        
        if chunk_network_edges:
            aggregator.add_edges.remote(chunk_network_edges)
        return True
    except Exception as e:
        error_message = f"Error processing edge chunk {start_idx} to {end_idx}: {str(e)}"
        aggregator.record_error.remote(error_message)
        return False

@utils.log_execution_time(name="Convert Edges to Network Edges - Parallel Actor")
def process_edges_parallel(mapped_edges_df: pd.DataFrame, mapped_edges_db: List[MappedEdgeRead]) -> List[NetworkEdge]:
    """
    Process edges in parallel using Ray and a ResultsAggregator actor.
    
    Args:
        mapped_edges_df: DataFrame containing edge data
        mapped_edges_db: List of mapped edge objects
        
    Returns:
        List of all processed NetworkEdge objects
    """
    try:
            
        # Convert DataFrame to list of dictionaries
        edges_list = mapped_edges_df.to_dict(orient='records')
        
        # Create Ray references for shared data
        edges_list_ref = ray.put(edges_list)
        mapped_edges_db_ref = ray.put(mapped_edges_db)
        
        # Initialize ResultsAggregator actor
        aggregator = NetworkEdges_ResultsAggregator.remote()
        
        # Calculate chunk size based on available CPU resources
        chunk_size = 1 if len(edges_list) < 500 else len(edges_list) // (ray.available_resources().get("CPU", 1))
        chunk_size = max(1, int(chunk_size))
        
        # Launch parallel tasks
        parallel_tasks = []
        for i in range(0, len(edges_list), chunk_size):
            chunk_start = i
            chunk_end = min(i + chunk_size, len(edges_list))
            parallel_tasks.append(
                process_and_update_edges.remote(
                    aggregator,
                    chunk_start,
                    chunk_end,
                    edges_list_ref,
                    mapped_edges_db_ref
                )
            )
        
        # Setup progress tracking
        total_tasks = len(parallel_tasks)
        pbar = tqdm(total=total_tasks, desc="Processing_Edges_Chunks_in_Parallel", dynamic_ncols=True, position=0)
        completed_tasks_count = 0
        failed_tasks_count = 0
        
        task_remaining = parallel_tasks[:]
        while task_remaining:
            done_tasks, task_remaining = ray.wait(task_remaining, num_returns=1, timeout=5.0)
            if not done_tasks:
                continue
            for task in done_tasks:
                try:
                    success = ray.get(task)
                    if not success:
                        failed_tasks_count += 1
                    completed_tasks_count += 1
                    pbar.update(1)
                    pbar.set_postfix_str(f"Completed: {completed_tasks_count}/{total_tasks}, Failed: {failed_tasks_count}")
                except ray.exceptions.RayTaskError as e:
                    print(f"Error retrieving result for a task: {e}")
                    failed_tasks_count += 1
                    completed_tasks_count += 1
                    pbar.update(1)
                    pbar.set_postfix_str(f"Completed: {completed_tasks_count}/{total_tasks}, Failed: {failed_tasks_count}")
        
        pbar.close()
        
        # Check if actor has failed tasks
        errors = ray.get(aggregator.get_errors.remote())
        if errors:
            print(f"Failed tasks: {len(errors)}")
            for error in errors[:5]:  # Show first 5 errors
                print(f"  - {error}")
            raise Exception(f"Failed tasks: {len(errors)}")
        
        # Retrieve final aggregated edge set from actor
        unique_edges_set = ray.get(aggregator.get_result.remote())
        network_edges_list = list(unique_edges_set)
        
        print("[Edge Processing -> Removing Duplicates]")
        print(f"Total Unique Edges: {len(network_edges_list)}")
        
        return network_edges_list
        
    except Exception as e:
        print(f"Error in process_edges_parallel: {str(e)}")
        # Re-raise the exception to maintain error propagation
        raise Exception(f"Error in process_edges_parallel: {str(e)}")
    

@utils.log_execution_time(name="Convert Edges to Network Edges - Parallel Actor")
def convert_edges_to_network_edges(mapped_edges_df: pd.DataFrame, mapped_edges_db: List[MappedEdgeRead]) -> List[NetworkEdge]:
    """
    Convert edges to network edges.
    """
    try:
        network_edges_list: List[NetworkEdge] = set()
        #get all edge ids from mapped edges as list of ints (from dataframe)
        edge_ids = [edge.Id for edge in mapped_edges_df.itertuples()]

        #get all edges from database
        mapped_edges = [edge for edge in mapped_edges_db if edge.id in edge_ids]

        #convert list of mapped edges to list of network_edges
        for edge in mapped_edges:
            network_edges_list.add(NetworkEdge(**edge.model_dump()))

        return list(network_edges_list)
    
    except Exception as e:
        print(f"Error in convert_edges_to_network_edges: {str(e)}")
        raise Exception(f"Error in convert_edges_to_network_edges: {str(e)}")
            
