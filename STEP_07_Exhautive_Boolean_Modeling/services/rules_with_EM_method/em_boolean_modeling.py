import traceback
from typing import List
import numpy as np
import pandas as pd
import ray
from tqdm import tqdm

from Ray_Cluster.ray_helper_functions import init_ray_cluster
from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import Network, NetworkEdge, NetworkNode, Rule
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.bayesian_factor import calculate_BF_score
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.calculate_updated_weights import (
    compute_updated_weights_with_cuncurrency,
)
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.config import MAX_ITERATIONS
from STEP_07_Exhautive_Boolean_Modeling.services.normalize_gdc_exp_data import normalize_exp_data
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.calculate_likelyhoods import (
    compute_likelyhood_with_cuncurrency,
)
from STEP_07_Exhautive_Boolean_Modeling.services.create_sample_matrix import (
    create_sample_data_matrix,
)
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.posterior_probablities import (
    compute_posterior_probabilities_with_cuncurrency,
)
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.helper_fucns import (
    generate_rule_string,
    get_ordered_source_nodes_for_target,
    select_best_combination_index,
)
from enums import CancerTypeEnum
from file_paths_enum import SUPABASE_FOLDER_PATHS
from utilities import utils
from utilities.custom_exceptions import NotFoundException
from collections import defaultdict
import os



