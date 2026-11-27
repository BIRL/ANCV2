import json
import os
import re
from io import BytesIO
import tempfile
from zipfile import ZipFile
from fastapi import APIRouter, File, Request, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
import pandas as pd
from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_DrugBank_Data import map_drugbank_targets_to_drugs
from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_FDA_Approved_File import combine_therapeutic_targets_from_dfs
from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_TTD_Data import map_ttd_targets_to_drugs, process_txt_file
from file_paths_enum import file_paths
from typing import List, Optional
from utilities.custom_exceptions import NotFoundException
from utils import (
    check_files_uploaded,
    convert_uploadfile_to_dataframe,
    create_csv_zip_response, 
    dataframe_to_csv_response,
    remove_no_info_in_df,
    save_dataframe_to_csv,
    save_uploaded_file_as_csv,
    validate_file_type_and_size
)

from STEP_02_nodes_from_therapeutics.services.therapeutically_targetable_nodes_extraction_previous import (
    get_fda_approved_drugs,
    get_clinical_trial_drugs,
    create_summary,
    process_therapeutics_request,
    load_and_clean_dataframe
)
from STEP_02_nodes_from_therapeutics.schemas.therapeutics_nodes_ext_req_schema import ApprovedDruggableNodesRequest, ClinicalTrialRequest, RepairRequest
from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.processing_drug_names_v1 import process_clinical_trial_drug_names, process_FDA_approved_drug_names
from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_PanDrugs_Data import get_pandrug_targets
# from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_TTD_Data import process_ttd_and_update_original_drug_df 
# from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_DrugBank_Data import process_drugbank_and_update_original_drug_file 
from STEP_02_nodes_from_therapeutics.services.Update_Therapeutics_data.Update_Clinical_Trial_Data import acquire_data_from_clinical_trials, config, merge_aggregator_clinical_trials
from STEP_02_nodes_from_therapeutics.services.Repair_Pathways.get_repair_pathway_nodes import process_repair_pathways
from STEP_02_nodes_from_therapeutics.services.enums import RepairPathwayEnum
from STEP_02_nodes_from_therapeutics.services.Approved_drugs_and_Clinical_trials.therapeutically_targetable_nodes_extraction import (
    process_fda_approved_drugs_request,
    process_clinical_trials_drug_request,
    read_fda_approved_drugs_file_as_df
)
from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum, ClinicalTrialPhaseEnum
from enums import CancerTypeEnum

# Define the router for therapeutically targetable nodes - this is previous version
router = APIRouter(
    prefix="/therapeutically_targetable_nodes",
    tags=["Nodes from Therapeutics"]
)




