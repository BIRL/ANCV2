from typing import Optional
from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from STEP_03_nodes_from_cell_lines.services.Update_Cell_Lines_Drug_Targets import combine_therapeutic_targets_from_dfs
from STEP_03_nodes_from_cell_lines.services.processing_drug_names import process_drug_names
from file_paths_enum import file_paths
from utils import convert_uploadfile_to_dataframe, create_csv_zip_response, dataframe_to_json_response, validate_file_type_and_size, save_uploaded_file_as_csv, check_files_uploaded

from STEP_03_nodes_from_cell_lines.services.Cell_lines_nodes_extraction import get_cell_line_nodes
from STEP_03_nodes_from_cell_lines.schemas.cellLine_nodes_ext_req_schema import CancerZScoreRequest
from STEP_03_nodes_from_cell_lines.services.Update_GDSC_and_Drug_Files import process_gdsc_and_drug_files
from STEP_03_nodes_from_cell_lines.services.Update_PanDrugs_Data import get_pandrug_targets
from STEP_03_nodes_from_cell_lines.services.Update_TTD_Data import process_txt_file, map_ttd_targets_to_drugs_cell_lines
from STEP_03_nodes_from_cell_lines.services.Update_DrugBank_Data import map_drugbank_targets_to_drugs_cell_lines

import pandas as pd
from io import BytesIO
from zipfile import ZipFile
from fastapi.responses import StreamingResponse
import re
import json


router = APIRouter(
    prefix="/cell_line_nodes",
    tags=["Nodes from Cell Lines"]
)


# Define the FastAPI endpoint using the Pydantic model
@router.post("/get_nodes_from_cell_lines/")
async def extract_nodes_from_cell_lines(request: CancerZScoreRequest):
    """
    Extract unique nodes from cell lines based on cancer type and Z-score filtering.

    Args:
        request (CancerZScoreRequest): The request object containing `cancer_type`, `z_score`, and `response_as_csv`.

    Returns:
        JSONResponse or StreamingResponse: A JSON response or downloadable CSV file, depending on `response_as_csv`.

    Raises:
        HTTPException: If any error occurs during the process, a `500` error with the error message is returned.
    """
    try:
        # Step 1: Call the function to get the summary and detailed results
        detailed_results_df, summary_df = get_cell_line_nodes(request.cancer_type, request.z_score)
        
        # Step 2: Prepare the data frames to return as CSV files
        df_to_return_as_csv_files = {
            "Detailed_Cell_Line_Nodes": detailed_results_df,
            "Summary_Cell_Line_Nodes": summary_df
        }

        # Step 3: Check if the response should be returned as a CSV file
        if request.response_as_csv_file:
            # Return zipped files containing the CSVs for both detailed and summary data
            return create_csv_zip_response(df_to_return_as_csv_files, "Cell_Line_Nodes")

        # Step 4: Convert both DataFrames to JSON format
        detailed_json = detailed_results_df.to_dict('records')
        summary_json = summary_df.to_dict('records')

        # Prepare the JSON response object
        response = {
            'detail': detailed_json,
            'summary': summary_json
        }

        # Step 5: Return the JSON response with detailed and summary data
        return JSONResponse(content=response)

    except Exception as e:
        # Step 6: Handle any exceptions that occur during the process and raise an HTTP exception with the error message
        raise HTTPException(status_code=500, detail=f"An error occurred during processing: {str(e)}")



