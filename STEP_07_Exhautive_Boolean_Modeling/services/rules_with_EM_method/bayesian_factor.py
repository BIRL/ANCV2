import numpy as np

def calculate_BF_score(total_combinations: int, converged_combs_indicies: np.ndarray, updated_weights: np.ndarray):
    #calculate the BA score for all converged combinations
    bf_score = np.zeros(len(converged_combs_indicies), dtype=np.float64)
    initial_weights = np.full(total_combinations, 1/total_combinations, dtype=np.float64)
    
    for index, combination in enumerate(converged_combs_indicies):
        bf_score[index] = updated_weights[combination] / initial_weights[combination]
        
    return bf_score

