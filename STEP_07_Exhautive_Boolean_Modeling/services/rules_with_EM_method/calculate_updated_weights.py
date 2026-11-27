import numpy as np
import ray
from tqdm import tqdm



def calculate_updated_weights(
    c_idx: int, p_probabilities: np.ndarray, total_samples: int
) -> float:
    # Calculate the summation of probabilities for the specified index across all samples
    summation = np.sum(
        p_probabilities[:, c_idx]
    )

    # Normalize the summation by the total number of samples
    updated_weight = summation / total_samples

    if updated_weight <= 0:
        print(f"Warning: Updated weight for index {c_idx} is less than or equal to 0: {updated_weight}")

    return updated_weight


def compute_updated_weights_without_cuncurrency(total_combinations, total_samples, p_probabilities, converged_combinations):
    updated_weights = np.zeros((total_combinations), dtype="float64")

    for c_index in range(total_combinations):
        if converged_combinations[c_index] == 0:  # checking if converged or not
            updated_weights[c_index] = calculate_updated_weights(
                c_index, p_probabilities, total_samples
            )

    return updated_weights


@ray.remote
def compute_chunk_updated_weights(
    c_start: int,
    c_end: int,
    p_probabilities_ref,
    converged_combinations_ref,
    total_samples: int,
    prev_weights_ref,
) -> dict:
    """
    Compute updated weights for a chunk of combinations.
    Returns a dictionary containing either the results or an error message.
    """
    try:
        chunk_results = np.zeros(c_end - c_start, dtype="float64")
        for c_idx in range(c_start, c_end):
            if converged_combinations_ref[c_idx] == 0:
                updated_weight = calculate_updated_weights(
                    c_idx, p_probabilities_ref, total_samples
                )
                chunk_results[c_idx - c_start] = updated_weight
            else:
                chunk_results[c_idx - c_start] = prev_weights_ref[c_idx]
        return {
            "chunk_results": chunk_results,
            "c_start": c_start,
            "c_end": c_end
        }
    except Exception as e:
        error_message = f"Error processing chunk {c_start} to {c_end}: {str(e)}"
        return {"error": error_message}


def compute_updated_weights_with_cuncurrency(total_combinations, total_samples, p_probabilities_ref, converged_combinations_ref, prev_weights_ref):
    """
    Compute the updated weights for all combinations with concurrency.
    """
    try:
        # Initialize result array
        new_updated_weights = np.zeros(total_combinations, dtype="float64")
        
        # Process in chunks optimized for large datasets
        chunks = 1 if total_combinations < 500 else total_combinations // 500
        parallel_tasks = []
        
        # Process combinations in chunks
        for c_start in range(0, total_combinations, chunks):
            c_end = min(c_start + chunks, total_combinations)
            
            # Start new task
            parallel_tasks.append(
                compute_chunk_updated_weights.remote(
                    c_start=c_start,
                    c_end=c_end,
                    p_probabilities_ref=p_probabilities_ref,
                    converged_combinations_ref=converged_combinations_ref,
                    total_samples=total_samples,
                    prev_weights_ref=prev_weights_ref
                )
            )

        # Setup tracking
        chunks_processed = 0
        chunks_failed = 0
                
        while parallel_tasks:
            done, parallel_tasks = ray.wait(parallel_tasks, num_returns=1)
            completed_task = done[0]
            chunk_result = ray.get(completed_task)
            
            if "error" in chunk_result:
                chunks_failed += 1
                print(f"Error in chunk processing: {chunk_result['error']}")
            else:
                chunks_processed += 1
                new_updated_weights[chunk_result["c_start"]:chunk_result["c_end"]] = chunk_result["chunk_results"]


        if np.all(new_updated_weights <= 0):
            raise ValueError("All updated weights are less than or equal to 0.")
        


        return new_updated_weights
        
    except ray.exceptions.RayError as e:
        raise RuntimeError(f"Ray parallel computation error: {str(e)}") from e
    except Exception as e:
        raise RuntimeError(f"Error in weight computation with concurrency: {str(e)}") from e

