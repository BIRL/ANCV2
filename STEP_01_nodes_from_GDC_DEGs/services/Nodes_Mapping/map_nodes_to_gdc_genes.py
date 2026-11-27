import time
import sys
import os
import ray
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
from fastapi import HTTPException
from Ray_Cluster.ray_helper_functions import close_ray_cluster, init_ray_cluster
from database.models.gene_model import GeneRead
from database.db_context import DatabaseContext
from utilities.custom_exceptions import NotFoundException
import asyncio

from utilities.pipeline_telemetry import (
    log_progress,
    pipeline_active,
    substep_timer,
)


def _gene_mapping_max_workers() -> int:
    return max(1, int(os.getenv("GENE_MAPPING_MAX_WORKERS", "8")))


def _gene_mapping_chunk_size(genes_count: int) -> int:
    if genes_count <= 0:
        return 1
    if genes_count < 1000:
        return genes_count
    max_workers = _gene_mapping_max_workers()
    return max(1, (genes_count + max_workers - 1) // max_workers)


@dataclass
class GeneMappingIndexes:
    by_name: Dict[str, dict]
    by_uniprot: Dict[str, dict]
    by_alt_name: Dict[str, List[dict]]
    protein_by_name: Dict[str, dict]
    protein_by_uniprot: Dict[str, dict]
    protein_by_secondary: Dict[str, dict]
    protein_by_alt: Dict[str, List[dict]]
    genes_by_protein_id: Dict[int, List[dict]]


def _build_gene_mapping_indexes(
    list_of_db_genes_dict: List[dict],
    list_of_db_protien_dict: List[dict],
    list_of_gene_protein_ids_dict: List[dict],
) -> GeneMappingIndexes:
    genes_by_id = {g["id"]: g for g in list_of_db_genes_dict}

    by_name: Dict[str, dict] = {}
    by_uniprot: Dict[str, dict] = {}
    by_alt_name: Dict[str, List[dict]] = {}
    for gene in list_of_db_genes_dict:
        if gene.get("name"):
            by_name[gene["name"]] = gene
        if gene.get("uniprot_name"):
            by_uniprot[gene["uniprot_name"]] = gene
        for alt in gene.get("alternative_names") or []:
            by_alt_name.setdefault(alt, []).append(gene)

    protein_by_name: Dict[str, dict] = {}
    protein_by_uniprot: Dict[str, dict] = {}
    protein_by_secondary: Dict[str, dict] = {}
    protein_by_alt: Dict[str, List[dict]] = {}
    for protein in list_of_db_protien_dict:
        if protein.get("name"):
            protein_by_name[protein["name"]] = protein
        primary = protein.get("uniprot_primary_id")
        if isinstance(primary, str) and primary:
            protein_by_uniprot[primary] = protein
        elif isinstance(primary, list):
            for value in primary:
                protein_by_uniprot[value] = protein
        for sec in protein.get("uniprot_secondary_ids") or []:
            protein_by_secondary[sec] = protein
        for alt in protein.get("alternate_names") or []:
            protein_by_alt.setdefault(alt, []).append(protein)

    genes_by_protein_id: Dict[int, List[dict]] = {}
    for link in list_of_gene_protein_ids_dict:
        gene = genes_by_id.get(link["gene_id"])
        if gene:
            genes_by_protein_id.setdefault(link["protein_id"], []).append(gene)

    return GeneMappingIndexes(
        by_name=by_name,
        by_uniprot=by_uniprot,
        by_alt_name=by_alt_name,
        protein_by_name=protein_by_name,
        protein_by_uniprot=protein_by_uniprot,
        protein_by_secondary=protein_by_secondary,
        protein_by_alt=protein_by_alt,
        genes_by_protein_id=genes_by_protein_id,
    )


def _search_in_genes_indexed(gene: str, indexes: GeneMappingIndexes) -> Tuple[Optional[dict], str]:
    gene_match = indexes.by_name.get(gene)
    if gene_match:
        return gene_match, f"{gene} mapped to {gene_match['name']}"

    gene_match = indexes.by_uniprot.get(gene)
    if gene_match:
        return gene_match, f"{gene} mapped to uniprot name of {gene_match['name']}"

    alt_matches = indexes.by_alt_name.get(gene)
    if alt_matches:
        match = alt_matches[0]
        return match, f"{gene} mapped to alternative name of {match['name']}"

    return None, "No gene found"


def _search_in_proteins_indexed(gene: str, indexes: GeneMappingIndexes) -> List[Tuple[dict, str]]:
    search_protein = (
        indexes.protein_by_name.get(gene)
        or indexes.protein_by_uniprot.get(gene)
        or indexes.protein_by_secondary.get(gene)
    )
    if not search_protein:
        alt_proteins = indexes.protein_by_alt.get(gene)
        if alt_proteins:
            search_protein = alt_proteins[0]

    if not search_protein:
        return []

    linked_genes = indexes.genes_by_protein_id.get(search_protein["id"], [])
    return [
        (g, f"{gene} mapped through protein {search_protein['name']}")
        for g in linked_genes
    ]


def _map_gene_list_chunk(gene_list: List[str], indexes: GeneMappingIndexes) -> dict:
    mapped_genes: List[dict] = []
    searched_genes_info: List[dict] = []

    for gene in gene_list:
        gene_found = False
        gene_match, comment = _search_in_genes_indexed(gene, indexes)
        if gene_match:
            mapped_genes.append(gene_match)
            searched_genes_info.append({"gene": gene, "comment": comment})
            gene_found = True
            continue

        protein_matches = _search_in_proteins_indexed(gene, indexes)
        if protein_matches:
            for match, protein_comment in protein_matches:
                mapped_genes.append(match)
                searched_genes_info.append({"gene": gene, "comment": protein_comment})
                gene_found = True

        if not gene_found:
            searched_genes_info.append({"gene": gene, "comment": "no gene mapped"})

    return {"result": mapped_genes, "searched_genes_info": searched_genes_info}


def _indexes_to_serializable(indexes: GeneMappingIndexes) -> Dict[str, Any]:
    return {
        "by_name": indexes.by_name,
        "by_uniprot": indexes.by_uniprot,
        "by_alt_name": indexes.by_alt_name,
        "protein_by_name": indexes.protein_by_name,
        "protein_by_uniprot": indexes.protein_by_uniprot,
        "protein_by_secondary": indexes.protein_by_secondary,
        "protein_by_alt": indexes.protein_by_alt,
        "genes_by_protein_id": indexes.genes_by_protein_id,
    }


def _indexes_from_serializable(data: Dict[str, Any]) -> GeneMappingIndexes:
    return GeneMappingIndexes(**data)


def _build_mapping_result_dataframes(
    genes_file_df: pd.DataFrame,
    list_of_mapped_genes: List[GeneRead],
    all_searched_genes_info: List[dict],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    mapped_nodes_df = (
        pd.DataFrame(
            [
                {
                    "Node_ID": gene.id,
                    "Node_Name": gene.name,
                    "UniProt_Name": gene.uniprot_name,
                    "Ensemble_ID": gene.ensemble_id,
                    "Alternative_Names": gene.alternative_names,
                }
                for gene in list_of_mapped_genes
            ]
        )
        if list_of_mapped_genes
        else pd.DataFrame(
            columns=["Node_ID", "Node_Name", "UniProt_Name", "Ensemble_ID", "Alternative_Names"]
        )
    )

    if mapped_nodes_df.empty:
        raise NotFoundException(detail="No nodes mapped to GDC genes")

    mapping_status_df = pd.DataFrame(
        [
            {
                "Node_List": info["gene"],
                "Details_of_Mapping": info["comment"],
                "Status": "Not Mapped" if "no gene mapped" in info["comment"] else "Mapped",
            }
            for info in all_searched_genes_info
        ]
    )
    mapping_status_df = mapping_status_df[["Node_List", "Status", "Details_of_Mapping"]]

    total_input_genes = len(genes_file_df)
    mapped_genes = len(
        [info for info in all_searched_genes_info if "no gene mapped" not in info["comment"]]
    )
    statistics_df = pd.DataFrame(
        [
            {
                "Total_Input_Nodes": total_input_genes,
                "Successfully_Mapped_Nodes": mapped_genes,
                "Unmapped_Nodes": total_input_genes - mapped_genes,
                "Search_Status": "Completed",
            }
        ]
    )

    return mapped_nodes_df, mapping_status_df, statistics_df


def map_genes_to_gdc_genes(genes_file_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Maps genes from DataFrame to GDC genes and returns three DataFrames:
    - mapped_nodes_df: Contains mapped gene information
    - mapping_status_df: Contains mapping status for each input gene
    - statistics_df: Contains overall mapping statistics
    """
    try:
        @ray.remote
        def gene_mapping_remote(
            chunk_start: int,
            chunk_end: int,
            gene_list: List[str],
            indexes_data: Dict[str, Any],
        ) -> dict:
            try:
                indexes = _indexes_from_serializable(indexes_data)
                sub_list = gene_list[chunk_start:chunk_end]
                return _map_gene_list_chunk(sub_list, indexes)
            except Exception as e:
                return {"error": str(e)}

        init_ray_cluster()

        genes_list = genes_file_df["Node List"].tolist()
        gene_list_ref = ray.put(genes_list)

        db = DatabaseContext()
        list_of_db_genes_dict = [gene.model_dump() for gene in db.gene.list_genes()]
        list_of_db_protien_dict = [protein.model_dump() for protein in db.protein.list_proteins()]
        list_of_gene_protein_ids_dict = [
            gp.model_dump() for gp in db.gene_protein.list_relationships()
        ]
        indexes = _build_gene_mapping_indexes(
            list_of_db_genes_dict, list_of_db_protien_dict, list_of_gene_protein_ids_dict
        )
        indexes_ref = ray.put(_indexes_to_serializable(indexes))

        chunk_size = _gene_mapping_chunk_size(len(genes_list))
        parallel_task = []
        for i in range(0, len(genes_list), chunk_size):
            parallel_task.append(
                gene_mapping_remote.remote(i, min(i + chunk_size, len(genes_list)), gene_list_ref, indexes_ref)
            )

        list_of_mapped_genes: List[GeneRead] = []
        all_searched_genes_info = []
        while parallel_task:
            done, parallel_task = ray.wait(parallel_task, num_returns=1)
            result = ray.get(done[0])
            if result.get("result"):
                for gene_dict in result["result"]:
                    list_of_mapped_genes.append(GeneRead(**gene_dict))
                all_searched_genes_info.extend(result["searched_genes_info"])
            elif "error" in result:
                print(f"Warning: Unexpected data type in results: {result['error']}")

        close_ray_cluster()

        return _build_mapping_result_dataframes(
            genes_file_df, list_of_mapped_genes, all_searched_genes_info
        )

    except NotFoundException as not_found_exception:
        raise not_found_exception

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error mapping genes: {str(e)}",
        )

async def map_genes_to_gdc_genes_async(genes_file_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Async variant of mapping genes to GDC genes using asyncio for parallel chunk processing.
    Mirrors the behavior of the Ray-based function without requiring a Ray cluster.
    """
    try:
        genes_list = genes_file_df["Node List"].tolist()

        with substep_timer(label="Loading gene and protein databases"):
            db = DatabaseContext()
            list_of_db_genes_dict = [gene.model_dump() for gene in db.gene.list_genes()]
            list_of_db_protien_dict = [protein.model_dump() for protein in db.protein.list_proteins()]
            list_of_gene_protein_ids_dict = [
                gp.model_dump() for gp in db.gene_protein.list_relationships()
            ]
            indexes = _build_gene_mapping_indexes(
                list_of_db_genes_dict, list_of_db_protien_dict, list_of_gene_protein_ids_dict
            )

        chunk_size = _gene_mapping_chunk_size(len(genes_list))
        thread_tasks = min(
            _gene_mapping_max_workers(),
            max(1, (len(genes_list) + chunk_size - 1) // chunk_size),
        )

        def _map_chunk(chunk_start: int, chunk_end: int) -> dict:
            return _map_gene_list_chunk(genes_list[chunk_start:chunk_end], indexes)

        tasks = []
        with substep_timer("thread_pool_search"):
            for i in range(0, len(genes_list), chunk_size):
                tasks.append(asyncio.to_thread(_map_chunk, i, min(i + chunk_size, len(genes_list))))

            results: List[dict] = []
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=False)

        list_of_mapped_genes: List[GeneRead] = []
        all_searched_genes_info = []
        for result in results:
            if result.get("result") is not None:
                for gene_dict in result["result"]:
                    list_of_mapped_genes.append(GeneRead(**gene_dict))
                all_searched_genes_info.extend(result["searched_genes_info"])

        with substep_timer("build_mapping_tables"):
            mapped_nodes_df, mapping_status_df, statistics_df = _build_mapping_result_dataframes(
                genes_file_df, list_of_mapped_genes, all_searched_genes_info
            )

        if pipeline_active():
            log_progress(
                "Mapping Genes",
                f"Mapping complete | {len(genes_file_df)} input | {len(mapped_nodes_df)} mapped | {thread_tasks} parallel tasks",
                step_id="10a_node_mapping",
            )

        return mapped_nodes_df, mapping_status_df, statistics_df

    except NotFoundException as not_found_exception:
        raise not_found_exception
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error mapping genes (async): {str(e)}",
        )