@ray.remote
def process_single_node(target_node: NetworkNode, network_nodes: List[NetworkNode], network_edges: List[NetworkEdge], normalized_sample_data: np.ndarray, sample_data_df: pd.DataFrame) -> dict:
    try:
        source_nodes, inhibatry_source_nodes = get_ordered_source_nodes_for_target(
            target_node, network_nodes, network_edges
        )

        if not source_nodes:
            raise Exception(f"No valid source nodes found for target node {target_node.name}")

        if len(source_nodes) == 1:
            rule = Rule(
                target_node_id=target_node.id,
                target_node_name=target_node.name,
                rule=source_nodes[0] if source_nodes[0] not in inhibatry_source_nodes else f"!{source_nodes[0]}",
                bf_score=0.0
            )
            return {"result": rule, "target_node": target_node.name}

        # get sample matrix for selected source nodes
        source_node_indices = [
            sample_data_df.columns.get_loc(col) for col in source_nodes
        ]
        
        # Check if indices list is empty
        if not source_node_indices:
            raise Exception(f"No valid indices found for source nodes of target node {target_node.name}")
            
        normalized_SN_sample_data = normalized_sample_data[:, source_node_indices]

        # Verify we have valid data before proceeding
        if normalized_SN_sample_data.size == 0:
            raise Exception(f"No valid sample data for source nodes of target node {target_node.name}")

        # target node column
        target_node_index = sample_data_df.columns.get_loc(target_node.name)
        normalized_TN_sample_data = normalized_sample_data[:, target_node_index]

        # Check if target node data is valid
        if normalized_TN_sample_data.size == 0:
            raise Exception(f"No valid sample data for target node {target_node.name}")

        # fix inhibatry source nodes in sample data matrix by flipping the columns with inhibatry source nodes with 1 - x
        if inhibatry_source_nodes:
            inhibatry_nodes_indices = [
                source_nodes.index(item) if item in source_nodes else -1
                for item in inhibatry_source_nodes
            ]
            # Filter out any -1 indices
            valid_inhibitory_indices = [idx for idx in inhibatry_nodes_indices if idx != -1]
            
            if valid_inhibitory_indices:  # Only proceed if there are valid indices
                normalized_SN_sample_data[:, valid_inhibitory_indices] = np.apply_along_axis(
                    lambda col: np.array([1 - x for x in col]),
                    axis=0,
                    arr=normalized_SN_sample_data[:, valid_inhibitory_indices],
                )

        # Vectorized EM
        total_source_nodes = len(source_nodes)
        total_combinations = 2 ** (total_source_nodes - 1)
        total_samples = normalized_sample_data.shape[0]

        # Initialize weights
        initial_weights = 1 / total_combinations
        weights = np.full(total_combinations, initial_weights, dtype="float64")

        # Define convergence criteria
        tol = 1e-5
        max_iter = 1000  # Adjust this value as needed

        # for iteration in range(max_iter):
        #     # Calculate likelihoods
        #     likelihood_values = compute_chunk_likelyhoods(0, total_combinations, 0, total_samples, normalized_SN_sample_data, normalized_TN_sample_data)['chunk_results']

        #     # Calculate posteriors
        #     posteriors = compute_chunk_posterior_probabilities(0, total_combinations, 0, total_samples, likelihood_values, weights, np.zeros(total_combinations, dtype="float64"))['chunk_results']

        #     # Calculate updated weights
        #     updated_weights = compute_chunk_updated_weights(0, total_combinations, posteriors, np.zeros(total_combinations, dtype="float64"), total_samples, weights)['chunk_results']

        #     '''
        #    # Vectorized EM: em_fit_ancv1 loop exactly (freeze, >0.6 stop, identical-posterior stop)
        #         total_source_nodes = len(source_nodes)
        #         total_combinations = 2 ** (total_source_nodes - 1)
        #         updated_weights, n_iter, selected_combination, _ = em_fit_ancv1(
        #             normalized_SN_sample_data, normalized_TN_sample_data
        #         )
        #         converged_combs_indices = np.array([selected_combination], dtype=int)
        #         bf_score = calculate_BF_score(total_combinations, converged_combs_indices, updated_weights)
        #     '''
        #     # Check for convergence
        #     if np.max(np.abs(updated_weights - weights)) < tol:
        #         break

        #     weights = updated_weights

        # # calculate the selected combination
        # selected_combination = np.argmax(updated_weights)
        # converged_combs_indices = np.array([selected_combination], dtype=int)


       # Vectorized EM: ancv1's loop exactly (freeze, >0.6 stop, identical-posterior stop)
        total_source_nodes = len(source_nodes)
        total_combinations = 2 ** (total_source_nodes - 1)

        # updated_weights, n_iter, selected_combination, _ = em_fit_ancv1(
        #     normalized_SN_sample_data, normalized_TN_sample_data
        # )
        # if ray.get_gpu_ids():                                   # Ray gave this task a GPU
        #     from em_gpu import em_fit_gpu as fit
        # else:
        #     from em_vectorized import em_fit_ancv1 as fit
        if ray.get_gpu_ids():
            from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.em_vectorized import em_fit_gpu as fit
        else:
            from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.em_vectorized import em_fit_ancv1 as fit
        updated_weights, n_iter, selected_combination, _ = fit(
            normalized_SN_sample_data, normalized_TN_sample_data
        )
        # updated_weights, n_iter, selected_combination, _ = fit(
        #     normalized_SN_sample_data, normalized_TN_sample_data
        # )
        converged_combs_indices = np.array([selected_combination], dtype=int)

        # Calculate the BA score for the selected combination
        bf_score = calculate_BF_score(total_combinations, converged_combs_indices, updated_weights)

        # Generate rule string using the helper function
        rule_string = generate_rule_string(selected_combination, source_nodes, inhibatry_source_nodes, total_source_nodes)
        #print(f"\nRule String: {rule_string}\n")
        # Create Rule object using standard Pydantic initialization
        rule = Rule(
            target_node_id=target_node.id,
            target_node_name=target_node.name,
            rule=rule_string,
            bf_score=float(bf_score[0])  # Ensure bf_score is a float
        )

        return {"result": rule, "target_node": target_node.name}

    except Exception as e:
        return {"error": str(e), "target_node": target_node.name}



