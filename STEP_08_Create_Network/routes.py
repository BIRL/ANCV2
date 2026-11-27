from io import BytesIO, StringIO
import zipfile
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from fastapi.responses import StreamingResponse, JSONResponse
import pandas as pd
from STEP_08_Create_Network.schemas.create_network_parameters_req_schema import (
    NetworkFormRequest
)
from Emails.services.email_service import EmailService
from STEP_08_Create_Network.services.network_construction import network_construction_pipeline
from STEP_08_Create_Network.services.network_metrics import (
    create_networkx_directed_graph,
    compute_network_metrics
)
from utilities.task_queue_service import TaskQueueService
from utilities.pipeline_telemetry import log_job_queued
import asyncio

from utils import validate_file_type_and_size, create_csv_zip_response

router = APIRouter(
    prefix="/Create-Network",
    tags=["Create Network"]
)

@router.post("/network-create", response_class=StreamingResponse)
async def create_network(request: NetworkFormRequest):
    """Create network from provided parameters"""
    try:
        boolean_label = "off"
        if request.boolean_modelling and request.boolean_modelling_method:
            boolean_label = str(request.boolean_modelling_method.value).lower()

        # Enqueue the task using RQ-based TaskQueueService with individual parameters
        try:
            job = TaskQueueService.enqueue_task(
                network_construction_pipeline,

                # Cancer Type
                cancer_type=request.cancer_type,
                
                # DEGs parameters
                gene_expression=request.gene_expression,
                degs_project=request.degs_project,
                min_log2_fold_change=request.min_log2_fold_change,
                max_log2_fold_change=request.max_log2_fold_change,
                p_value=request.p_value,
                download_degs_files=request.download_degs_files,
                
                # Mutational frequency
                get_frequently_mutated_nodes=request.get_frequently_mutated_nodes,
                download_frequently_mutated_nodes_files=request.download_frequently_mutated_nodes_files,
                
                # FDA Approved Therapies
                fda_approved_therapies=request.fda_approved_therapies,
                download_fda_approved_therapies_files=request.download_fda_approved_therapies_files,
                
                # Clinical Trials
                clinical_trial_phases=request.clinical_trial_phases,
                download_clinical_trial_files=request.download_clinical_trial_files,
                
                # Experimental Therapies
                exp_therapies=request.exp_therapies,
                exp_therapies_z_score=request.exp_therapies_z_score,
                download_exp_therapies_files=request.download_exp_therapies_files,
                
                # Repair pathway
                repair_pathways=request.repair_pathways,
                download_repair_pathways_files=request.download_repair_pathways_files,
                
                # Cancer signature genes
                signature_genes=request.signature_genes,
                download_signature_genes_files=request.download_signature_genes_files,
                panels_enabled=request.panels_enabled,
                panels=request.panels,
                
                # Panels
                # get_panel_nodes=request.get_panel_nodes,
                # download_panels_files=request.download_panels_files,
                
                # Enrichment Analysis Parameters
                node_enrichment=request.node_enrichment,
                node_sets_to_be_enriched=request.node_sets_to_be_enriched,
                enrichment_libraries=request.enrichment_libraries,
                enrichment_library_files=request.enrichment_library_files,
                min_gene_set_size=request.min_gene_set_size,
                max_gene_set_size=request.max_gene_set_size,
                padjust_threshold=request.padjust_threshold,
                download_enrichment_files=request.download_enrichment_files,
                
                # Edge Connectivity
                edge_connectivity=request.edge_connectivity,
                download_edge_connectivity_files=request.download_edge_connectivity_files,
                
                # Boolean Modeling
                boolean_modelling=request.boolean_modelling,
                boolean_modelling_project=request.boolean_modelling_project,
                boolean_modelling_method=request.boolean_modelling_method,
                download_boolean_modelling_files=request.download_boolean_modelling_files,
                
                # Contact Information
                user_email=request.user_email
            )
        except Exception as enqueue_error:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to enqueue network construction task: {str(enqueue_error)}"
            )

        log_job_queued(
            cancer=request.cancer_type.value,
            job_id=job["id"],
            edge_connectivity=request.edge_connectivity,
            boolean=boolean_label,
        )

        #check the job position in the queue
        queue_position = TaskQueueService.get_queue_position(job["id"])

        # Get total queue length
        total_in_queue = len(TaskQueueService._queue) if TaskQueueService._queue else 0
        
        # Send emails asynchronously in the background
        if queue_position is None:
            queue_position = 0
        #############################################################################
        #                          Request Confirmation Email                         #
        #############################################################################
        
       
        asyncio.create_task(EmailService.send_request_confirmation(
            request.user_email, 
            request,
            (queue_position, total_in_queue)
        ))

        # Send notification to admins about the new request asynchronously
        asyncio.create_task(EmailService.send_admin_network_request_notification_async(
            request,
            job["id"],
            queue_position
        ))

        return JSONResponse(
            status_code=202,
            content={
                "message": "Network construction task has been queued",
                # "job_id": job["id"],
                # "status": job["status"],
                # "queue_name": job["queue_name"],
                # "queue_position": job["queue_position"]
            }
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Network creation failed: {str(e)}"
        )



@router.post("/network-metrics")
async def get_network_metrics(edges_file: UploadFile = File(...), response_as_csv_file: bool = Form(False)):
    """Get network metrics for a given request from given csv file of edges
    Args:
        edges_file: UploadFile
        response_as_csv_file: bool
    Returns:
        JSONResponse: Network metrics
    Raises:
        HTTPException: If network metrics retrieval fails
    """
    try:
        #validate file type and size
        validate_file_type_and_size(edges_file, ["csv"], 250 * 1024 * 1024)  # 250MB limit

        file_content = await edges_file.read()
        edges_df = pd.read_csv(StringIO(file_content.decode("utf-8")))

        #create a networkx directed graph
        G = create_networkx_directed_graph(edges_df)

        #compute network metrics
        node_stats_df, global_stats_df = compute_network_metrics(G)

        # Return results based on response_as_csv_file parameter
        if response_as_csv_file:
            df_to_return = {
                'Node_Metrics': node_stats_df,
                'Global_Metrics': global_stats_df
            }
            return create_csv_zip_response(df_to_return, "Network_Metrics")
        else:
            # Return JSON response with metrics
            return JSONResponse(content={
                "node_metrics": node_stats_df.to_dict(orient="records"),
                "global_metrics": global_stats_df.to_dict(orient="records"),
                "message": "Network metrics computed successfully"
            })

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Network metrics retrieval failed: {str(e)}"
        )



