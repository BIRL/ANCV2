import asyncio
import datetime
import os
import tempfile
import traceback
from typing import Dict, Optional, List, Tuple

import pandas as pd
import zipfile
from fastapi.responses import Response
import json
import urllib.parse
import numpy as np

import ray
import urllib3

# Import services from other steps
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.GDC_DEGs_nodes_extraction import generate_processed_DEGs_result_df
from STEP_01_nodes_from_GDC_DEGs.services.Mutational_Frequency.Get_frequently_mutated_nodes import acquire_frequently_mutated_nodes
from STEP_01_nodes_from_GDC_DEGs.services.Nodes_Mapping.map_nodes_to_gdc_genes import map_genes_to_gdc_genes, map_genes_to_gdc_genes_async
from STEP_01_nodes_from_GDC_DEGs.services.enums import GDC_SampleTypes
from STEP_02_nodes_from_therapeutics.schemas.therapeutics_nodes_ext_req_schema import FDATherapyWithRelatedDrugs
from STEP_02_nodes_from_therapeutics.services.Approved_drugs_and_Clinical_trials.therapeutically_targetable_nodes_extraction import process_fda_approved_drugs_request, process_clinical_trials_drug_request
from STEP_02_nodes_from_therapeutics.services.Repair_Pathways.get_repair_pathway_nodes import process_repair_pathways
from STEP_03_nodes_from_cell_lines.services.Cell_lines_nodes_extraction import get_cell_line_nodes
from STEP_04_nodes_from_TSG_ONG_Panels.services.get_cancer_specific_TSG_ONG import process_tsg_ong_driver_genes
from STEP_04_nodes_from_TSG_ONG_Panels.services.get_cancer_specific_panels import get_cancer_specific_panels
from STEP_05_nodes_enrichment.services.enums import Enrichment_Library_Types_Enum, EnrichrFiles, MSigDBFiles
from STEP_05_nodes_enrichment.services.get_enriched_nodes_set import run_ora_analysis
from STEP_07_Exhautive_Boolean_Modeling.enums import BooleanModelingMethodEnum
from STEP_07_Exhautive_Boolean_Modeling.schemas.network_models import Metrics
from STEP_07_Exhautive_Boolean_Modeling.services.generate_network.netowrk_obj_generator import get_network_object
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.em_boolean_modeling import rules_with_EM_method
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_truth_table_method.truth_table_rules import rules_with_truth_tables
from STEP_08_Create_Network.services.network_metrics import compute_network_metrics, create_networkx_directed_graph
from supabase_services import supabase_storage
from Emails.services.email_service import EmailService
from Emails.services.env_utils import get_public_client_url
from utilities.custom_exceptions import NoNodeFoundException, NotFoundException
from utils import df_dict_to_csv_zip_file
from Emails.services.env_utils import get_admin_emails
from STEP_08_Create_Network.services.enums import NodeSetToBeEnriched

# Import enums from their correct locations
from enums import CancerTypeEnum  # Your project's custom enum
from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum, ClinicalTrialPhaseEnum, RepairPathwayEnum
from STEP_04_nodes_from_TSG_ONG_Panels.services.enums import Signature_Gene_Types_Enum
from STEP_06_nodes_connectivity.services.get_nodes_connectivity import get_nodes_connectivity
from utilities.pipeline_paths import resolve_results_volume
from utilities.pipeline_telemetry import (
    RUN_LABEL,
    init_pipeline_context_from_rq,
    log_progress,
    log_skip,
    run_timer,
    set_step_end_kwargs,
    step_timer,
    substep_timer,
)


