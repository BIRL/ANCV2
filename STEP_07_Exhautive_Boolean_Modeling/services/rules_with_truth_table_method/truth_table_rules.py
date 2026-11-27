import traceback
from typing import List
from fastapi import HTTPException
import pandas as pd
import ray
from sympy import And, Not, Or, Symbol, simplify_logic
from sympy.logic.boolalg import BooleanFalse, BooleanTrue
from tqdm import tqdm
from Ray_Cluster.ray_helper_functions import init_ray_cluster
from STEP_01_nodes_from_GDC_DEGs.services.enums import GDC_SampleTypes
from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import Network as NetworkObject, NetworkNode, Rule

from enums import CancerTypeEnum
from file_paths_enum import SUPABASE_FOLDER_PATHS
from STEP_07_Exhautive_Boolean_Modeling.services.create_sample_matrix import create_sample_data_matrix
from STEP_07_Exhautive_Boolean_Modeling.services.normalize_gdc_exp_data import normalize_sample_data
from utilities import utils
from utilities.custom_exceptions import NotFoundException
from utilities.pipeline_telemetry import (
    log_progress,
    log_progress_throttled,
    pipeline_active,
    set_tqdm_active,
    substep_timer,
)
import os

_TRUTH_TABLE_CHECKPOINT_INTERVAL = 25

_FLOAT_ROUND_DECIMALS = 12


def _binarize_above_median_deterministic(s: pd.Series) -> pd.Series:
    """
    High = strictly above median on rounded values; values equal to the rounded median
    split 0/1 by sorted sample index (stable across runs).
    """
    x = pd.to_numeric(s, errors="raise").astype(float).round(_FLOAT_ROUND_DECIMALS)
    med = float(x.median())
    out = pd.Series(0, index=x.index, dtype=int)
    gt = x > med
    lt = x < med
    eq = x == med
    out[gt] = 1
    out[lt] = 0
    if eq.any():
        tied = x[eq].index
        sorted_ix = sorted(tied, key=lambda i: (type(i).__name__, str(i)))
        n = len(sorted_ix)
        for k, idx in enumerate(sorted_ix):
            out.loc[idx] = 1 if (k * 2) >= n else 0
    return out


def _simplified_is_boolean_constant(expr: object) -> bool:
    """True if SymPy reduced the formula to a bare true/false constant."""
    if expr is True or expr is False:
        return True
    return isinstance(expr, (BooleanTrue, BooleanFalse))


def generate_rule_for_node(t_node: NetworkNode, source_nodes: List[str], normalized_exp_data: pd.DataFrame) -> Rule:
    """Process a single node to generate its boolean rule using Choe's method."""
    try:
       
        #get normalized expression data for source nodes
        s_nodes_normalized_exp = normalized_exp_data[source_nodes]

        #get the target node column from the normalized_sample_data
        t_node_normalized_exp = normalized_exp_data[t_node.name]

        
        #commented out due to double effect, as discussed in the meeting on 17th March 2025
        #Add the effect of inhibitory nodes
        #1-value of inhibitory nodes in normalized_sample_data
        # for inhibitory_node in inhibitory_nodes:
        #     s_nodes_normalized_exp.loc[:, inhibitory_node] = 1 - normalized_exp_data[inhibitory_node]


        # Binarize with stable median tie-break (sorted sample index) and fixed float rounding
        s_node_binarized = pd.DataFrame(
            {col: _binarize_above_median_deterministic(s_nodes_normalized_exp[col]) for col in s_nodes_normalized_exp.columns}
        )

        t_node_binarized = _binarize_above_median_deterministic(t_node_normalized_exp)

        clause_exprs = []
        for row_index in range(normalized_exp_data.shape[0]):
            if t_node_binarized.iloc[row_index] != 0:
                row_terms = []
                for s_node in source_nodes:
                    try:
                        value = s_node_binarized.loc[s_node_binarized.index[row_index], s_node]

                        node_symbol = Symbol(s_node)
                        if value == 0:
                            row_terms.append(Not(node_symbol))
                        if value == 1:
                            row_terms.append(node_symbol)

                    except Exception as e:
                        print(f"Error accessing value for row {row_index} and node {s_node}: {str(e)}")

                if row_terms:
                    clause_exprs.append(And(*row_terms))

        if not clause_exprs:
            boolean_exp_sym = ""
        else:
            raw = clause_exprs[0] if len(clause_exprs) == 1 else Or(*clause_exprs)
            max_clauses = int(os.getenv("MAX_TRUTH_TABLE_CLAUSES", "500"))
            if len(clause_exprs) > max_clauses:
                boolean_exp_sym = raw
            else:
                simplified = simplify_logic(raw, form="dnf")
                boolean_exp_sym = raw if _simplified_is_boolean_constant(simplified) else simplified

        if boolean_exp_sym == "":
            boolean_exp = ""
        else:
            boolean_exp = str(boolean_exp_sym).replace('~', '!')
            boolean_exp = boolean_exp.replace('&', '&&')
            boolean_exp = boolean_exp.replace('|', '||')

        return Rule(
            target_node_id=t_node.id,
            target_node_name=t_node.name,
            rule=boolean_exp,
            bf_score=0.0
        )
    except Exception as e:
        raise Exception(f"Error processing node {t_node.name}: {str(e)}")
    
