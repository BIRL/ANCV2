import numpy as np
import ray
from tqdm import tqdm

from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.config import NOISE
from utilities import utils

EPSILON = 1e-10

def continuous_and(value1: float, value2: float) -> float:
    """Simulate AND logic gate for continuous values."""
    try:
        return value1 * value2
    except Exception as e:
        raise ValueError(f"Error in continuous_and operation: {str(e)}") from e

def continuous_or(value1: float, value2: float) -> float:
    """Simulate OR logic gate for continuous values."""
    try:
        return 1 - (1 - value1) * (1 - value2)
    except Exception as e:
        raise ValueError(f"Error in continuous_or operation: {str(e)}") from e

def gaussian_function_numpy(
    t_observed: float,
    t_predicted: float,
    sigma: float = NOISE,
) -> float:
    """
    Calculate the Gaussian probability density function for EM algorithm.
    Uses log-space calculations for numerical stability with large values.
    
    The Gaussian PDF is used to calculate the likelihood of observing a certain
    value given a predicted value and noise level (sigma).
    
    PDF(x) = (1/(sigma*sqrt(2π))) * e^(-(x-μ)²/(2*sigma²))
    
    For our case: 
    - μ is t_predicted
    - x is t_observed
    - The difference (x-μ) is how far observation is from prediction
    """
    try:
        #Previous implementation (kept for reference)
        
        
        # # Calculate difference between observed and predicted values
        diff = t_observed - t_predicted
        # norm_term = 1/(sigma * (2 * np.pi)**0.5)
        # log_norm = np.log(1 + norm_term)
        # log_exp_term = -((diff) ** 2) / (2 * sigma**2)
        # log_result = log_norm + log_exp_term
        # result = float(np.exp(log_result))

        # return result
        
        # Calculate log probability directly in log space to avoid underflow
        # Step 1: Calculate log of normalization constant (1/(sigma*sqrt(2π)))
        log_norm = np.log(1.0 / (sigma * np.sqrt(2 * np.pi)))
        
        # Step 2: Calculate log of exponential term e^(-(x-μ)²/(2*sigma²))
        # Rearranged for better numerical stability
        log_exp_term = -0.5 * ((diff / sigma) ** 2)
        
        # Step 3: Sum the log terms (equivalent to multiplying the original terms)
        log_prob = log_norm + log_exp_term
        
        # Convert from log space back to probability space with protection against underflow
        # np.exp() will underflow to 0 for values < -745 approximately
        if log_prob < -700:  # Conservative threshold to prevent underflow
            # Return smallest positive float instead of zero
            # This prevents likelihood from becoming exactly zero
            # which would cause problems in Bayesian/EM algorithms
            return np.finfo(float).tiny
        else:
            return float(np.exp(log_prob))
        
    except ZeroDivisionError as e:
        raise ValueError(f"Invalid sigma value in gaussian function: {str(e)}") from e
    except Exception as e:
        raise RuntimeError(f"Error in gaussian function calculation: {str(e)}") from e

def calculate_likelyhood(c_idx: int, s_idx: int, sample: np.array, t_observed: int) -> float:
    """
    Calculate the likelihood for a given combination and sample.
    """
    try:
        if not isinstance(sample, np.ndarray):
            raise TypeError("Sample must be a numpy array")
            
        operators_bin = bin(c_idx)[2:].zfill(sample.shape[0] - 1)
        predicted_val = sample[0]
        
        for j, op in enumerate(operators_bin):
            if op == "1":
                predicted_val = continuous_and(predicted_val, sample[j + 1])
            else:
                predicted_val = continuous_or(predicted_val, sample[j + 1])

        likelihood = gaussian_function_numpy(t_observed=t_observed, t_predicted=predicted_val)

        if likelihood == 0:
            print(f"Likelihood value Zero: | t_observed: {t_observed} | predicted_val: {predicted_val}")
            raise ValueError("Likelihood value is zero for t_observed: {t_observed} and predicted_val: {predicted_val}")
 
        return likelihood
    except IndexError as e:
        raise ValueError(f"Invalid sample dimensions or index: {str(e)}") from e
    
    except Exception as e:
        raise RuntimeError(f"Error calculating likelihood: {str(e)}") from e

