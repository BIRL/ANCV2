from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from typing import Optional
import os
import pandas as pd
import json
import zipfile
from io import BytesIO, StringIO
from fastapi import File, UploadFile
import logging
from pydantic import BaseModel

from STEP_01_nodes_from_GDC_DEGs.schemas.GDC_DEGs_nodes_ext_req_schema import (
    DEGRequest, 
    MutationalFrequencyRequest,
    DESeq2AnalysisRequest,
    ProcessTsvFilesRequest
)

from STEP_01_nodes_from_GDC_DEGs.services.DEGs.performing_DEGs import run_DeSeq2_r_script, run_analysis_for_all_projects
from STEP_01_nodes_from_GDC_DEGs.services.GDC_DEGs_nodes_extraction import generate_processed_DEGs_result_df, process_degs_file 
from STEP_01_nodes_from_GDC_DEGs.services.Mutational_Frequency.Get_frequently_mutated_nodes import acquire_frequently_mutated_nodes
from STEP_01_nodes_from_GDC_DEGs.services.Mutational_Frequency.get_mutational_frequency_data_via_API import update_mutational_frequency_data, fetch_all_mutational_frequencies
from STEP_01_nodes_from_GDC_DEGs.services.Nodes_Mapping.map_nodes_to_gdc_genes import map_genes_to_gdc_genes
from enums import CancerTypeEnum
from utils import create_csv_zip_response
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.processing_tsv_for_metadata_countsdata import process_tsv_data_files
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.directory_config import DirectoryConfig
from STEP_01_nodes_from_GDC_DEGs.services.Custom_Data import custom_upload_service as custom_uploads

# Define the router for therapeutically targetable nodes
router = APIRouter(
    prefix="/GDC derived DEGs",
    tags=["Nodes from GDC"]
)

@router.post("/process-degs/")
async def process_degs(request: DEGRequest):
    try:
        # Call the processing function to generate the DEGs result
        final_detailed_df, final_summary_df = generate_processed_DEGs_result_df(
            cancer_type=request.cancer_type,
            project_ids=request.project_id,
            min_log2FoldChange=request.min_log2FoldChange,
            max_log2FoldChange=request.max_log2FoldChange,
            pvalue=request.pvalue
        )

        # If no results found, raise an error
        if final_detailed_df.empty and final_summary_df.empty:
            raise HTTPException(status_code=404, detail="No DEGs files found or no significant data after filtering.")

        # If the user requests CSV files in a zip format
        if request.response_as_csv_file:
            # Return the zip file - passing dictionary of dataframes
            return create_csv_zip_response({
                "Detailed_DEGs": final_detailed_df,
                "Summary_DEGs": final_summary_df
            }, "GDC_DEGs_nodes.zip")

        # Otherwise, return the JSON response
        response = {
            'detail': final_detailed_df.to_dict(orient='records'),
            'summary': final_summary_df.to_dict(orient='records')
        }

        return JSONResponse(content=response)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
    



@router.post("/update-all-mutational-frequencies/")
async def Update_all_mutational_frequencies():
    """API endpoint to fetch mutational frequency data for all cancer types."""
    try:
        # Call the function to fetch data for all cancer types
        files = fetch_all_mutational_frequencies()
        return {"message": "Files fetched successfully", "files": files}
    except HTTPException as e:
        # Handle specific HTTP exceptions raised in the fetch_all_mutational_frequencies function
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        # Handle any other exceptions
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")




@router.post("/fetch-cancer-data/")
async def get_frequently_mutated_nodes(request: MutationalFrequencyRequest):
    """API endpoint to fetch mutational frequency data based on user input."""
    try:
        # Call the function to fetch and summarize data
        detailed_df, summary_df = acquire_frequently_mutated_nodes(cancer_type=request.cancer_type)

        # Prepare JSON response
        response = {
            'detail': detailed_df.to_dict(orient='records'),
            'summary': summary_df.to_dict(orient='records')
        }

        # If the user requests CSV files in a zip format
        if request.response_as_csv_file:
            # Return the zip file with CSV files
            return create_csv_zip_response({
                "Detailed_Mutational_Frequency": detailed_df,
                "Summary_Mutational_Frequency": summary_df
            }, "Mutational_Frequency_Data.zip")

        # Otherwise, return the JSON response
        return JSONResponse(content=response)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
    