@ray.remote
def generate_rules_for_nodes(start_idx: int, end_idx: int, network_obj: NetworkObject, normalized_exp_data: pd.DataFrame) -> List[Rule]:
    """Process a chunk of nodes in parallel."""
    try:
        chunk_rules = []
        
        for t_node in network_obj.nodes[start_idx:end_idx]:
            try:
                #get source nodes
                source_nodes = network_obj.get_source_node_names(t_node.id)


                #if there are no source nodes, add an undefined rule
                if len(source_nodes) == 0:
                    chunk_rules.append(Rule(
                        target_node_id=t_node.id,
                        target_node_name=t_node.name,
                        rule="Undefined",
                        bf_score=0.0
                    ))
                    continue

                # #if there is only one source node, add a simple rule
                # if len(source_nodes) == 1:
                #     expression = f"!{source_nodes[0]}" if source_nodes[0] in inhibitory_nodes else f"{source_nodes[0]}"
                #     chunk_rules.append(Rule(
                #         target_node_id=t_node.id,
                #         target_node_name=t_node.name,
                #         rule=expression,
                #         bf_score=0.0
                #     ))
                #     continue
                #process the node
                rule = generate_rule_for_node(t_node, source_nodes, normalized_exp_data)
                chunk_rules.append(rule)
            except Exception as node_error:
                error_message = f"Error processing node {t_node.name}: {str(node_error)}"
                return {"error": error_message, "target_node": t_node.name}
            
        return chunk_rules
    except Exception as e:
        error_message = f"Error processing node chunk {start_idx} to {end_idx}: {str(e)}"
        return {"error": error_message, "target_node": "chunk_error"}