def compute_likelyhood_without_cuncurrency(
    total_combinations: int, 
    normalized_SN_sample_data: np.ndarray, 
    normalized_TN_sample_data: np.ndarray
) -> np.ndarray:
    """
    Compute the likelihood values for all combinations without concurrency.
    """
    try:
        if not isinstance(normalized_SN_sample_data, np.ndarray) or not isinstance(normalized_TN_sample_data, np.ndarray):
            raise TypeError("Input data must be numpy arrays")
            
        total_samples = normalized_SN_sample_data.shape[0]
        
        if total_samples != normalized_TN_sample_data.shape[0]:
            raise ValueError("Sample data dimensions mismatch")
            
        likelihood_values = np.zeros(
                (total_samples, total_combinations), dtype="float64"    
            )
        
        for c_index in range(total_combinations):
                for s_index, sample in enumerate(normalized_SN_sample_data):
                    likelihood_values[s_index, c_index] = calculate_likelyhood(
                        c_idx=c_index,
                        s_idx=s_index,
                        sample=sample,
                        t_observed=normalized_TN_sample_data[s_index],
                    )

        return likelihood_values
    except Exception as e:
        raise RuntimeError(f"Error in likelihood computation without concurrency: {str(e)}") from e



@ray.remote
def compute_chunk_likelyhoods(
    c_start: int,
    c_end: int,
    s_start: int,
    s_end: int,
    normalized_SN_sample_data_ref: np.ndarray,
    normalized_TN_sample_data_ref: np.ndarray
) -> dict:
    """
    Compute the likelihood values for a chunk of combinations and samples.
    Returns a dictionary containing either the results or an error message.
    """
    try:
        # create 2d array of size s_end - s_start rows and c_end - c_start columns
        chunk_results = np.zeros((s_end - s_start, c_end - c_start), dtype="float64")
        for c_idx in range(c_start, c_end):
            for s_idx in range(s_start, s_end):
                sample = normalized_SN_sample_data_ref[s_idx]
                t_observed = normalized_TN_sample_data_ref[s_idx]

                likelyhood_value = calculate_likelyhood(
                    c_idx=c_idx,
                    s_idx=s_idx,
                    sample=sample,
                    t_observed=t_observed
                )
                chunk_results[s_idx - s_start, c_idx - c_start] = likelyhood_value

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


def compute_likelyhood_with_cuncurrency(
    total_combinations: int,
    total_samples: int,
    normalized_SN_sample_data_ref: ray.ObjectRef, 
    normalized_TN_sample_data_ref: ray.ObjectRef
) -> np.ndarray:
    """
    Compute the likelihood values for all combinations with concurrency.
    """
    try:
        # Initialize result array
        result = np.zeros((total_samples, total_combinations), dtype="float64")
        
        # Process in chunks optimized for large datasets
        chunk_size = 2 if total_combinations < 1000 else total_combinations // 500
        parallel_tasks = []
        
        # Process combinations in chunks
        for c_start in range(0, total_combinations, chunk_size):
            c_end = min(c_start + chunk_size, total_combinations)
            
            # Start new task for the entire sample set with this combination chunk
            parallel_tasks.append(
                compute_chunk_likelyhoods.remote(
                    c_start=c_start,
                    c_end=c_end,
                    s_start=0,
                    s_end=total_samples,
                    normalized_SN_sample_data_ref=normalized_SN_sample_data_ref,
                    normalized_TN_sample_data_ref=normalized_TN_sample_data_ref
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

        # Catering for zeros in likelihood values
        # Find minimum non-zero value and replace zeros with it
        #check if result is all zeros
        if np.all(result == 0):
            raise ValueError("All likelihood values are zeros")
        else:
            min_nonzero = np.min(result[result > 0])
            result = np.where(result == 0, min_nonzero, result)
                    
        return result
        
    except Exception as e:
        raise Exception(f"Error in likelihood computation with concurrency: {str(e)}") from e

     