@router.post("/Update_GDSC_and_Cancer_mapping_files/")
async def Update_GDSC(
    gdsc1: UploadFile | str = None,
    gdsc2: UploadFile | str = None,
    gdsc_cell_line:UploadFile | str = None,
    cancer_types: UploadFile | str = None,
):
    
    """
    Update GDSC and Cancer Mapping Files.

    This endpoint allows you to upload four specific files: GDSC1, GDSC2, GDSC Cell Line, and Cancer Types.
    The uploaded files are validated, saved to predefined locations, and used to process the GDSC and drug data.

    Args:
        gdsc1 (UploadFile | str, optional): GDSC1 data file in .xlsx format.
        gdsc2 (UploadFile | str, optional): GDSC2 data file in .xlsx format.
        gdsc_cell_line (UploadFile | str, optional): GDSC Cell Line data file in .csv format.
        cancer_types (UploadFile | str, optional): Cancer Types mapping file in .csv format.

    Returns:
        dict: A message indicating the status of file uploads and processing.

    Raises:
        HTTPException: If no files are uploaded or if validation fails, a 400 error with the message is raised.
    """
   
    files_updated = [] # List to track which files have been successfully updated

    # Check if no files were uploaded
    check_files_uploaded(gdsc1, gdsc2, gdsc_cell_line, cancer_types)

    # Check if the GDSC1 file is uploaded
    if gdsc1:
        # Validate the file type and size (expects .xlsx files up to 250 MB)
        validate_file_type_and_size(gdsc1, "xlsx", 250*1024*1024 )

        # Define the file save location for GDSC1
        file_location = file_paths["gdsc1"]

        # Save the file to the defined location
        save_uploaded_file_as_csv(file_location, gdsc1)

        # Record the update in the files_updated list
        files_updated.append(f"{gdsc1.filename} updated at location: {file_location}")

    if gdsc2:
        # Validate the file type and size (expects .xlsx files up to 250 MB)
        validate_file_type_and_size(gdsc2, "xlsx", 250*1024*1024 )

        # Define the file save location for GDSC1
        file_location = file_paths["gdsc2"]

        # Save the file to the defined location
        save_uploaded_file_as_csv(file_location, gdsc2)

        # Record the update in the files_updated list
        files_updated.append(f"{gdsc2.filename} updated at location: {file_location}")

    if gdsc_cell_line:
        # Validate the file type and size (expects .xlsx files up to 250 MB)
        validate_file_type_and_size(gdsc_cell_line, "csv", 250*1024*1024 )

        # Define the file save location for GDSC1
        file_location = file_paths["cell_lines_file"]

        # Save the file to the defined location
        save_uploaded_file_as_csv(file_location, gdsc_cell_line)

        # Record the update in the files_updated list
        files_updated.append(f"{gdsc_cell_line.filename} updated at location: {file_location}")
  
    if cancer_types:
        # Validate the file type and size (expects .xlsx files up to 250 MB)
        validate_file_type_and_size(cancer_types, "csv", 250*1024*1024 )

        # Define the file save location for GDSC1
        file_location = file_paths["cancer_mapping"]

        # Save the file to the defined location
        save_uploaded_file_as_csv(file_location, cancer_types)

        # Record the update in the files_updated list
        files_updated.append(f"{cancer_types.filename} updated at location: {file_location}")
    
    #process the gdsc_processed_data file and processed_drugs_data file
    process_gdsc_and_drug_files()
    return {"message": "\n".join(files_updated)}


    


    