def convert_nan_to_none(obj):
    """
    Recursively convert NaN values to None for JSON serialization.
    
    Args:
        obj: The object to convert (dict, list, or primitive)
    
    Returns:
        The object with NaN values converted to None
    """
    if isinstance(obj, dict):
        return {key: convert_nan_to_none(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_nan_to_none(item) for item in obj]
    elif isinstance(obj, float) and np.isnan(obj):
        return None
    else:
        return obj


async def network_construction_pipeline(
    
    # Cancer Type
    cancer_type: CancerTypeEnum,

    # DEGs parameters
    gene_expression: bool,
    degs_project: Optional[str],
    min_log2_fold_change: float,
    max_log2_fold_change: float,
    p_value: float,
    download_degs_files: bool,
    
    # Mutational frequency
    get_frequently_mutated_nodes: bool,
    download_frequently_mutated_nodes_files: bool,
    
    # FDA Approved Therapies
    fda_approved_therapies: List[FDATherapyWithRelatedDrugs],
    download_fda_approved_therapies_files: bool,
    
    # Clinical Trials
    clinical_trial_phases: List[ClinicalTrialPhaseEnum],
    download_clinical_trial_files: bool,
    
    # Experimental Therapies
    exp_therapies: bool,
    exp_therapies_z_score: Optional[float],
    download_exp_therapies_files: bool,
    
    # Repair pathway
    repair_pathways: List[RepairPathwayEnum],
    download_repair_pathways_files: bool,
    
    # Cancer signature genes
    signature_genes: List[Signature_Gene_Types_Enum],
    download_signature_genes_files: bool,
    panels_enabled: bool,
    panels: List[str],
    
    # Enrichment Analysis Parameters
    node_enrichment: bool,
    enrichment_libraries: Optional[Enrichment_Library_Types_Enum],
    enrichment_library_files: List[str],
    node_sets_to_be_enriched: List[NodeSetToBeEnriched],
    min_gene_set_size: int,
    max_gene_set_size: int,
    padjust_threshold: float,
    download_enrichment_files: bool,
    
    # Edge Connectivity
    edge_connectivity: bool,
    download_edge_connectivity_files: bool,
    
    # Boolean Modeling
    boolean_modelling: bool,
    boolean_modelling_project: str,
    boolean_modelling_method: Optional[BooleanModelingMethodEnum],
    download_boolean_modelling_files: bool,
    
    # Contact Information
    user_email: str
) -> Dict:
    """
    Process network construction as a background task.
    
    Returns:
        Dict: Results of the network construction
    """
    # Create a clean request parameters dictionary with only the function parameters
    request_parameters = {
        'cancer_type': cancer_type,
        'gene_expression': gene_expression,
        'degs_project': degs_project,
        'min_log2_fold_change': min_log2_fold_change,
        'max_log2_fold_change': max_log2_fold_change,
        'p_value': p_value,
        'download_degs_files': download_degs_files,
        'get_frequently_mutated_nodes': get_frequently_mutated_nodes,
        'download_frequently_mutated_nodes_files': download_frequently_mutated_nodes_files,
        'fda_approved_therapies': fda_approved_therapies,
        'download_fda_approved_therapies_files': download_fda_approved_therapies_files,
        'clinical_trial_phases': clinical_trial_phases,
        'download_clinical_trial_files': download_clinical_trial_files,
        'exp_therapies': exp_therapies,
        'exp_therapies_z_score': exp_therapies_z_score,
        'download_exp_therapies_files': download_exp_therapies_files,
        'repair_pathways': repair_pathways,
        'download_repair_pathways_files': download_repair_pathways_files,
        'signature_genes': signature_genes,
        'panels_enabled': panels_enabled,
        'panels': panels,
        'download_signature_genes_files': download_signature_genes_files,
        'node_enrichment': node_enrichment,
        'enrichment_libraries': enrichment_libraries,
        'enrichment_library_files': enrichment_library_files,
        'node_sets_to_be_enriched': node_sets_to_be_enriched,
        'min_gene_set_size': min_gene_set_size,
        'max_gene_set_size': max_gene_set_size,
        'padjust_threshold': padjust_threshold,
        'download_enrichment_files': download_enrichment_files,
        'edge_connectivity': edge_connectivity,
        'download_edge_connectivity_files': download_edge_connectivity_files,
        'boolean_modelling': boolean_modelling,
        'boolean_modelling_project': boolean_modelling_project,
        'boolean_modelling_method': boolean_modelling_method,
        'download_boolean_modelling_files': download_boolean_modelling_files,
        'user_email': user_email
    }
    
    init_pipeline_context_from_rq()
    boolean_label = "off"
    if boolean_modelling and boolean_modelling_method:
        if boolean_modelling_method == BooleanModelingMethodEnum.TRUTH_TABLE:
            boolean_label = "truth_table"
        elif boolean_modelling_method == BooleanModelingMethodEnum.EM:
            boolean_label = "em"
        else:
            boolean_label = str(boolean_modelling_method)

    results_zip_path: Optional[str] = None
    try:
        with run_timer(
            cancer=cancer_type.value,
            edge_connectivity=edge_connectivity,
            boolean=boolean_label,
            project=boolean_modelling_project if boolean_modelling else degs_project,
        ):
            results_volume = resolve_results_volume()
            log_progress(RUN_LABEL, f"Building results zip in {results_volume}")
            fd, results_zip_path = tempfile.mkstemp(suffix=".zip", dir=results_volume)
            os.close(fd)

            # Initialize variables that might be used across sections
            edges_found_df = None
            mapped_nodes_df = pd.DataFrame()
            mapping_nodes_status_df = pd.DataFrame()
            mapping_nodes_statistics_df = pd.DataFrame()
            combined_nodes_df = pd.DataFrame(columns=["Node List"])
            network_obj = None

            #############################################################################
            #                              2_Gene_Expression                            #
            #############################################################################
            degs_summary_df, degs_detailed_df = None, None
            if gene_expression:
                with step_timer("02_gene_expression"):
                    try:
                        degs_summary_df = pd.DataFrame()
                        degs_detailed_df, degs_summary_df = generate_processed_DEGs_result_df(
                            cancer_type=cancer_type,
                            project_ids=[degs_project],
                            min_log2_fold_change=min_log2_fold_change,
                            max_log2_fold_change=max_log2_fold_change,
                            p_value=p_value,
                        )
                        if download_degs_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "2_Gene_Expression/detailed_results.csv",
                                    degs_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "2_Gene_Expression/summary_results.csv",
                                    degs_summary_df.to_csv(index=False),
                                )
                    except NoNodeFoundException as no_node_found_exception:
                        if download_degs_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "2_Gene_Expression/readme.txt",
                                    no_node_found_exception.detail,
                                )
                    except Exception as e:
                        raise Exception(f"Error processing DEGs: {str(e)}")
                    if degs_summary_df is not None and not degs_summary_df.empty:
                        set_step_end_kwargs(rows=len(degs_summary_df))
            else:
                log_skip("02_gene_expression")

            #############################################################################
            #                       3_Mutational_Frequency Processing                      #
            #############################################################################
            mut_freq_summary_df, mut_freq_detailed_df = None, None
            if get_frequently_mutated_nodes:
                with step_timer("03_mutational_frequency"):
                    try:
                        mut_freq_summary_df = pd.DataFrame()
                        mut_freq_detailed_df, mut_freq_summary_df = acquire_frequently_mutated_nodes(
                            cancer_type=cancer_type
                        )
                        if download_frequently_mutated_nodes_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "3_Mutational_Frequency/detailed_results.csv",
                                    mut_freq_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "3_Mutational_Frequency/summary_results.csv",
                                    mut_freq_summary_df.to_csv(index=False),
                                )
                    except NotFoundException as not_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "3_Mutational_Frequency/readme.txt",
                                not_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing mutational frequency: {str(e)}")
                    if mut_freq_summary_df is not None and not mut_freq_summary_df.empty:
                        set_step_end_kwargs(rows=len(mut_freq_summary_df))
            else:
                log_skip("03_mutational_frequency")

            #############################################################################
            #                     4_FDA_Approved_Therapies Processing                      #
            #############################################################################
            fda_approved_summary_df, fda_approved_detailed_df = None, None
            if fda_approved_therapies:
                with step_timer("04_fda_therapies"):
                    try:
                        fda_approved_summary_df = pd.DataFrame()
                        fda_approved_detailed_df, fda_approved_summary_df = process_fda_approved_drugs_request(
                            cancer_type=cancer_type,
                            category_to_druglist=fda_approved_therapies,
                        )
                        if download_fda_approved_therapies_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "4_FDA_Approved_Therapies/detailed_results.csv",
                                    fda_approved_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "4_FDA_Approved_Therapies/summary_results.csv",
                                    fda_approved_summary_df.to_csv(index=False),
                                )
                    except NoNodeFoundException as no_node_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "4_FDA_Approved_Therapies/readme.txt",
                                no_node_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing FDA-approved drugs: {str(e)}")
                    if fda_approved_summary_df is not None and not fda_approved_summary_df.empty:
                        set_step_end_kwargs(rows=len(fda_approved_summary_df))
            else:
                log_skip("04_fda_therapies")

            #############################################################################
            #                       5_Clinical_Trials Processing                          #
            #############################################################################
            clinical_trial_summary_df, clinical_trial_detailed_df = None, None
            if clinical_trial_phases:
                with step_timer("05_clinical_trials"):
                    try:
                        clinical_trial_summary_df = pd.DataFrame()
                        clinical_trial_detailed_df, clinical_trial_summary_df = process_clinical_trials_drug_request(
                            cancer_type=cancer_type,
                            clinical_trial_phases=clinical_trial_phases,
                        )
                        if download_clinical_trial_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "5_Clinical_Trials/detailed_results.csv",
                                    clinical_trial_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "5_Clinical_Trials/summary_results.csv",
                                    clinical_trial_summary_df.to_csv(index=False),
                                )
                    except NoNodeFoundException as no_node_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "5_Clinical_Trials/readme.txt",
                                no_node_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing clinical trial drugs: {str(e)}")
                    if clinical_trial_summary_df is not None and not clinical_trial_summary_df.empty:
                        set_step_end_kwargs(rows=len(clinical_trial_summary_df))
            else:
                log_skip("05_clinical_trials")

            #############################################################################
            #                     6_Experimental_Therapies Processing                      #
            #############################################################################
            exp_therapies_summary_df, exp_therapies_detailed_df = None, None
            if exp_therapies:
                with step_timer("06_exp_therapies"):
                    try:
                        exp_therapies_summary_df = pd.DataFrame()
                        if exp_therapies_z_score is not None and -99.0 <= exp_therapies_z_score <= 99.0:
                            exp_therapies_detailed_df, exp_therapies_summary_df = get_cell_line_nodes(
                                cancer_type=cancer_type,
                                z_score=exp_therapies_z_score,
                            )
                            if download_exp_therapies_files:
                                with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                    zip_file.writestr(
                                        "6_Experimental_Therapies/detailed_results.csv",
                                        exp_therapies_detailed_df.to_csv(index=False),
                                    )
                                    zip_file.writestr(
                                        "6_Experimental_Therapies/summary_results.csv",
                                        exp_therapies_summary_df.to_csv(index=False),
                                    )
                    except NoNodeFoundException as no_node_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "6_Experimental_Therapies/readme.txt",
                                no_node_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing experimental therapies: {str(e)}")
                    if exp_therapies_summary_df is not None and not exp_therapies_summary_df.empty:
                        set_step_end_kwargs(rows=len(exp_therapies_summary_df))
            else:
                log_skip("06_exp_therapies")

            #############################################################################
            #                        7_Repair_Pathways Processing                           #
            #############################################################################
            repair_summary_df, repair_detailed_df = None, None
            if repair_pathways:
                with step_timer("07_repair_pathways"):
                    try:
                        repair_summary_df = pd.DataFrame()
                        repair_detailed_df, repair_summary_df = process_repair_pathways(
                            repair_pathways=repair_pathways
                        )
                        if download_repair_pathways_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "7_Repair_Pathways/detailed_results.csv",
                                    repair_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "7_Repair_Pathways/summary_results.csv",
                                    repair_summary_df.to_csv(index=False),
                                )
                    except NotFoundException as not_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "7_Repair_Pathway/readme.txt",
                                not_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing repair pathway nodes: {str(e)}")
                    if repair_summary_df is not None and not repair_summary_df.empty:
                        set_step_end_kwargs(rows=len(repair_summary_df))
            else:
                log_skip("07_repair_pathways")

            #############################################################################
            #                     8a_Signature_Genes Processing                      #
            #############################################################################
            signature_summary_df, signature_detailed_df = None, None
            if signature_genes:
                with step_timer("08a_signature_genes"):
                    try:
                        signature_summary_df = pd.DataFrame()
                        signature_detailed_df, signature_summary_df = process_tsg_ong_driver_genes(
                            cancer_type=cancer_type,
                            cancer_signature_genes=signature_genes,
                        )
                        if download_signature_genes_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "8a_Signature_Genes/detailed_results.csv",
                                    signature_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "8a_Signature_Genes/summary_results.csv",
                                    signature_summary_df.to_csv(index=False),
                                )
                    except NoNodeFoundException as no_node_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "8a_Signature_Genes/readme.txt",
                                no_node_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing cancer signature genes: {str(e)}")
                    if signature_summary_df is not None and not signature_summary_df.empty:
                        set_step_end_kwargs(rows=len(signature_summary_df))
            else:
                log_skip("08a_signature_genes")

            #############################################################################
            #                           8b_Panels Processing                               #
            #############################################################################
            panel_summary_df, panel_detailed_df = None, None
            if panels_enabled:
                with step_timer("08b_panels"):
                    try:
                        panel_summary_df = pd.DataFrame()
                        panel_detailed_df, panel_summary_df = get_cancer_specific_panels(
                            cancer_type=cancer_type, company_names=panels
                        )
                        if download_signature_genes_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "8b_Panels/detailed_results.csv",
                                    panel_detailed_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "8b_Panels/summary_results.csv",
                                    panel_summary_df.to_csv(index=False),
                                )
                    except NoNodeFoundException as no_node_found_exception:
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "8b_Panels/readme.txt",
                                no_node_found_exception.detail,
                            )
                    except Exception as e:
                        raise Exception(f"Error processing cancer gene panels: {str(e)}")
                    if panel_summary_df is not None and not panel_summary_df.empty:
                        set_step_end_kwargs(rows=len(panel_summary_df))
            else:
                log_skip("08b_panels")

            #############################################################################
            #                        9_Node_Enrichment Processing                      #
            #############################################################################
            enrichment_sets_results = []
            if node_enrichment:
                with step_timer("09_node_enrichment"):
                    try:
                        for node_set_name in node_sets_to_be_enriched:
                            with substep_timer(
                                label=f"Enriching {node_set_name.value} set",
                            ):
                                nodes_df = None
                                if node_set_name == NodeSetToBeEnriched.DEGs:
                                    nodes_df = degs_summary_df
                                elif node_set_name == NodeSetToBeEnriched.Mutational_Frequency:
                                    nodes_df = mut_freq_summary_df
                                elif node_set_name == NodeSetToBeEnriched.FDA_Approved:
                                    nodes_df = fda_approved_summary_df
                                elif node_set_name == NodeSetToBeEnriched.Clinical_Trials:
                                    nodes_df = clinical_trial_summary_df
                                elif node_set_name == NodeSetToBeEnriched.Experimental_Therapies:
                                    nodes_df = exp_therapies_summary_df
                                elif node_set_name == NodeSetToBeEnriched.Repair_Pathway:
                                    nodes_df = repair_summary_df
                                elif node_set_name == NodeSetToBeEnriched.Cancer_Signature_Genes:
                                    nodes_df = signature_summary_df

                                if nodes_df is None or nodes_df.empty:
                                    enrichment_sets_results.append({
                                        "set_name": node_set_name.value,
                                        "enriched_libraries": None,
                                    })
                                    continue

                                enrichment_results = run_ora_analysis(
                                    nodes_to_enrich_df=nodes_df,
                                    library_type=enrichment_libraries,
                                    library_files=enrichment_library_files,
                                    minGSSize=min_gene_set_size,
                                    maxGSSize=max_gene_set_size,
                                )
                                enrichment_sets_results.append({
                                    "set_name": node_set_name.value,
                                    "enriched_libraries": enrichment_results,
                                })

                        if download_enrichment_files:
                            for enrichment_result in enrichment_sets_results:
                                if enrichment_result["enriched_libraries"] is None:
                                    with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                        zip_file.writestr(
                                            f"9_Node_Enrichment/{enrichment_result['set_name']}/readme.txt",
                                            "No enrichment performed as the node set is empty",
                                        )
                                    continue
                                for enriched_library in enrichment_result["enriched_libraries"]:
                                    library_name = enriched_library["library_name"]
                                    if (
                                        enriched_library["detailed_enrichment"] is None
                                        or enriched_library["detailed_enrichment"].empty
                                    ):
                                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                            zip_file.writestr(
                                                f"9_Node_Enrichment/{enrichment_result['set_name']}/{library_name}/readme.txt",
                                                "No significant enrichment was found for the selected library",
                                            )
                                    else:
                                        detailed_df = enriched_library["detailed_enrichment"]
                                        pathway_info_df = enriched_library["pathway_info"]
                                        summary_df = enriched_library["summary"]
                                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                            zip_file.writestr(
                                                f"9_Node_Enrichment/{enrichment_result['set_name']}/{library_name}/detailed_results.csv",
                                                detailed_df.to_csv(index=False),
                                            )
                                            zip_file.writestr(
                                                f"9_Node_Enrichment/{enrichment_result['set_name']}/{library_name}/pathway_information.csv",
                                                pathway_info_df.to_csv(index=False),
                                            )
                                            zip_file.writestr(
                                                f"9_Node_Enrichment/{enrichment_result['set_name']}/{library_name}/summary_results.csv",
                                                summary_df.to_csv(index=False),
                                            )
                    except Exception as e:
                        raise Exception(f"Error processing node enrichment: {str(e)}")
                    set_step_end_kwargs(sets_processed=len(node_sets_to_be_enriched))
            else:
                log_skip("09_node_enrichment")

            #############################################################################
            #                            Node List Combination                            #
            #############################################################################
            with step_timer("09b_combine_nodes"):
                try:
                    with substep_timer("dedupe_nodes"):
                        node_columns = []
                        if degs_summary_df is not None and not degs_summary_df.empty and len(degs_summary_df.columns) > 0:
                            node_columns.extend(degs_summary_df.iloc[:, 0].tolist())
                        if mut_freq_summary_df is not None and not mut_freq_summary_df.empty and len(mut_freq_summary_df.columns) > 0:
                            node_columns.extend(mut_freq_summary_df.iloc[:, 0].tolist())
                        if fda_approved_summary_df is not None and not fda_approved_summary_df.empty and len(fda_approved_summary_df.columns) > 0:
                            node_columns.extend(fda_approved_summary_df.iloc[:, 0].tolist())
                        if clinical_trial_summary_df is not None and not clinical_trial_summary_df.empty and len(clinical_trial_summary_df.columns) > 0:
                            node_columns.extend(clinical_trial_summary_df.iloc[:, 0].tolist())
                        if exp_therapies_summary_df is not None and not exp_therapies_summary_df.empty and len(exp_therapies_summary_df.columns) > 0:
                            node_columns.extend(exp_therapies_summary_df.iloc[:, 0].tolist())
                        if repair_summary_df is not None and not repair_summary_df.empty and len(repair_summary_df.columns) > 0:
                            node_columns.extend(repair_summary_df.iloc[:, 0].tolist())
                        if signature_summary_df is not None and not signature_summary_df.empty and len(signature_summary_df.columns) > 0:
                            node_columns.extend(signature_summary_df.iloc[:, 0].tolist())
                        if panel_summary_df is not None and not panel_summary_df.empty and len(panel_summary_df.columns) > 0:
                            node_columns.extend(panel_summary_df.iloc[:, 0].tolist())
                        if enrichment_sets_results:
                            for enrichment_result in enrichment_sets_results:
                                if enrichment_result["enriched_libraries"] is not None:
                                    for enriched_library in enrichment_result["enriched_libraries"]:
                                        if (
                                            enriched_library["summary"] is not None
                                            and not enriched_library["summary"].empty
                                            and "Node List" in enriched_library["summary"].columns
                                        ):
                                            node_columns.extend(
                                                enriched_library["summary"]["Node List"].tolist()
                                            )
                        if node_columns:
                            combined_nodes_df = pd.DataFrame({
                                "Node List": pd.Series(node_columns).dropna().unique()
                            })
                        else:
                            combined_nodes_df = pd.DataFrame(columns=["Node List"])
                except Exception as e:
                    raise Exception(f"Error combining nodes: {str(e)}")
                set_step_end_kwargs(unique_nodes=len(combined_nodes_df))

            #############################################################################
            #                              10a_Node_Mapping                                  #
            #############################################################################
            with step_timer("10a_node_mapping"):
                try:
                    if not combined_nodes_df.empty and "Node List" in combined_nodes_df.columns:
                        mapped_nodes_df, mapping_nodes_status_df, mapping_nodes_statistics_df = (
                            await map_genes_to_gdc_genes_async(combined_nodes_df)
                        )
                        with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                            zip_file.writestr(
                                "10a_Node_Mapping/mapped_nodes.csv",
                                mapped_nodes_df.to_csv(index=False),
                            )
                            zip_file.writestr(
                                "10a_Node_Mapping/mapping_summary.csv",
                                mapping_nodes_status_df.to_csv(index=False),
                            )
                            zip_file.writestr(
                                "10a_Node_Mapping/mapping_statistics.csv",
                                mapping_nodes_statistics_df.to_csv(index=False),
                            )
                        set_step_end_kwargs(
                            input_genes=len(combined_nodes_df),
                            mapped_nodes=len(mapped_nodes_df),
                        )
                except NotFoundException as not_found_exception:
                    with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                        zip_file.writestr("10a_Node_Mapping/readme.txt", not_found_exception.detail)
                    raise
                except Exception as e:
                    raise Exception(f"Error mapping nodes: {str(e)}")

            #############################################################################
            #                          10b_Edge_Connectivity                                 #
            #############################################################################
            if not edge_connectivity:
                log_skip("10b_edge_connectivity")
            elif edge_connectivity and mapped_nodes_df.empty:
                raise NotFoundException(
                    detail="Edge connectivity cannot be performed as no nodes were mapped to GDC genes"
                )
            elif edge_connectivity and not mapped_nodes_df.empty:
                connectivity_summary_df = None
                connectivity_statistics_df = None
                try:
                    with step_timer("10b_edge_connectivity"):
                        edges_found_df, connectivity_summary_df, connectivity_statistics_df = (
                            get_nodes_connectivity(mapped_nodes_df)
                        )
                        if edges_found_df.empty:
                            raise NotFoundException(
                                detail="No connectivity found between the provided genes"
                            )
                        set_step_end_kwargs(
                            nodes=len(mapped_nodes_df),
                            edges=len(edges_found_df),
                        )
                        if download_edge_connectivity_files:
                            with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                zip_file.writestr(
                                    "10b_Edge_Connectivity/edges_found.csv",
                                    edges_found_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "10b_Edge_Connectivity/connectivity_summary.csv",
                                    connectivity_summary_df.to_csv(index=False),
                                )
                                zip_file.writestr(
                                    "10b_Edge_Connectivity/connectivity_statistics.csv",
                                    connectivity_statistics_df.to_csv(index=False),
                                )
                        del connectivity_summary_df, connectivity_statistics_df
                except NotFoundException as not_found_exception:
                    with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                        zip_file.writestr(
                            "10b_Edge_Connectivity/readme.txt",
                            not_found_exception.detail,
                        )
                    raise
                except Exception as e:
                    raise Exception(f"Error processing node connectivity: {str(e)}")

            #############################################################################
            #                         11_Boolean_Modeling                                 #
            #############################################################################
            if not boolean_modelling:
                log_skip("11_boolean_modeling")
            else:
                boolean_step = (
                    "11_boolean_truth_table"
                    if boolean_modelling_method == BooleanModelingMethodEnum.TRUTH_TABLE
                    else "11_boolean_em"
                )
                try:
                    with step_timer(boolean_step):
                        if edges_found_df is None or edges_found_df.empty:
                            raise NotFoundException(
                                detail="Logical modeling cannot be performed as no edges were found in the edge connectivity step"
                            )
                        if boolean_modelling_method == BooleanModelingMethodEnum.TRUTH_TABLE:
                            network_object = get_network_object(
                                edges_found_df,
                                boolean_modelling_method=BooleanModelingMethodEnum.TRUTH_TABLE,
                            )
                            network_obj = await rules_with_truth_tables(
                                network_obj=network_object,
                                cancer_type=cancer_type,
                                project_id=boolean_modelling_project,
                            )
                            if download_boolean_modelling_files:
                                with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                    zip_file.writestr(
                                        "11_Boolean_Modeling/Boolean_Modeling_Truth_Table/TISON_Rules.txt",
                                        network_obj.to_TISON_rules_txt(),
                                    )
                                    zip_file.writestr(
                                        "11_Boolean_Modeling/Boolean_Modeling_Truth_Table/Cytoscape.csv",
                                        network_obj.to_cytoscape_dataframe().to_csv(index=False),
                                    )
                        elif boolean_modelling_method == BooleanModelingMethodEnum.EM:
                            network_object = get_network_object(
                                edges_found_df,
                                boolean_modelling_method=BooleanModelingMethodEnum.EM,
                                req_interaction_types=["Activates", "Inhibits"],
                            )

                            network_obj = await rules_with_EM_method(
                                network_obj=network_object,
                                cancer_type=cancer_type,
                                project_id=boolean_modelling_project,
                            )

                            if download_boolean_modelling_files:
                                with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                                    zip_file.writestr(
                                        "11_Boolean_Modeling/Boolean_Modeling_EM/TISON_Rules.txt",
                                        network_obj.to_TISON_rules_txt(),
                                    )
                                    zip_file.writestr(
                                        "11_Boolean_Modeling/Boolean_Modeling_EM/Cytoscape.csv",
                                        network_obj.to_cytoscape_dataframe().to_csv(index=False),
                                    )
                        if network_obj:
                            set_step_end_kwargs(network_nodes=len(network_obj.nodes))
                except NotFoundException as not_found_exception:
                    with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                        zip_file.writestr("11_Boolean_Modeling/readme.txt", not_found_exception.detail)
                    raise
                except Exception as e:
                    raise Exception(f"Error processing boolean modeling: {str(e)}")

            #############################################################################
            #                        10c_Network_Metrics                                    #
            #############################################################################
            with step_timer("10c_network_metrics"):
                try:
                    if edges_found_df is not None:
                        with substep_timer("build_graph"):
                            G = create_networkx_directed_graph(edges_found_df)
                        with substep_timer("compute_metrics"):
                            node_metrics_df, global_metrics_df = compute_network_metrics(G)
                    else:
                        node_metrics_df = pd.DataFrame()
                        global_metrics_df = pd.DataFrame()

                    if network_obj and not global_metrics_df.empty:
                        network_obj.network_metrics = Metrics(
                            degree=int(global_metrics_df.loc[0, "avg_degree"]),
                            betweenness=float(global_metrics_df.loc[0, "avg_betweenness"]),
                            closeness=float(global_metrics_df.loc[0, "avg_closeness"]),
                            eigenvector=float(global_metrics_df.loc[0, "avg_eigenvector"]),
                            pagerank=float(global_metrics_df.loc[0, "avg_pagerank"]),
                            clustering=float(global_metrics_df.loc[0, "avg_clustering"]),
                            in_degree=int(global_metrics_df.loc[0, "avg_in_degree"])
                            if "avg_in_degree" in global_metrics_df.columns
                            else 0,
                            out_degree=int(global_metrics_df.loc[0, "avg_out_degree"])
                            if "avg_out_degree" in global_metrics_df.columns
                            else 0,
                            eccentricity=float(global_metrics_df.loc[0, "avg_eccentricity"])
                            if "avg_eccentricity" in global_metrics_df.columns
                            else 0.0,
                        )
                        for node in network_obj.nodes:
                            if not node_metrics_df.empty and node.name in node_metrics_df.index:
                                node_metrics = node_metrics_df.loc[node.name]
                                node.node_metrics = Metrics(
                                    degree=int(node_metrics["degree"]),
                                    betweenness=float(node_metrics["betweenness"]),
                                    closeness=float(node_metrics["closeness"]),
                                    eigenvector=float(node_metrics["eigenvector"]),
                                    pagerank=float(node_metrics["pagerank"]),
                                    clustering=float(node_metrics["clustering"]),
                                    in_degree=int(node_metrics["in_degree"])
                                    if "in_degree" in node_metrics
                                    else 0,
                                    out_degree=int(node_metrics["out_degree"])
                                    if "out_degree" in node_metrics
                                    else 0,
                                    eccentricity=float(node_metrics["eccentricity"])
                                    if "eccentricity" in node_metrics
                                    else 0.0,
                                )
                            else:
                                node.node_metrics = Metrics(
                                    degree=0,
                                    betweenness=0.0,
                                    closeness=0.0,
                                    eigenvector=0.0,
                                    pagerank=0.0,
                                    clustering=0.0,
                                    in_degree=0,
                                    out_degree=0,
                                    eccentricity=0.0,
                                )

                    with zipfile.ZipFile(results_zip_path, "a", zipfile.ZIP_DEFLATED) as zip_file:
                        if not node_metrics_df.empty:
                            zip_file.writestr(
                                "10c_Network_Metrics/node_metrics.csv",
                                node_metrics_df.reset_index().to_csv(index=False),
                            )
                        if not global_metrics_df.empty:
                            zip_file.writestr(
                                "10c_Network_Metrics/global_metrics.csv",
                                global_metrics_df.to_csv(index=False),
                            )
                        if network_obj:
                            network_dict = convert_nan_to_none(network_obj.to_dict())
                            zip_file.writestr(
                                "10c_Network_Metrics/Network_Object.json",
                                json.dumps(network_dict),
                            )
                except Exception as e:
                    raise Exception(f"Error computing network metrics: {str(e)}")

            #############################################################################
            #                        Results File Generation                              #
            #############################################################################
            with step_timer("12_upload_results"):
                try:
                    with substep_timer("zip_upload"):
                        results_zip_url = supabase_storage.upload_zip_file(
                            bucket="Results",
                            path_in_bucket=os.path.join(
                                user_email,
                                f"{cancer_type.value}_Network_Construction_Results_{datetime.datetime.now().strftime('%d_%B_%Y_%H%M%S')}.zip",
                            ),
                            zip_file=results_zip_path,
                        )
                    network_json_file_url = None
                    view_network_url = None
                    if network_obj:
                        with substep_timer("json_upload"):
                            network_dict_for_upload = convert_nan_to_none(network_obj.to_dict())
                            network_json_file_url = supabase_storage.upload_dict_as_json(
                                bucket="Results",
                                path_in_bucket=f"{user_email}/Network_Object_{datetime.datetime.now().strftime('%d_%B_%Y_%H%M%S')}.json",
                                data_dict=network_dict_for_upload,
                            )
                            client_url = get_public_client_url()
                            view_network_url = (
                                f"{client_url}/viewNetwork/cosmograph?network="
                                f"{urllib.parse.quote(network_json_file_url)}"
                            )
                    with substep_timer("notify_user"):
                        await EmailService.send_network_generation_complete(
                            to_email=user_email,
                            result_download_url=results_zip_url,
                            network_object_url=view_network_url,
                        )
                        await EmailService.send_admin_network_completion_notification_async(
                            request_parameters,
                            result_download_url=results_zip_url,
                            network_object_url=view_network_url,
                        )
                    return
                except Exception as e:
                    raise Exception(f"Error creating or uploading zip file: {str(e)}")

    except Exception as e:
        # Send email to admin users about the error and the traceback along with the request parameters
        try:
            await EmailService.send_network_generation_error(
                error_message=str(e),
                traceback=traceback.format_exc(),
                request_parameters=request_parameters
            )
        except Exception as email_error:
            print(f"Failed to send error notification email: {email_error}")
        
        raise Exception(f"Error in network processing: {str(e)}")        
    finally:
        if results_zip_path and os.path.exists(results_zip_path):
            try:
                os.remove(results_zip_path)
            except OSError as cleanup_error:
                print(f"Error removing temporary results zip: {cleanup_error}")
        # Always shutdown Ray when done
        try:
            if ray.is_initialized():
                ray.shutdown()
                print("Ray cluster connection closed")
        except Exception as shutdown_error:
            print(f"Error during Ray shutdown: {shutdown_error}")
       