@router.post("/nodes_name_mapping/")
async def nodes_name_mapping(gene_file: UploadFile = File(...), response_as_csv_file: bool = False):
    """
    Map input gene names to standardized GDC gene names.
    
    Args:
        gene_file (UploadFile): CSV file containing gene names to map
        response_as_csv_file (bool): Whether to return response as CSV files
        
    Returns:
        Either:
        - ZIP file containing mapped nodes, summary results, and mapping statistics
        - JSON response with mapping results and status
    """
    try:
        # Read the input gene file
        file_content = await gene_file.read()
        genes_df = pd.read_csv(StringIO(file_content.decode("utf-8")))

        # Get all three DataFrames from mapping service
        mapped_nodes_df, mapping_nodes_status_df, mapped_nodes_statistics_df = map_genes_to_gdc_genes(genes_df)

        # Prepare response based on user's request type
        if response_as_csv_file:
            # Convert alternative names list to comma-separated string if present
            if 'Alternative_Names' in mapped_nodes_df.columns:
                mapped_nodes_df['Alternative_Names'] = mapped_nodes_df['Alternative_Names'].apply(
                    lambda x: ', '.join(x) if isinstance(x, list) else x
                )

            # Return ZIP file containing all files
            return create_csv_zip_response({
                "Mapped_Nodes": mapped_nodes_df,
                "Summary_Results": mapping_nodes_status_df,
                "Mapping_Statistics": mapped_nodes_statistics_df
            }, "Node_Mapping_Results.zip")
        else:
            # Return JSON response
            return {
                "message": "Node list processed successfully.",
                "mapped_nodes": mapped_nodes_df.to_dict(orient='records'),
                "mapping_status": mapping_nodes_status_df.to_dict(orient='records'),
                "statistics": mapped_nodes_statistics_df.to_dict(orient='records')
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred while processing the gene list: {str(e)}")

@router.post("/run-deseq2-analysis/")
async def run_deseq2_analysis(request: DESeq2AnalysisRequest):
    """
    API endpoint to run DESeq2 analysis for specific cancer types.
    """
    try:
        processing_results = []
        for cancer_type in request.cancer_type:
            # Call the service function to perform the analysis for each cancer type
            result = run_analysis_for_all_projects(cancer_type=cancer_type)
            processing_results.append({
                "cancer_type": cancer_type.value,
                "result": result,
                "results_directory": DirectoryConfig.get_cancer_type_dir_for_deseq2(
                    cancer_type.value, 
                    is_output=True
                )
            })
        
        return JSONResponse(content={
            "status": "completed",
            "message": "DESeq2 analysis completed for the specified cancer types.",
            "details": processing_results
        })
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during DESeq2 analysis: {str(e)}"
        )

@router.post("/process-tsv-files/")
async def process_tsv_files(request: ProcessTsvFilesRequest):
    """
    Process TSV files for multiple cancer types.
    
    Args:
        request (ProcessTsvRequest): Contains list of cancer types to process
        
    Returns:
        JSONResponse containing processing results and status for all cancer types
    """
    try:
        all_results = []
        for cancer_type in request.cancer_types:
            print(f"\nStarting processing for cancer type: {cancer_type}")
            processing_results = process_tsv_data_files(cancer_type)
            all_results.append({
                "cancer_type": cancer_type,
                "results": processing_results
            })
            
        return JSONResponse(content={
            "status": "completed",
            "message": f"TSV processing completed for {len(request.cancer_types)} cancer types",
            "results": all_results
        })
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during TSV processing: {str(e)}"
        )

class CancerTypeRequest(BaseModel):
    cancer_type: CancerTypeEnum


# ---------------------------------------------------------------------------
# Custom RNA-seq uploads (counts + metadata) used instead of a TCGA project.
# A successful upload returns project_id "custom:<upload_id>", which can be
# passed to /process-degs/ (project_id list) and to Boolean modelling.
# ---------------------------------------------------------------------------

CUSTOM_UPLOAD_MAX_BYTES = int(os.environ.get("CUSTOM_UPLOAD_MAX_MB", "500")) * 1024 * 1024


@router.get("/custom-data-templates/{kind}")
async def download_custom_data_template(kind: str):
    """Download the counts or metadata template."""
    names = {"counts": "counts_template.csv", "metadata": "metadata_template.csv"}
    if kind not in names:
        raise HTTPException(status_code=404, detail="Template must be 'counts' or 'metadata'")
    path = os.path.join(custom_uploads.TEMPLATES_DIR, names[kind])
    return FileResponse(path, media_type="text/csv", filename=names[kind])


@router.post("/custom-data/upload")
async def upload_custom_data(
    counts_file: UploadFile = File(...),
    metadata_file: UploadFile = File(...),
    allow_round: bool = False,
):
    """Validate and store a user's counts + metadata.

    200: upload accepted; use the returned project_id in later steps.
    422: validation failed; 'report.errors' says why. Nothing is stored.
    """
    counts_bytes = await counts_file.read()
    metadata_bytes = await metadata_file.read()
    if len(counts_bytes) + len(metadata_bytes) > CUSTOM_UPLOAD_MAX_BYTES:
        raise HTTPException(status_code=413, detail="Files are larger than the upload limit")

    try:
        upload_id, report = custom_uploads.save_upload(
            counts_bytes, counts_file.filename,
            metadata_bytes, metadata_file.filename,
            allow_round=allow_round,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred while checking the files: {str(e)}")

    if upload_id is None:
        return JSONResponse(status_code=422, content={"status": "invalid", "report": report})

    info = report.get("info", {})
    return JSONResponse(content={
        "status": "accepted",
        "upload_id": upload_id,
        "project_id": custom_uploads.project_id_for(upload_id),
        "tumor_samples": info.get("tumor_samples", 0),
        "normal_samples": info.get("normal_samples", 0),
        "boolean_allowed": report.get("boolean_allowed", False),
        "report": report,
    })


@router.get("/custom-data/{upload_id}")
async def get_custom_data(upload_id: str):
    """Return the stored validation report for an upload."""
    try:
        return JSONResponse(content=custom_uploads.get_upload_info(upload_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid upload id")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Upload not found")


@router.delete("/custom-data/{upload_id}")
async def delete_custom_data(upload_id: str):
    """Delete an upload and everything derived from it."""
    try:
        deleted = custom_uploads.delete_upload(upload_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid upload id")
    if not deleted:
        raise HTTPException(status_code=404, detail="Upload not found")
    return JSONResponse(content={"status": "deleted", "upload_id": upload_id})