# POST Endpoint to upload DrugBank files and process them
@router.post("/Update_Cell_Lines_File_with_Drugbank_targets/")
async def process_Cell_Lines_File_and_get_DrugBank_targets(
    cell_lines_data: UploadFile = File(..., description="CSV drug file"),
    carrier_polypeptide: UploadFile = File(..., description="DrugBank carrier polypeptide CSV"),
    enzyme_polypeptide: UploadFile = File(..., description="DrugBank enzyme polypeptide CSV"),
    target_polypeptide: UploadFile = File(..., description="DrugBank target polypeptide CSV"),
    transporter_polypeptide: UploadFile = File(..., description="DrugBank transporter polypeptide CSV"),
    drugbank_vocab_file: UploadFile = File(..., description="DrugBank vocabulary CSV")
):
    """
    Upload and validate a cell lines data file and 5 DrugBank files,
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
        check_files_uploaded(cell_lines_data)
        validate_file_type_and_size(cell_lines_data, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(cell_lines_data)
        processed_drug_df = process_drug_names(drug_df)  # Ensure this function is imported

        # --- 3. Map DrugBank targets to drugs ---
        processed_drug_df = map_drugbank_targets_to_drugs_cell_lines(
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


@router.post("/Update_Cell_Lines_File_with_PanDrugs_targets/", response_class=StreamingResponse)
async def process_cell_lines_file_and_get_PanDrugs_targets(
    cell_lines_data: UploadFile = File(..., description="CSV drug file with 'Drug Name' column"),
    response_as_file: bool = False
):
    """
    Process uploaded drug CSV file with 'Drug Name' column.
    Returns processed output either as downloadable CSV file (if `response_as_file=True`) or JSON.
    Only returns columns: 'Drug Name', 'Processed Drug Name', 'Drug Targets PanDrugs'.
    """
    try:
        check_files_uploaded(cell_lines_data)
        validate_file_type_and_size(cell_lines_data, "csv", 250 * 1024 * 1024)
        drug_df = pd.read_csv(cell_lines_data.file)

        # Process with PanDrugs logic
        processed_df, pandrugs_results_dict, pandrugs_raw_json_dict = get_pandrug_targets(drug_df)
        # Only keep the three columns
        processed_df = processed_df[["Drug Name", "Processed Drug Name", "Drug Targets PanDrugs"]].drop_duplicates().reset_index(drop=True)

        if response_as_file:
            buffer = BytesIO()
            with ZipFile(buffer, "w") as zip_file:
                # 1. Processed drug names CSV (only three columns)
                csv_buffer1 = BytesIO()
                processed_df.to_csv(csv_buffer1, index=False)
                csv_buffer1.seek(0)
                zip_file.writestr("PanDrug_Targets.csv", csv_buffer1.read())
                # 2. All PanDrugs JSONs as individual files in a folder
                for drug, raw_json in pandrugs_raw_json_dict.items():
                    safe_drug = re.sub(r'[^a-zA-Z0-9_.-]', '_', str(drug))
                    json_bytes = json.dumps(raw_json, indent=2).encode("utf-8")
                    zip_file.writestr(f"pandrugs_json/{safe_drug}.json", json_bytes)
            buffer.seek(0)
            return StreamingResponse(buffer, media_type="application/zip", headers={
                "Content-Disposition": "attachment; filename=Processed_Drug_Data.zip"
            })
        # For JSON response, only return the three columns
        return {
            "message": "Drug names processed successfully.",
            "processed_data": processed_df.to_dict(orient="records"),
            "pandrugs_raw_json": pandrugs_raw_json_dict
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during processing: {str(e)}")


@router.post("/Update_Cell_Lines_File_with_TTD_targets/")
async def process_cell_lines_file_and_get_TTD_targets(
    cell_lines_data: UploadFile = File(..., description="CSV drug file"),
    ttd_raw_file: UploadFile = File(..., description="Raw TTD .txt file")
):
    """
    Upload and validate a cell lines drug file and TTD raw file,
    convert both to DataFrames, and map TTD targets onto drugs.
    Returns a ZIP with:
    - Processed drug DataFrame (CSV, with targets column if added)
    - Processed TTD DataFrame (CSV)
    """
    import tempfile
    from fastapi.responses import StreamingResponse
    from io import BytesIO
    from zipfile import ZipFile
    import pandas as pd
    try:
        # --- 1. Validate and read TTD raw file ---
        check_files_uploaded(ttd_raw_file)
        validate_file_type_and_size(ttd_raw_file, "txt", 250 * 1024 * 1024)
        ttd_content = await ttd_raw_file.read()
        with tempfile.NamedTemporaryFile(delete=False, mode="wb", suffix=".txt") as tmp_ttd:
            tmp_ttd.write(ttd_content)
            tmp_ttd_path = tmp_ttd.name
        ttd_df = process_txt_file(tmp_ttd_path)

        # --- 2. Validate and read cell lines drug file ---
        check_files_uploaded(cell_lines_data)
        validate_file_type_and_size(cell_lines_data, "csv", 250 * 1024 * 1024)
        drug_df = convert_uploadfile_to_dataframe(cell_lines_data)
        processed_drug_df = process_drug_names(drug_df)

        # --- 3. Map TTD targets to drugs ---
        processed_drug_df = map_ttd_targets_to_drugs_cell_lines(processed_drug_df, ttd_df)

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
            headers={"Content-Disposition": "attachment; filename=Processed_Cell_Lines_Drug_and_TTD_Data.zip"}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing TTD/drug files: {e}")




@router.post("/Update_Therapeutics_File_with_Targets/")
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