@utils.log_execution_time
async def rules_with_EM_method(
    cancer_type: CancerTypeEnum, project_id: str, network_obj: Network
) -> Network:
    try:
  
        # Create sample matrix for given cancer type
        sample_data_df = await create_sample_data_matrix(
            extracted_files_path=SUPABASE_FOLDER_PATHS.GDC_DATA_FILES_EXTRACTED,
            cancer_type=cancer_type,
            project_id=project_id,
        )

        # Rules are learned from variance across samples; a single sample yields meaningless rules
        if sample_data_df.shape[0] < 2:
            raise NotFoundException(
                detail=(
                    f"Logical rules modeling requires at least 2 tumor samples; "
                    f"project '{project_id}' has {sample_data_df.shape[0]}."
                )
            )

        init_ray_cluster()

        sample_data_df = sample_data_df.sort_index(axis=0).sort_index(axis=1)
        normalized_sample_data = normalize_exp_data(sample_data_df.values)

        # Process in stable order without mutating network_obj.nodes
        nodes_to_process = sorted(
            network_obj.nodes,
            key=lambda x: (-len(x.source_node_ids or []), x.id),
        )

        # print("MATRIX", normalized_sample_data.shape, normalized_sample_data.dtype, "| DF", sample_data_df.shape)
        max_in_flight = 2 * int(ray.cluster_resources().get("CPU", 1))
        #create network nodes ref for ray
        network_nodes_ref = ray.put(network_obj.nodes)
        network_edges_ref = ray.put(network_obj.edges)
        # normalized_sample_data_ref = ray.put(normalized_sample_data)
        # sample_data_df_ref = ray.put(sample_data_df)

        normalized_sample_data_ref = ray.put(np.asarray(normalized_sample_data, dtype=np.float64))  # shared, no unpickling
        sample_data_df_ref = ray.put(sample_data_df.iloc[:0])   # column names only, zero rows
        
        GPU_MIN_K = 10 #int(os.environ.get("EM_GPU_MIN_K", "10"))
        n_gpu = ray.cluster_resources().get("GPU", 0)
        print(f"[EM] GPUs in Ray: {n_gpu} | genes with k >= {GPU_MIN_K} go to GPU")
        all_rules = []
        parallel_tasks = []
        total_source_nodes_in_processing = 0

        # Setup progress tracking
        pbar = tqdm(total=len(network_obj.nodes), dynamic_ncols=False, ncols=80, position=0)
        status_bar = tqdm(bar_format='{desc}', position=1, leave=True)
        
        # Initialize counters for tracking
        nodes_processed = 0
        nodes_failed = 0
        max_source_nodes = 0

        
        nodes_by_id = {n.id: n for n in network_obj.nodes}
        in_edges = defaultdict(list)
        for e in network_obj.edges:
            in_edges[e.target_node_id].append(e)

        for node in nodes_to_process:
                source_node_count = len(node.source_node_ids) if node.source_node_ids is not None else 0
                if source_node_count > max_source_nodes:
                    max_source_nodes = source_node_count

                # Update progress bar description
                pbar.set_description(f"Max source nodes: {max_source_nodes}")

                # Handle nodes with no source nodes
                if source_node_count == 0:
                    rule = Rule(
                        target_node_id=node.id,
                        target_node_name=node.name,
                        rule="Undefined",
                        bf_score=0.0
                    )
                    all_rules.append(rule)
                    nodes_processed += 1
                    pbar.update(1)
                    continue
                
                
                if source_node_count > 15:
                    rule = Rule(
                        target_node_id=node.id,
                        target_node_name=node.name,
                        rule="Too many source nodes",
                        bf_score=0.0
                    )
                    all_rules.append(rule)
                    nodes_processed += 1
                    pbar.update(1)
                    continue

                total_source_nodes_in_processing += source_node_count   
                
                # process_single_node(
                #     target_node=node,
                #     network_nodes=network_obj.nodes,
                #     network_edges=network_obj.edges,
                #     normalized_sample_data=normalized_sample_data,
                #     sample_data_df=sample_data_df
                # )
                
    
                
                # Process nodes with multiple source nodes in parallel
               # parallel_tasks.append(process_single_node.remote(
               #     target_node=node,
               #     network_nodes=network_nodes_ref,
               #     network_edges=network_edges_ref,
               #     normalized_sample_data=normalized_sample_data_ref,
               #     sample_data_df=sample_data_df_ref
               # ))

            

                sub_nodes = [nodes_by_id[i] for i in node.source_node_ids if i != node.id and i in nodes_by_id] + [node]
                
                if n_gpu > 0 and source_node_count >= GPU_MIN_K:
                    fn = process_single_node.options(num_gpus=0.25)   # large gene → reserves 1/4 of a GPU (+ 1 CPU)
                else:
                    fn = process_single_node                          # small gene → normal CPU task, as before

                parallel_tasks.append(fn.remote(
                    target_node=node,
                    network_nodes=sub_nodes,
                    network_edges=in_edges[node.id],
                    normalized_sample_data=normalized_sample_data_ref,
                    sample_data_df=sample_data_df_ref,
                ))
                #my prev running 
                # parallel_tasks.append(process_single_node.remote(
                #     target_node=node,
                #     network_nodes=sub_nodes,
                #     network_edges=in_edges[node.id],
                #     normalized_sample_data=normalized_sample_data_ref,
                #     sample_data_df=sample_data_df_ref,
                # ))

                # Process results when we have accumulated enough tasks
                if len(parallel_tasks) >= max_in_flight:
                    while len(parallel_tasks) >= max_in_flight:
                        done, parallel_tasks = ray.wait(parallel_tasks, num_returns=1)
                        result = ray.get(done[0])
                        
                        if "error" in result:
                            tqdm.write(f"Error processing {result['target_node']}: {result['error']}")
                            nodes_failed += 1
                        else:
                            all_rules.append(result["result"])
                            nodes_processed += 1
                            
                        # Update status bar
                        status = f"Processed: {nodes_processed} | Failed: {nodes_failed} | Total: {len(network_obj.nodes)} | Time: {pbar.format_interval(pbar.last_print_t - pbar.start_t)}"
                        status_bar.set_description_str(status)
                        pbar.update(1)
                        
                        # Reduce the source node counter when a task completes
                        # This is an approximation since we don't know exactly which node completed
                        total_source_nodes_in_processing = max(0, total_source_nodes_in_processing - 10)
            

        # Process any remaining tasks
        while parallel_tasks:
            done, parallel_tasks = ray.wait(parallel_tasks, num_returns=1)
            result = ray.get(done[0])
            
            if "error" in result:
                tqdm.write(f"Error processing {result['target_node']}: {result['error']}")
                nodes_failed += 1
            else:
                all_rules.append(result["result"])
                nodes_processed += 1
                
            # Update status bar
            status = f"Processed: {nodes_processed} | Failed: {nodes_failed} | Total: {len(network_obj.nodes)} | Time: {pbar.format_interval(pbar.last_print_t - pbar.start_t)}"
            status_bar.set_description_str(status)
            pbar.update(1)

        # Close progress bars
        pbar.close()
        status_bar.close()

        if len(all_rules) == 0:
            raise NotFoundException(
                detail="No rules were generated using the EM method"
            )

        all_rules.sort(key=lambda r: r.target_node_id)

        # Update node's rule_string in network_obj  
        for node in network_obj.nodes:
            node.rule_string = next((rule.rule for rule in all_rules if rule.target_node_id == node.id), None)

        # Add rules to network object
        network_obj.rules = all_rules

        return network_obj
       
    except NotFoundException as not_found_exception:
        raise not_found_exception
        
    except Exception as e:
        print(f"Error in exhaustive boolean modeling: {str(e)}\n{traceback.format_exc()}")
        raise Exception(f"Error in exhaustive boolean modeling: {str(e)}\n{traceback.format_exc()}")




