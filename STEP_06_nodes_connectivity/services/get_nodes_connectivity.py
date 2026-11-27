import os
import time
from STEP_06_nodes_connectivity.services.utils import validate_and_convert_mapped_nodes_objs
from database.db_context import DatabaseContext
from database.models.gene_model import GeneRead
import pandas as pd
from fastapi import HTTPException
from typing import List, Tuple

from STEP_01_nodes_from_GDC_DEGs.services.Nodes_Mapping.map_nodes_to_gdc_genes import map_genes_to_gdc_genes
from utilities.custom_exceptions import NotFoundException

from utilities.pipeline_telemetry import (
    log_progress,
    pipeline_active,
    substep_timer,
)

_CONNECTIVITY_LABEL = "Searching Edge Connectivity"


def _pairs_not_found_count(edges_found_df: pd.DataFrame, num_nodes: int) -> int:
    """
    Directed pair count with no edge, matching the legacy N×N scan semantics
    (includes self-pairs; a pair with any edge is not counted as not-found).
    """
    total_directed_pairs = num_nodes * num_nodes
    if edges_found_df.empty:
        return total_directed_pairs
    unique_pairs_with_edge = edges_found_df[
        ["Source_Node_Id", "Target_Node_Id"]
    ].drop_duplicates().shape[0]
    return total_directed_pairs - unique_pairs_with_edge


def get_nodes_connectivity(mapped_nodes_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Return edges between mapped nodes (both endpoints in the input set).

    Filters the global edge table to the induced subgraph — O(edges), not O(N²).
    """
    try:
        with substep_timer("validate_input"):
            if mapped_nodes_df.empty:
                raise HTTPException(
                    status_code=400,
                    detail="Empty DataFrame provided",
                )
            list_of_genes_obj = validate_and_convert_mapped_nodes_objs(mapped_nodes_df)
            if not list_of_genes_obj:
                raise HTTPException(
                    status_code=400,
                    detail="No valid mapped nodes found in the DataFrame.",
                )

        node_ids = {gene.id for gene in list_of_genes_obj}
        num_nodes = len(node_ids)

        max_nodes = os.getenv("MAX_CONNECTIVITY_NODES", "").strip()
        if max_nodes:
            limit = int(max_nodes)
            if num_nodes > limit:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Too many mapped nodes for edge connectivity ({num_nodes} > {limit}). "
                        "Reduce the node set or increase MAX_CONNECTIVITY_NODES."
                    ),
                )

        start_time = time.time()

        with substep_timer("load_subgraph_edges"):
            db = DatabaseContext()
            subgraph_edges = db.mapped_edges.list_edges_for_node_ids(node_ids)

        edges_found_list = [edge.model_dump_to_camel_case() for edge in subgraph_edges]
        edges_found_df = pd.DataFrame(edges_found_list)

        if edges_found_df.empty:
            raise NotFoundException(
                detail="No edges found between the provided nodes",
            )

        edges_found_df = edges_found_df.drop(columns=["Created_At"])
        edges_found_df = edges_found_df.drop_duplicates(
            subset=[
                "Id",
                "Source_Node_Id",
                "Target_Node_Id",
                "Source_Node",
                "Target_Node",
                "Interaction_Type",
            ],
        )

        pairs_not_found = _pairs_not_found_count(edges_found_df, num_nodes)
        elapsed_time = time.time() - start_time

        if pipeline_active():
            log_progress(
                _CONNECTIVITY_LABEL,
                f"Edge search complete | {num_nodes} nodes | "
                f"{len(edges_found_df)} edges | {pairs_not_found} pairs not found | "
                f"{elapsed_time:.1f}s",
                step_id="10b_edge_connectivity",
            )

        summary_df, statistics_df = generate_node_statistics(
            edges_found_df, pairs_not_found, list_of_genes_obj
        )

        return edges_found_df, summary_df, statistics_df

    except NotFoundException as not_found_exception:
        raise not_found_exception
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting node connectivity: {str(e)}",
        )


def generate_node_statistics(
    edges_found: pd.DataFrame,
    pairs_not_found_count: int,
    list_of_genes_obj: List[GeneRead],
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    try:
        if edges_found.empty:
            return (
                pd.DataFrame(
                    columns=["Node_Name", "Incoming_Edges", "Outgoing_Edges", "Total_Edges"]
                ),
                pd.DataFrame(
                    [
                        {
                            "Total_Nodes": len(list_of_genes_obj),
                            "Total_Pairs_Found": 0,
                            "Total_Pairs_Not_Found": pairs_not_found_count,
                        }
                    ]
                ),
            )

        all_nodes = pd.concat(
            [edges_found["Source_Node"], edges_found["Target_Node"]]
        ).unique()

        summary_data = []
        for node in all_nodes:
            incoming_edges = edges_found[edges_found["Target_Node"] == node].shape[0]
            outgoing_edges = edges_found[edges_found["Source_Node"] == node].shape[0]
            summary_data.append(
                {
                    "Node_Name": node,
                    "Incoming_Edges": incoming_edges,
                    "Outgoing_Edges": outgoing_edges,
                    "Total_Edges": incoming_edges + outgoing_edges,
                }
            )

        summary_df = pd.DataFrame(summary_data)
        summary_df = summary_df.sort_values("Total_Edges", ascending=False)

        statistics_df = pd.DataFrame(
            [
                {
                    "Total_Nodes": len(list_of_genes_obj),
                    "Total_Pairs_Found": len(edges_found),
                    "Total_Pairs_Not_Found": pairs_not_found_count,
                }
            ]
        )

        return summary_df, statistics_df

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating node statistics: {str(e)}",
        )


def _mapped_genes_to_dataframe(list_of_genes_obj: List[GeneRead]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Node_ID": [g.id for g in list_of_genes_obj],
            "Node_Name": [g.name for g in list_of_genes_obj],
            "UniProt_Name": [g.uniprot_name for g in list_of_genes_obj],
            "Ensemble_ID": [g.ensemble_id for g in list_of_genes_obj],
            "Alternative_Names": [g.alternative_names for g in list_of_genes_obj],
        }
    )


def process_gene_list_for_nodes_connectivity(genes_df: pd.DataFrame) -> pd.DataFrame:
    try:
        if "Node List" not in genes_df.columns:
            raise ValueError("Input DataFrame must contain a 'Node List' column")

        mapped_nodes_df, mapping_status_df, statistics_df = map_genes_to_gdc_genes(genes_df)

        if mapped_nodes_df.empty:
            if not pipeline_active():
                print("Warning: No genes could be mapped to GDC genes")
            return pd.DataFrame()

        if not pipeline_active():
            total_genes = len(genes_df)
            mapped_genes = len(mapped_nodes_df)
            print(f"\nGene Mapping Statistics:")
            print(f"Total input genes: {total_genes}")
            print(f"Successfully mapped: {mapped_genes}")
            print(f"Mapping rate: {(mapped_genes / total_genes) * 100:.2f}%\n")

        edges_found_df, summary_df, statistics_df = get_nodes_connectivity(mapped_nodes_df)
        return edges_found_df

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing gene list: {str(e)}",
        )