async def rules_with_truth_tables(network_obj: NetworkObject, cancer_type: CancerTypeEnum, project_id: str) -> NetworkObject:
    """
    Rules with Truth Table Method
    """
    try:
        # Create sample matrix for given cancer type
        exp_data_df = await create_sample_data_matrix(
            extracted_files_path=SUPABASE_FOLDER_PATHS.GDC_DATA_FILES_EXTRACTED,
            cancer_type=cancer_type,
            project_id=project_id,
        )

        # Rules are learned from variance across samples; a single sample yields empty rules
        if exp_data_df.shape[0] < 2:
            raise NotFoundException(
                detail=(
                    f"Logical rules modeling requires at least 2 tumor samples; "
                    f"project '{project_id}' has {exp_data_df.shape[0]}."
                )
            )

        # Normalize the sample data
        normalized_exp_data = normalize_sample_data(exp_data_df)
        normalized_exp_data = normalized_exp_data.sort_index(axis=0).sort_index(axis=1)
        del exp_data_df

        init_ray_cluster()
        ray_address = os.environ.get("RAY_CLUSTER_ADDRESS", "local")
        _BOOLEAN_LABEL = "Boolean Modeling (Truth Table)"
        log_progress(
            _BOOLEAN_LABEL,
            f"Ray initialized ({ray_address}) | {len(network_obj.nodes)} nodes | "
            f"{normalized_exp_data.shape[0]} samples | {normalized_exp_data.shape[1]} genes",
            step_id="11_boolean_truth_table",
        )

        normalized_exp_data_ref = ray.put(normalized_exp_data)
        network_obj_ref = ray.put(network_obj)
        del normalized_exp_data

        chunks_size = 1 if len(network_obj.nodes) < 500 else len(network_obj.nodes) // 500
        parallel_tasks = []
        all_rules: List[Rule] = []
        nodes_processed = 0
        nodes_failed = 0

        with substep_timer("ray_rules"):
            for i in range(0, len(network_obj.nodes), chunks_size):
                chunk_start = i
                chunk_end = min(i + chunks_size, len(network_obj.nodes))
                parallel_tasks.append(
                    generate_rules_for_nodes.remote(
                        chunk_start, chunk_end, network_obj_ref, normalized_exp_data_ref
                    )
                )

            chunks_completed = 0
            total_chunks = len(parallel_tasks)
            use_tqdm = pipeline_active()
            pbar = None
            status_bar = None
            if use_tqdm:
                set_tqdm_active(True)
                pbar = tqdm(total=total_chunks, dynamic_ncols=False, ncols=80, position=0)
                status_bar = tqdm(bar_format='{desc}', position=1, leave=True)
            elif not pipeline_active():
                print(
                    f"[Generating rules in parallel | Total Nodes: {len(network_obj.nodes)} | "
                    f"Total Chunks: {total_chunks}] | Chunk Size: {chunks_size}"
                )

            try:
                while parallel_tasks:
                    done, parallel_tasks = ray.wait(parallel_tasks, num_returns=1)
                    completed_task = done[0]

                    chunk_rules = ray.get(completed_task)
                    if "error" in chunk_rules:
                        nodes_failed += 1
                        if pipeline_active():
                            log_progress(
                                _BOOLEAN_LABEL,
                                f"Chunk error: {chunk_rules['error']}",
                                step_id="11_boolean_truth_table",
                            )
                        else:
                            print(chunk_rules['error'])
                    else:
                        nodes_processed += len(chunk_rules)
                        all_rules.extend(chunk_rules)

                    chunks_completed += 1
                    if pipeline_active():
                        log_progress_throttled(
                            "truth_table_rules",
                            _BOOLEAN_LABEL,
                            f"{chunks_completed}/{total_chunks} chunks | {nodes_processed} rules | {nodes_failed} failed",
                            chunks_completed,
                            total_chunks,
                            step_id="11_boolean_truth_table",
                        )

                    if pbar is not None:
                        status = (
                            f"Rules Processed: {nodes_processed}/{len(network_obj.nodes)} | "
                            f"Chunks Failed: {nodes_failed} | "
                            f"Time: {pbar.format_interval(pbar.last_print_t - pbar.start_t)}"
                        )
                        status_bar.set_description_str(status)
                        pbar.update(1)
            finally:
                if pbar is not None:
                    pbar.close()
                if status_bar is not None:
                    status_bar.close()
                if use_tqdm:
                    set_tqdm_active(False)

        all_rules.sort(key=lambda r: r.target_node_id)

        if len(all_rules) == 0:
            raise NotFoundException(
                detail="No rules were generated using the truth table method"
            )

        with substep_timer("attach_rules"):
            network_obj.rules = all_rules
            for node in network_obj.nodes:
                node.rule_string = next(
                    (rule.rule for rule in all_rules if rule.target_node_id == node.id), None
                )

        return network_obj

    except NotFoundException as not_found_exception:
        raise not_found_exception
    
    except Exception as e:
        #print the error traceback line by line
        for line in traceback.format_exc().split("\n"):
            print(line)
        raise e