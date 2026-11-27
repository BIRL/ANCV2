from typing import List, Tuple

import numpy as np
from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import Network, NetworkEdge, NetworkNode

_WEIGHT_TIE_ATOL = 1e-10


def get_target_nodes(network: Network) -> List[NetworkNode]:
    """
    Get all target nodes from a network.
    
    Args:
        network (Network): The network to analyze
        
    Returns:
        List[NetworkNode]: List of target nodes
        
    Raises:
        TypeError: If network is not a Network instance
        ValueError: If network is empty or malformed
    """
    try:
            
        # Get a set of all target node IDs from the edges
        target_ids = {edge.target_node_id for edge in network.edges}

        # Filter nodes that match the target IDs
        target_nodes = [node for node in network.nodes if node.id in target_ids]
        
        if not target_nodes:
            raise ValueError("No target nodes found in the network")
            
        return target_nodes
    except Exception as e:
        raise RuntimeError(f"Error getting target nodes: {str(e)}") from e


def get_array_chunks(array_length: int, max_chunks: int = 1500, min_chunk_size: int = 1) -> List[Tuple[int, int]]:
    """
    Divide the length of an array into chunks.

    Args:
        array_length (int): Length of the array to be divided
        max_chunks (int): Maximum allowed number of chunks (default is 500)
        min_chunk_size (int): Minimum size of each chunk (default is 500)

    Returns:
        List[Tuple[int, int]]: List of tuples with start and end indices of chunks
        
    Raises:
        ValueError: If input parameters are invalid
        TypeError: If input types are incorrect
    """
    try:
            
        # Ensure the total number of chunks is not greater than `max_chunks`
        max_possible_chunks = -(-array_length // min_chunk_size)  # Using negation trick to round up integer division
        num_chunks = min(max_chunks, max_possible_chunks)

        # Calculate chunk size
        chunk_size = max(min_chunk_size, array_length // num_chunks)
        
        # Create the chunks
        chunks = []
        for start in range(0, array_length, chunk_size):
            end = min(start + chunk_size, array_length)  # Ensure the last chunk doesn't exceed array length
            chunks.append((start, end))
        
        if not chunks:
            raise ValueError("Failed to create chunks")
            
        return chunks
    except Exception as e:
        raise RuntimeError(f"Error creating array chunks: {str(e)}") from e


def create_meshgrid(len1: int, len2: int) -> np.ndarray:
    """
    Create a mesh grid of two arrays by their lengths.

    Args:
        len1 (int): Length of the first array (0 to len1-1)
        len2 (int): Length of the second array (0 to len2-1)

    Returns:
        numpy.ndarray: A 2D array where each row is a combination of elements

    Raises:
        ValueError: If input lengths are invalid
        TypeError: If input types are incorrect
    """
    try:
        if not isinstance(len1, int) or not isinstance(len2, int):
            raise TypeError("Both lengths must be integers")
        if len1 <= 0 or len2 <= 0:
            raise ValueError("Both lengths must be positive")
            
        array1 = np.arange(len1)  # Create the first array: 0 to len1-1
        array2 = np.arange(len2)  # Create the second array: 0 to len2-1
        
        # Create the mesh grid
        grid1, grid2 = np.meshgrid(array1, array2)
        
        # Combine the grids into pairs of combinations
        combinations = np.column_stack([grid1.ravel(), grid2.ravel()])
        
        if combinations.size == 0:
            raise ValueError("Failed to create meshgrid combinations")
            
        return combinations
    except Exception as e:
        raise RuntimeError(f"Error creating meshgrid: {str(e)}") from e


def get_ordered_source_nodes_for_target(
    target_node: NetworkNode,
    network_nodes: List[NetworkNode],
    network_edges: List[NetworkEdge],
) -> Tuple[List[str], List[str]]:
    """
    Return (source_nodes, inhibitory_source_nodes) in stable sorted name order.
    """
    source_ids = set(target_node.source_node_ids or [])
    if not source_ids:
        return [], []

    id_to_name = {node.id: node.name for node in network_nodes}
    inhibitory_ids = {
        edge.source_node_id
        for edge in network_edges
        if edge.target_node_id == target_node.id
        and edge.source_node_id in source_ids
        and edge.interaction_type == "Inhibits"
    }

    source_nodes = sorted(id_to_name[sid] for sid in source_ids if sid in id_to_name)
    inhibitory = sorted(id_to_name[sid] for sid in inhibitory_ids if sid in id_to_name)
    return source_nodes, inhibitory


def select_best_combination_index(updated_weights: np.ndarray, total_combinations: int) -> int:
    """
    Pick the combination with the highest EM weight; ties break to the lowest index.
    """
    max_weight = float(np.max(updated_weights))
    tied_indices = np.flatnonzero(
        np.isclose(updated_weights, max_weight, rtol=0.0, atol=_WEIGHT_TIE_ATOL)
    )
    if tied_indices.size == 0:
        return int(np.argmax(updated_weights))

    initial_weights = np.full(total_combinations, 1.0 / total_combinations, dtype=np.float64)
    bf_scores = updated_weights[tied_indices] / initial_weights[tied_indices]
    return int(tied_indices[int(np.argmax(bf_scores))])


def generate_rule_string(selected_combination: int, source_nodes: list, inhibatry_source_nodes: list, total_source_nodes: int) -> str:
    """
    Generate a boolean rule string from the selected combination.
    
    Args:
        selected_combination (int): The selected binary combination
        source_nodes (list): List of source node names
        total_source_nodes (int): Total number of source nodes
    
    Returns:
        str: The generated rule string with AND (&&) and OR (||) operators
        
    Raises:
        ValueError: If input parameters are invalid
        TypeError: If input types are incorrect
    """
    try:
        combination_binary = bin(selected_combination)[2:].zfill(total_source_nodes - 1)
        

        if source_nodes[0] in inhibatry_source_nodes:
            rule_string = f"!{source_nodes[0]}"
        else:
            rule_string = f"{source_nodes[0]}"

        
        for index, bit in enumerate(combination_binary):
            if bit not in "01":
                raise ValueError(f"Invalid bit value: {bit}")
            if bit == "1":
                if source_nodes[index + 1] not in inhibatry_source_nodes:
                    rule_string += f" && {source_nodes[index + 1]}"
                else:
                    rule_string += f" && !{source_nodes[index + 1]}"
            else:
                if source_nodes[index + 1] not in inhibatry_source_nodes:
                    rule_string += f" || {source_nodes[index + 1]}"
                else:
                    rule_string += f" || !{source_nodes[index + 1]}"
        
        #Added to network mode where tison rules are being generated.
        # #convert any special character in rule_string to a _
        # rule_string = rule_string.replace("(", "_").replace(")", "_").replace(".", "_").replace("-", "_")

        return rule_string
    except Exception as e:
        raise RuntimeError(f"Error generating rule string: {str(e)}") from e