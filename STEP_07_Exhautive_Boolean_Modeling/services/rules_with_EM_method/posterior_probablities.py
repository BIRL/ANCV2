import numpy as np
from mpmath import mp
import ray
from tqdm import tqdm

from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.helper_fucns import create_meshgrid, get_array_chunks


def calculate_posterior_probabilites_numpy(
    c_idx: int, s_idx: int, likelihoods: np.ndarray, c_weights: np.ndarray
) -> float:
    """
    Calculate posterior probabilities using numpy instead of mpmath for better performance.

    Args:
        c_idx (int): Combination index
        s_idx (int): Sample index
        likelihoods (np.ndarray): Array of likelihood values
        c_weights (np.ndarray): Array of weights for each combination

    Returns:
        float: Posterior probability
    """
    if len(likelihoods) == 0 or len(c_weights) == 0:
        raise ValueError("likelihoods and prev_probabilities must not have 0 length.")

    # Numerator for the posterior probability
    numerator = likelihoods[s_idx, c_idx] * c_weights[c_idx]

    # Denominator for the posterior probability
    denominator = np.sum(likelihoods[s_idx, :] * c_weights)

    if denominator == 0:
        return float(0)
    

    # Posterior probability
    posterior_probability = numerator / denominator

    # if posterior_probability <= 0:
    #     print(f"posterior_probability is less than 0: {posterior_probability}")
    #     print(f"likelihoods: {likelihoods[s_idx, c_idx]}")
    #     print(f"c_weights: {c_weights[c_idx]}")
    #     print(f"numerator: {numerator}")
    #     print(f"denominator: {denominator}")
      

        
    return float(posterior_probability)


def compute_posterior_probabilities_without_cuncurrency(total_combinations, total_samples, likelihoods, c_weights):
    p_probilities = np.zeros((total_samples, total_combinations), dtype="float64")
    for c_index in range(total_combinations):
        for s_index in range(total_samples):
            p_probilities[s_index, c_index] = (
                calculate_posterior_probabilites_numpy(
                    c_index, s_index, likelihoods, c_weights
                )
            )

    return p_probilities


@ray.remote
def compute_chunk_posterior_probabilities(
    c_start: int,
    c_end: int,
    s_start: int,
    s_end: int,
    likelihoods_ref: ray.ObjectRef,
    c_weights_ref: ray.ObjectRef,
    converged_combs_indecies_ref: ray.ObjectRef
) -> dict:
    """
    Compute posterior probabilities for a chunk of combinations and samples.
    Returns a dictionary containing either the results or an error message.
    """
    try:
        chunk_results = np.zeros((s_end - s_start, c_end - c_start), dtype="float64")
        for c_idx in range(c_start, c_end):
            for s_idx in range(s_start, s_end):
                if converged_combs_indecies_ref[c_idx] == 0:
                    posterior_probability = calculate_posterior_probabilites_numpy(
                        c_idx, s_idx, likelihoods_ref, c_weights_ref
                    )
                    chunk_results[s_idx - s_start, c_idx - c_start] = posterior_probability
        return {
            "chunk_results": chunk_results,
            "s_start": s_start,
            "s_end": s_end,
            "c_start": c_start,
            "c_end": c_end
        }
    except Exception as e:
        error_message = f"Error processing chunk {c_start} to {c_end}: {str(e)}"
        return {"error": error_message}


def compute_posterior_probabilities_with_cuncurrency(i, total_combinations, total_samples, likelihoods_ref, c_weights_ref, converged_combs_indecies_ref):
    """
    Compute the posterior probabilities for all combinations with concurrency.
    """
    try:
        # Initialize result array
        result = np.zeros((total_samples, total_combinations), dtype="float64")
        
        # Process in chunks optimized for large datasets
        chunks = 1 if total_combinations < 500 else total_combinations // 500
        parallel_tasks = []
        
        # Process combinations in chunks
        for c_start in range(0, total_combinations, chunks):
            c_end = min(c_start + chunks, total_combinations)
            
            # Start new task for the entire sample set with this combination chunk
            parallel_tasks.append(
                compute_chunk_posterior_probabilities.remote(
                    c_start=c_start,
                    c_end=c_end,
                    s_start=0,
                    s_end=total_samples,
                    likelihoods_ref=likelihoods_ref,
                    c_weights_ref=c_weights_ref,
                    converged_combs_indecies_ref=converged_combs_indecies_ref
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
                result[chunk_result["s_start"]:chunk_result["s_end"], 
                      chunk_result["c_start"]:chunk_result["c_end"]] = chunk_result["chunk_results"]
                
    
        if i == 0:
            if np.all(result == 0):
                print(f"All posterior probabilities are 0 at the first iteration")
                raise Exception("All posterior probabilities are 0 at the first iteration" )
            if np.all(result == result[0]):
                print(f"All posterior probabilities are the same at the first iteration")
                raise Exception("All posterior probabilities are the same at the first iteration" )

        
        # Catering for zeros in p_probilities
        min_nonzero = np.min(result[result > 0])
        result = np.where(result == 0, min_nonzero, result)

        return result
        
    except ray.exceptions.RayError as e:
        raise RuntimeError(f"Ray parallel computation error: {str(e)}") from e
    except Exception as e:
        raise RuntimeError(f"Error in posterior probability computation with concurrency: {str(e)}") from e


    
