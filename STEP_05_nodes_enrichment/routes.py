from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List, Optional, Union, Dict, Any
import pandas as pd
from STEP_05_nodes_enrichment.services.enums import Enrichment_Library_Types_Enum, EnrichrFiles, MSigDBFiles

from file_paths_enum import file_paths
from utils import create_csv_zip_response, convert_uploadfile_to_dataframe
from STEP_05_nodes_enrichment.services.get_enriched_nodes_set import (
    run_ora_analysis

)

router = APIRouter(
    prefix="/nodes_enrichment",
    tags=["Enrichment Analysis"]
)

@router.post("/ora_analysis_with_custom_file_selection")
async def ora_analysis_with_uploaded_file(
    minGSSize: int = Form(...),
    maxGSSize: int = Form(...),
    library_type: Enrichment_Library_Types_Enum = Form(...),
    library_files: List[str] = Form(..., description="List of library files"),
    padjust_threshold: float = Form(0.05, description="Adjusted p-value threshold for filtering results"),
    response_as_csv_file: bool = Form(False),
    nodes_to_enrich: UploadFile = File(...)
):
    try:
        # Handle the case where library_files is a list with a comma-separated string as first element
        if len(library_files) == 1 and ',' in library_files[0]:
            library_files = [f.strip() for f in library_files[0].split(',') if f.strip()]
            
        nodes_to_enrich_df = convert_uploadfile_to_dataframe(nodes_to_enrich)
        if nodes_to_enrich_df.empty:
            raise HTTPException(status_code=400, detail="The uploaded file is empty or could not be processed.")

        # Run ORA analysis
        detailed_enrichment_dfs, pathway_info_dfs, summary_dfs = run_ora_analysis(
            nodes_to_enrich_df=nodes_to_enrich_df,
            library_type=library_type,
            library_files=library_files,
            minGSSize=minGSSize,
            maxGSSize=maxGSSize,
            padjust_threshold=padjust_threshold
        )

        # Return the response as CSV if requested
        if response_as_csv_file:
            zip_files = {}
            for library_name in detailed_enrichment_dfs.keys():
                zip_files[f"{library_name}_Detailed_Enrichment_Results"] = detailed_enrichment_dfs[library_name]
                zip_files[f"{library_name}_Detailed_Pathway_Information"] = pathway_info_dfs[library_name]
                zip_files[f"{library_name}_Summary_Enrichment_Results"] = summary_dfs[library_name]

            return create_csv_zip_response(zip_files, "Enrichment_Analysis_Results.zip")

        # Return JSON response
        return {
            library_name: {
                "detailed_enrichment": detailed_enrichment_dfs[library_name].to_dict(orient='records'),
                "detailed_pathway_info": pathway_info_dfs[library_name].to_dict(orient='records'),
                "summary_enrichment": summary_dfs[library_name].to_dict(orient='records'),
            }
            for library_name in detailed_enrichment_dfs.keys()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error during ORA analysis: {str(e)}")