@router.post("/repair-pathway-nodes")
async def get_repair_pathway_nodes(
    repair_pathways: Optional[List[RepairPathwayEnum]] = None,
    response_as_csv_file: bool = False
):
    """
    Process repair pathway nodes based on selected pathways.
    
    Args:
        repair_pathways: List of repair pathway enums to filter by. If None, returns all pathways.
        response_as_csv_file: If True, returns response as CSV files
    """
    try:
        detailed_df, summary_df = process_repair_pathways(repair_pathways)

        if response_as_csv_file:
            return create_csv_zip_response({
                'Repair_Pathway_Detail': detailed_df,
                'Repair_Pathway_Summary': summary_df
            }, "repair_pathway_data")

        return {
            'detail': detailed_df.to_dict(orient='records'),
            'summary': summary_df.to_dict(orient='records')
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/Update_Therapeutics_File_with_PanDrugs_targets/", response_class=StreamingResponse)
async def process_FDA_Approved_drugs_and_get_PanDrugs_targets(
    therapeutics_drug_file: UploadFile = File(...),
    response_as_file: bool = False
):
    """
    Process uploaded drug CSV file with 'Drug Name' and 'Brand Name' columns.
    Returns processed output either as downloadable CSV file (if `response_as_file=True`) or JSON.
    """
    try:
        check_files_uploaded(therapeutics_drug_file)
        validate_file_type_and_size(therapeutics_drug_file, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(therapeutics_drug_file)

        processed_df = process_FDA_approved_drug_names(drug_df)
        processed_df, pandrugs_results_dict, pandrugs_raw_json_dict = get_pandrug_targets(processed_df)

        if response_as_file:
            buffer = BytesIO()
            with ZipFile(buffer, "w") as zip_file:
                # 1. Processed drug names CSV (full info only)
                csv_buffer1 = BytesIO()
                processed_df.to_csv(csv_buffer1, index=False)
                csv_buffer1.seek(0)
                zip_file.writestr("PanDrug_Targets.csv", csv_buffer1.read())

                # 2. All PanDrugs JSONs as individual files in a folder
                for drug, raw_json in pandrugs_raw_json_dict.items():
                    # Sanitize filename to avoid issues
                    safe_drug = re.sub(r'[^a-zA-Z0-9_.-]', '_', str(drug))
                    json_bytes = json.dumps(raw_json, indent=2).encode("utf-8")
                    zip_file.writestr(f"pandrugs_json/{safe_drug}.json", json_bytes)

            buffer.seek(0)
            return StreamingResponse(buffer, media_type="application/zip", headers={
                "Content-Disposition": "attachment; filename=Processed_Drug_Data.zip"
            })
            
        targets_df = pd.DataFrame(
            list(pandrugs_results_dict.items()), columns=["Processed Drug Name", "Drug Targets PanDrugs"]
        )
        return {
            "message": "Drug names processed successfully.",
            "processed_data": processed_df.to_dict(orient="records"),
            "drug_targets": targets_df.to_dict(orient="records"),
            "pandrugs_raw_json": pandrugs_raw_json_dict
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during processing: {str(e)}")


@router.post("/Update_Clinical_Trial_Drugs_with_PanDrugs_targets/", response_class=StreamingResponse)
async def process_clinical_trial_drugs_and_get_PanDrugs_targets(
    clinical_trial_drug_file: UploadFile = File(...),
    response_as_file: bool = False
):
    """
    Process uploaded clinical trial drug CSV file with 'Drug Name' column.
    Returns processed output either as downloadable CSV file (if `response_as_file=True`) or JSON.
    """
    try:
        check_files_uploaded(clinical_trial_drug_file)
        validate_file_type_and_size(clinical_trial_drug_file, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(clinical_trial_drug_file)

        # Use the specialized clinical trial processing function
        processed_df = process_clinical_trial_drug_names(drug_df)
        processed_df, pandrugs_results_dict, pandrugs_raw_json_dict = get_pandrug_targets(processed_df)

        if response_as_file:
            buffer = BytesIO()
            with ZipFile(buffer, "w") as zip_file:
                # 1. Processed drug names CSV
                csv_buffer1 = BytesIO()
                processed_df.to_csv(csv_buffer1, index=False)
                csv_buffer1.seek(0)
                zip_file.writestr("Clinical_Trial_PanDrug_Targets.csv", csv_buffer1.read())

                # 2. All PanDrugs JSONs as individual files
                for drug, raw_json in pandrugs_raw_json_dict.items():
                    safe_drug = re.sub(r'[^a-zA-Z0-9_.-]', '_', str(drug))
                    json_bytes = json.dumps(raw_json, indent=2).encode("utf-8")
                    zip_file.writestr(f"pandrugs_json/{safe_drug}.json", json_bytes)

            buffer.seek(0)
            return StreamingResponse(buffer, media_type="application/zip", headers={
                "Content-Disposition": "attachment; filename=Clinical_Trial_Drug_Data.zip"
            })
            
        targets_df = pd.DataFrame(
            list(pandrugs_results_dict.items()), columns=["Processed Drug Name", "Drug Targets PanDrugs"]
        )
        return {
            "message": "Clinical trial drug names processed successfully.",
            "processed_data": processed_df.to_dict(orient="records"),
            "drug_targets": targets_df.to_dict(orient="records"),
            "pandrugs_raw_json": pandrugs_raw_json_dict
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during processing: {str(e)}")







    

@router.post("/Update_Therapeutics_File_with_TTD_targets/")
async def process_FDA_Approved_drugs_and_get_TTD_targets(
    therapeutics_drug_file: UploadFile = File(..., description="CSV drug file"),
    ttd_raw_file: UploadFile = File(..., description="Raw TTD .txt file")
):
    """
    Upload and validate a therapeutics drug file and TTD raw file,
    convert both to DataFrames, and map TTD targets onto drugs.
    Returns a ZIP with:
    - Processed drug DataFrame (CSV, with targets column if added)
    - Processed TTD DataFrame (CSV)
    """
    try:
        # --- 1. Validate and read TTD raw file ---
        check_files_uploaded(ttd_raw_file)
        validate_file_type_and_size(ttd_raw_file, "txt", 250 * 1024 * 1024)
        ttd_content = await ttd_raw_file.read()
        with tempfile.NamedTemporaryFile(delete=False, mode="wb", suffix=".txt") as tmp_ttd:
            tmp_ttd.write(ttd_content)
            tmp_ttd_path = tmp_ttd.name
        ttd_df = process_txt_file(tmp_ttd_path)

        # --- 2. Validate and read therapeutics drug file ---
        check_files_uploaded(therapeutics_drug_file)
        validate_file_type_and_size(therapeutics_drug_file, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(therapeutics_drug_file)
        processed_drug_df = process_FDA_approved_drug_names(drug_df)

        # --- 3. Map TTD targets to drugs ---
        processed_drug_df = map_ttd_targets_to_drugs(processed_drug_df, ttd_df)

        # --- 4. Save both DataFrames to ZIP ---
        buffer = BytesIO()
        with ZipFile(buffer, "w") as zipf:
            # Save updated drugs
            drug_csv = BytesIO()
            processed_drug_df.to_csv(drug_csv, index=False)
            drug_csv.seek(0)
            zipf.writestr("TTD_Targets.csv", drug_csv.read())
            # Save processed TTD
            ttd_csv = BytesIO()
            ttd_df.to_csv(ttd_csv, index=False)
            ttd_csv.seek(0)
            zipf.writestr("Processed_TTD_Data.csv", ttd_csv.read())
        buffer.seek(0)
        return StreamingResponse(
            buffer,
            media_type="application/zip",
            headers={"Content-Disposition": "attachment; filename=Processed_Drug_and_TTD_Data.zip"}
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing TTD/drug files: {e}")



#endpoint for processing clinical trial drug names and getting TTD targets
@router.post("/Update_Clinical_Trial_Drugs_with_TTD_targets/")
async def process_clinical_trial_drugs_and_get_TTD_targets(
    clinical_trial_drug_file: UploadFile = File(...),
    ttd_raw_file: UploadFile = File(...)
):
    """
    Process uploaded clinical trial drug CSV file with 'Drug Name' column.
    Returns processed output either as downloadable CSV file (if `response_as_file=True`) or JSON.
    """
    try:
        # --- 1. Validate and read TTD raw file ---
        check_files_uploaded(ttd_raw_file)
        validate_file_type_and_size(ttd_raw_file, "txt", 250 * 1024 * 1024)
        ttd_content = await ttd_raw_file.read()
        with tempfile.NamedTemporaryFile(delete=False, mode="wb", suffix=".txt") as tmp_ttd:
            tmp_ttd.write(ttd_content)
            tmp_ttd_path = tmp_ttd.name
        ttd_df = process_txt_file(tmp_ttd_path)
        
        # --- 2. Validate and read clinical trial drug file ---
        check_files_uploaded(clinical_trial_drug_file)
        validate_file_type_and_size(clinical_trial_drug_file, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(clinical_trial_drug_file)
        processed_drug_df = process_clinical_trial_drug_names(drug_df)
        
        # --- 3. Map TTD targets to drugs ---
        processed_drug_df = map_ttd_targets_to_drugs(processed_drug_df, ttd_df)
        
        # --- 4. Save both DataFrames to ZIP ---
        buffer = BytesIO()
        with ZipFile(buffer, "w") as zipf:
            # Save updated drugs
            drug_csv = BytesIO()
            processed_drug_df.to_csv(drug_csv, index=False)
            drug_csv.seek(0)
            zipf.writestr("TTD_Targets.csv", drug_csv.read())
            # Save processed TTD
            ttd_csv = BytesIO()
            ttd_df.to_csv(ttd_csv, index=False)
            ttd_csv.seek(0)
            zipf.writestr("Processed_TTD_Data.csv", ttd_csv.read())
        buffer.seek(0)
        return StreamingResponse(
            buffer,
            media_type="application/zip",
            headers={"Content-Disposition": "attachment; filename=Processed_Clinical_Trial_Drug_and_TTD_Data.zip"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing TTD/drug files: {e}")




# POST Endpoint to upload DrugBank files and process them
@router.post("/Update_Therapeutics_File_with_Drugbank_targets/")
async def process_FDA_Approved_drugs_and_get_DrugBank_targets(
    therapeutics_drug_file: UploadFile = File(..., description="CSV drug file"),
    carrier_polypeptide: UploadFile = File(..., description="DrugBank carrier polypeptide CSV"),
    enzyme_polypeptide: UploadFile = File(..., description="DrugBank enzyme polypeptide CSV"),
    target_polypeptide: UploadFile = File(..., description="DrugBank target polypeptide CSV"),
    transporter_polypeptide: UploadFile = File(..., description="DrugBank transporter polypeptide CSV"),
    drugbank_vocab_file: UploadFile = File(..., description="DrugBank vocabulary CSV")
):
    """
    Upload and validate a therapeutics drug file and 5 DrugBank files,
    convert all to DataFrames, and map DrugBank targets onto drugs.
    Returns a ZIP with:
    - Processed drug DataFrame (CSV, with DrugBank targets column if added)
    - All DrugBank DataFrames (CSV)
    """
    try:
        # --- 1. Validate and read all DrugBank files ---
        drugbank_files = [
            ("carrier_polypeptide", carrier_polypeptide),
            ("enzyme_polypeptide", enzyme_polypeptide),
            ("target_polypeptide", target_polypeptide),
            ("transporter_polypeptide", transporter_polypeptide),
            ("drugbank_vocab_file", drugbank_vocab_file)
        ]
        drugbank_dfs = {}
        for name, file in drugbank_files:
            check_files_uploaded(file)
            validate_file_type_and_size(file, "csv", 250 * 1024 * 1024)
            drugbank_dfs[name] = convert_uploadfile_to_dataframe(file)

        # --- 2. Validate and read therapeutics drug file ---
        check_files_uploaded(therapeutics_drug_file)
        validate_file_type_and_size(therapeutics_drug_file, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(therapeutics_drug_file)
        processed_drug_df = process_FDA_approved_drug_names(drug_df)  # Ensure this function is imported

        # --- 3. Map DrugBank targets to drugs ---
        processed_drug_df = map_drugbank_targets_to_drugs(
            processed_drug_df,
            carrier_polypeptide_df=drugbank_dfs["carrier_polypeptide"],
            enzyme_polypeptide_df=drugbank_dfs["enzyme_polypeptide"],
            target_polypeptide_df=drugbank_dfs["target_polypeptide"],
            transporter_polypeptide_df=drugbank_dfs["transporter_polypeptide"],
            vocab_df=drugbank_dfs["drugbank_vocab_file"]
        )

        # --- 4. Save all DataFrames to ZIP ---
        buffer = BytesIO()
        with ZipFile(buffer, "w") as zipf:
            # Save updated drugs with mapped targets
            drug_csv = BytesIO()
            processed_drug_df.to_csv(drug_csv, index=False)
            drug_csv.seek(0)
            zipf.writestr("DrugBank_Targets.csv", drug_csv.read())
            # Save all DrugBank files as received
            for name, df in drugbank_dfs.items():
                csv_bytes = BytesIO()
                df.to_csv(csv_bytes, index=False)
                csv_bytes.seek(0)
                zipf.writestr(f"{name}.csv", csv_bytes.read())
        buffer.seek(0)
        return StreamingResponse(
            buffer,
            media_type="application/zip",
            headers={"Content-Disposition": "attachment; filename=Processed_Drug_and_DrugBank_Data.zip"}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing DrugBank/drug files: {e}")

#endpoint for updating drug targets from Drug Bank for clinical trial based drugs
@router.post("/Update_Clinical_Trial_Drugs_with_DrugBank_targets/")
async def process_clinical_trial_drugs_and_get_DrugBank_targets(
    clinical_trial_drug_file: UploadFile = File(..., description="CSV clinical trial drug file"),
    carrier_polypeptide: UploadFile = File(..., description="DrugBank carrier polypeptide CSV"),
    enzyme_polypeptide: UploadFile = File(..., description="DrugBank enzyme polypeptide CSV"),
    target_polypeptide: UploadFile = File(..., description="DrugBank target polypeptide CSV"),
    transporter_polypeptide: UploadFile = File(..., description="DrugBank transporter polypeptide CSV"),
    drugbank_vocab_file: UploadFile = File(..., description="DrugBank vocabulary CSV")  
):
    """
    Upload and validate a clinical trial drug file and 5 DrugBank files,
    convert all to DataFrames, and map DrugBank targets onto drugs.
    Returns a ZIP with:
    - Processed drug DataFrame (CSV, with DrugBank targets column if added)
    - All DrugBank DataFrames (CSV)
    """
    try:
        # --- 1. Validate and read all DrugBank files ---
        drugbank_files = [
            ("carrier_polypeptide", carrier_polypeptide),
            ("enzyme_polypeptide", enzyme_polypeptide),
            ("target_polypeptide", target_polypeptide),
            ("transporter_polypeptide", transporter_polypeptide),
            ("drugbank_vocab_file", drugbank_vocab_file)
        ]
        drugbank_dfs = {}
        for name, file in drugbank_files:
            check_files_uploaded(file)
            validate_file_type_and_size(file, "csv", 250 * 1024 * 1024)
            drugbank_dfs[name] = convert_uploadfile_to_dataframe(file)

        # --- 2. Validate and read clinical trial drug file ---
        check_files_uploaded(clinical_trial_drug_file)
        validate_file_type_and_size(clinical_trial_drug_file, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(clinical_trial_drug_file)
        processed_drug_df = process_clinical_trial_drug_names(drug_df)

        # --- 3. Map DrugBank targets to drugs ---
        processed_drug_df = map_drugbank_targets_to_drugs(
            processed_drug_df,
            carrier_polypeptide_df=drugbank_dfs["carrier_polypeptide"],
            enzyme_polypeptide_df=drugbank_dfs["enzyme_polypeptide"],
            target_polypeptide_df=drugbank_dfs["target_polypeptide"],
            transporter_polypeptide_df=drugbank_dfs["transporter_polypeptide"],
            vocab_df=drugbank_dfs["drugbank_vocab_file"]
        )

        # --- 4. Save all DataFrames to ZIP ---
        buffer = BytesIO()
        with ZipFile(buffer, "w") as zipf:
            # Save updated drugs with mapped targets
            drug_csv = BytesIO()
            processed_drug_df.to_csv(drug_csv, index=False)
            drug_csv.seek(0)
            zipf.writestr("DrugBank_Targets.csv", drug_csv.read())
            # Save all DrugBank files as received
            for name, df in drugbank_dfs.items():
                csv_bytes = BytesIO()
                df.to_csv(csv_bytes, index=False)
                csv_bytes.seek(0)
                zipf.writestr(f"{name}.csv", csv_bytes.read())
        buffer.seek(0)
        return StreamingResponse(
            buffer,
            media_type="application/zip",
            headers={"Content-Disposition": "attachment; filename=Processed_Clinical_Trial_Drug_and_DrugBank_Data.zip"}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing DrugBank/drug files: {e}")


@router.post("/Update_Therapeutics_File_with_Targets/") #this is for merging the updated drug targets from DrugBank, TTD, and PanDrugs. Same for FDA approved therapies and clinical trial based therapies
async def Update_Therapeutics_File_with_Targets(
    main_file: UploadFile = File(..., description="Main therapeutics drug CSV"),
    drugbank_file: UploadFile = File(..., description="DrugBank targets CSV"),
    ttd_file: UploadFile = File(..., description="TTD targets CSV"),
    pandrug_file: UploadFile = File(..., description="PanDrugs targets CSV")
):
    """
    Upload the main therapeutics drug file and 3 target files.
    Returns the combined file as a downloadable CSV.
    """
    try:
        # Read all files into DataFrames
        main_df = pd.read_csv(main_file.file)
        drugbank_df = pd.read_csv(drugbank_file.file)
        ttd_df = pd.read_csv(ttd_file.file)
        pandrug_df = pd.read_csv(pandrug_file.file)

        # Use new business logic
        combined_df = combine_therapeutic_targets_from_dfs(
            main_df=main_df,
            drugbank_df=drugbank_df,
            ttd_df=ttd_df,
            pandrug_df=pandrug_df
        )

        # Return as downloadable CSV
        output = BytesIO()
        combined_df.to_csv(output, index=False)
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=Combined_Therapeutics_with_Targets.csv"}
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to combine targets: {e}")

@router.post("/fda-approved-drugs/")
async def fda_approved_drugs(request: ApprovedDruggableNodesRequest):
    """
    Get FDA approved drugs for a given cancer type and mapping of therapy categories to drug lists.
    Returns detailed and summary data as JSON or CSV ZIP if requested.
    """
    try:
        detailed_df, summary_df = process_fda_approved_drugs_request(
            cancer_type=request.cancer_type,
            category_to_druglist=request.fda_category_to_druglist
        )
        
        if request.response_as_csv_file:
            df_to_return = {
                'FDA_Approved_Detail': detailed_df,
                'FDA_Approved_Summary': summary_df
            }
            return create_csv_zip_response(df_to_return, "FDA_Approved_Drugs")
            
        return {
            "detail": detailed_df.to_dict(orient="records"),
            "summary": summary_df.to_dict(orient="records")
        }
    except NotFoundException as not_found_exception:
        raise HTTPException(status_code=404, detail=not_found_exception.detail)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


@router.post("/clinical-trial-drugs/")    #this one is the same as the one in STEP_08_Create_Network
async def clinical_trial_drugs(request: ClinicalTrialRequest):
    """
    Get clinical trial drugs for a given cancer type and trial phases.
    Returns detailed and summary data as JSON or CSV ZIP if requested.
    """
    try:
        detailed_df, summary_df = process_clinical_trials_drug_request(
            cancer_type=request.cancer_type,
            clinical_trial_phases=request.clinical_trial_phases     
        )
        if request.response_as_csv_file:
            df_to_return = {
                'Clinical_Trial_Detail': detailed_df,
                'Clinical_Trial_Summary': summary_df
            }
            return create_csv_zip_response(df_to_return, "Clinical_Trial_Drugs")
        return {
            "detail": detailed_df.to_dict(orient="records"),
            "summary": summary_df.to_dict(orient="records")
        }
    except NotFoundException as not_found_exception:
        raise HTTPException(status_code=404, detail=not_found_exception.detail)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


