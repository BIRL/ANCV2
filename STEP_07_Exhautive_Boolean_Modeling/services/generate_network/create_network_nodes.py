import ray
import time
from typing import List, Set as TypingSet # Use TypingSet for type hints

# Assuming these imports are correct and necessary
from sympy import Set as SympySet, Tuple # Keeping original import if used elsewhere, but use typing.Set for type hints
from tqdm import tqdm
from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import NetworkEdge, NetworkNode
from database.models.gene_model import GeneRead # Assuming GeneRead is a Pydantic model or similar
from utilities import utils # Assuming utils.log_execution_time exists

# Ensure NetworkNode is hashable for use in sets. Pydantic models usually are if fields are hashable.
# If not, you might need to define __hash__ and __eq__ or use a tuple representation as keys.

@ray.remote
class NetworkNodes_ResultsAggregator: # <<< RENAMED HERE
    """
    Actor to aggregate unique NetworkNode objects (results) from parallel tasks.
    """
    def __init__(self):
        # Use a set to automatically handle duplicates based on NetworkNode's hash/eq
        self.aggregated_nodes: TypingSet[NetworkNode] = set()
        self.errors: List[str] = []

    def add_nodes(self, nodes_from_chunk: List[NetworkNode]):
        """Receives a list of nodes from a task and adds them to the set."""
        # The update operation efficiently adds only new unique nodes
        self.aggregated_nodes.update(nodes_from_chunk)
    
    def get_result(self) -> TypingSet[NetworkNode]:
        """Returns the final set of unique nodes (without source_node_ids populated yet) and errors."""
        return self.aggregated_nodes    
    
    def record_error(self, error_message: str):
        """Records an error message from a failed task."""
        self.errors.append(error_message)

    def get_errors(self) -> List[str]:
        """Returns the list of errors from failed tasks."""
        return self.errors


@ray.remote
def process_and_update_nodes(
    aggregator: ray.actor.ActorHandle, # Type hint remains ActorHandle
    start_idx: int,
    end_idx: int,
    network_edges: List[NetworkEdge],
    genes_from_db: List[GeneRead]
) -> bool:
    """
    Processes a chunk of edges, finds unique nodes within the chunk,
    and sends them to the ResultsAggregator actor.
    Does NOT calculate source_node_ids here.
    """
    try:
        chunk_nodes_set: TypingSet[NetworkNode] = set()
        genes_dict = {gene.id: gene for gene in genes_from_db}

        for idx in range(start_idx, end_idx):
            edge = network_edges[idx]
            source_gene = genes_dict.get(edge.source_node_id)
            target_gene = genes_dict.get(edge.target_node_id)
            if source_gene:
                chunk_nodes_set.add(NetworkNode(**source_gene.model_dump()))
            if target_gene:
                chunk_nodes_set.add(NetworkNode(**target_gene.model_dump()))

        if chunk_nodes_set:
             aggregator.add_nodes.remote(list(chunk_nodes_set))
        return True
    except Exception as e:
        error_message = f"Error processing node chunk {start_idx}-{end_idx}: {str(e)}"
        aggregator.record_error.remote(error_message)
        return False


@utils.log_execution_time(name="Convert Nodes to Network Nodes (Actor)")
def process_nodes_parallel_actor(network_edges: List[NetworkEdge], genes_from_db: List[GeneRead]) -> List[NetworkNode]:
    """
    Processes nodes in parallel using Ray and a ResultsAggregator actor.
    Calculates source_node_ids after aggregation.
    """
    
    try:
       

        #put shared data into Ray object store
        network_edges_ref = ray.put(network_edges)
        genes_from_db_ref = ray.put(genes_from_db)
       

        #initialize ResultsAggregator actor
        aggregator = NetworkNodes_ResultsAggregator.remote()

        #submit tasks
        parallel_tasks = []
        num_edges = len(network_edges)

        #calculate chunk size
        chunk_size = int(max(1, num_edges // (ray.available_resources().get("CPU", 1))))

        #submit tasks
        for i in range(0, num_edges, chunk_size):
            chunk_start = i
            chunk_end = min(i + chunk_size, num_edges)
            parallel_tasks.append(process_and_update_nodes.remote(
                      aggregator, # Pass actor handle
                      chunk_start,
                      chunk_end,
                      network_edges_ref,
                      genes_from_db_ref
                  ))
        
        #progress bar
        total_tasks = len(parallel_tasks)
        pbar = tqdm(total=total_tasks, desc="Processing_Nodes_Chunks_in_Parallel", dynamic_ncols=True, position=0)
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

        #check if actor has failed tasks
        errors = ray.get(aggregator.get_errors.remote())
        if errors:
            print(f"Failed tasks: {errors}")
            raise Exception(f"Failed tasks: {errors}")
        
        #retrieve final aggregated node set from actor
        unique_nodes_set = ray.get(aggregator.get_result.remote()) # Actor method call uses the handle `aggregator` 

        #calculate source_node_ids for unique nodes 
        target_to_sources_map = {}
        for edge in network_edges:
            if edge.target_node_id not in target_to_sources_map:
                target_to_sources_map[edge.target_node_id] = set()
            target_to_sources_map[edge.target_node_id].add(edge.source_node_id)

        final_node_list = list(unique_nodes_set)
        for node in tqdm(final_node_list, desc="Populating source_node_ids"):
            source_ids = target_to_sources_map.get(node.id, set())
            node.source_node_ids = list(source_ids)

        return final_node_list
    
    except Exception as e:
        print(f"Error in process_nodes_parallel_actor: {str(e)}")
        # Return an empty list if an error occurs
        raise Exception(f"Error in process_nodes_parallel_actor: {str(e)}")



@utils.log_execution_time(name="Convert Nodes to Network Nodes - Parallel Actor")
def convert_nodes_to_network_nodes(network_edges: List[NetworkEdge], genes_from_db: List[GeneRead]) -> List[NetworkNode]:
    """
    Convert nodes to network nodes.
    """
    try:
        network_nodes_list: List[NetworkNode] = set()

        #source node ids
        source_node_ids = [edge.source_node_id for edge in network_edges]

        #target node ids
        target_node_ids = [edge.target_node_id for edge in network_edges]

        #get all nodes from database
        nodes_from_db = [node for node in genes_from_db if node.id in source_node_ids or node.id in target_node_ids]

        #convert list of genes to list of network_nodes
        for node in nodes_from_db:
            network_node = NetworkNode(**node.model_dump())
            network_node.source_node_ids = []
            network_node.incoming_edges = []
            network_node.outgoing_edges = []
            for edge in network_edges:
                if edge.target_node_id == node.id:
                    network_node.source_node_ids.append(edge.source_node_id)
                if edge.source_node_id == node.id:
                    network_node.outgoing_edges.append(edge.id)
                if edge.target_node_id == node.id:
                    network_node.incoming_edges.append(edge.id)
            network_nodes_list.add(network_node)

        return list(network_nodes_list)
    
    except Exception as e:
        print(f"Error in convert_nodes_to_network_nodes: {str(e)}")
        raise Exception(f"Error in convert_nodes_to_network_nodes: {str(e)}")

