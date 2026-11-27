from fastapi import APIRouter, File, UploadFile, HTTPException
from io import StringIO
import pandas as pd
from datetime import datetime

from STEP_06_nodes_connectivity.services.Data_Update_Functions.Update_Ominpath_data import  concatenate_dataframes, fetch_and_save_omnipath_data, process_omnipath_data
from STEP_06_nodes_connectivity.services.dijkstra import find_edges_with_dijkstra
from STEP_06_nodes_connectivity.services.get_nodes_connectivity import get_nodes_connectivity
from database.models.mapped_edge_model import MappedEdgeRead
from file_paths_enum import file_paths
from STEP_06_nodes_connectivity.services.Data_Update_Functions.Update_Signor_data import concatenate_signor_to_interactions, fetch_signor_pathway_data, process_and_filter_signor_data
from STEP_06_nodes_connectivity.services.Data_Update_Functions.Update_TRRUST_data import concatenate_trrust_dataframes, process_trrust_data
from STEP_06_nodes_connectivity.services.Data_Update_Functions.update_INDRA_data_all_genes import acquire_all_gene_data_from_INDRA
from STEP_06_nodes_connectivity.services.Data_Update_Functions.update_INDRA_data_new_genes_only_v1 import acquire_new_gene_data_from_indra
from STEP_06_nodes_connectivity.services.utils import check_files_uploaded, convert_uploadfile_to_dataframe, validate_file_type_and_size
from STEP_06_nodes_connectivity.services.utils import create_zip_response
from utils import convert_uploaded_tsv_to_csv

router = APIRouter(
    prefix="/nodes_connectivity",   
    tags=["Connecting Nodes"]
)

@router.post("/indirect_edges/")
async def indirect_edges(mapped_edges_file: UploadFile, edges_to_search: UploadFile, response_as_csv_file: bool = False):
    """
    Process connectivity between previously mapped genes.
    
    Args:
        mapped_genes_file (UploadFile): The Mapped_Genes_File.csv file generated from STEP_01's nodes_name_mapping endpoint
        response_as_csv_file (bool): Whether to return response as CSV
        
    Returns:
        Connectivity information between the mapped genes
    """
    try:
        print("[Route] /dijkstra_connectivity/\n")

        # Validate file type
        validate_file_type_and_size(mapped_edges_file, ["csv"], 250 * 1024 * 1024)  # 250MB limit
        validate_file_type_and_size(edges_to_search, ["csv"], 250 * 1024 * 1024)  # 250MB limit

        #read the mapped edges file as list of rows in csv file
        mapped_edges_list = pd.read_csv(mapped_edges_file.file).to_dict('records')

        nodes_to_search_list = pd.read_csv(edges_to_search.file).to_dict('records')
        
        # Validate and convert the mapped genes using helper function
        # list_of_genes_obj = validate_and_convert_mapped_genes_objs(mapped_genes_df)
        
        # if not list_of_genes_obj:
        #     raise HTTPException(
        #         status_code=400,
        #         detail="No valid mapped genes found in the file. Please ensure you're uploading the correct Mapped_Genes_File.csv from STEP_01."
        #     )

        
        #find the shortest path between the start and end nodes
        edges_found = find_edges_with_dijkstra(mapped_edges_list, nodes_to_search_list)
        
   

        # Only create response if connectivity was found
        
        if response_as_csv_file:
            return create_zip_response({
                "Mapped_Edges": edges_found,

            }, "Node_Interactions_Dijkstra")

        return
        

    except Exception as e:
     raise HTTPException(
            status_code=500, 
            detail=f"An error occurred while processing the mapped genes: {str(e)}"
        )

@router.post("/get_nodes_connectivity/")
async def get_nodes_connectivity_endpoint(mapped_nodes_file: UploadFile = File(...), response_as_csv_file: bool = False):
    """
    Process connectivity between previously mapped genes.
    
    Args:
        mapped_genes_file (UploadFile): The Mapped_Genes_File.csv file generated from STEP_01's nodes_name_mapping endpoint
        response_as_csv_file (bool): Whether to return response as CSV
        
    Returns:
        Connectivity information between the mapped genes
    """
    try:
        # Validate file type
        validate_file_type_and_size(mapped_nodes_file, ["csv"], 250 * 1024 * 1024)  # 250MB limit
        
        # Read the mapped genes file
        file_content = await mapped_nodes_file.read()
        mapped_nodes_df = pd.read_csv(StringIO(file_content.decode("utf-8")))
       
        # Get connectivity directly using the list of GeneRead objects
        edges_found, summary_df, staictics_df = get_nodes_connectivity(mapped_nodes_df)
        
        # If no connectivity found, return early with just a message
        if edges_found.empty:
            return {
                "message": "No connectivity found between the provided genes.",
                "summary_results": []
            }
        
       
        # Only create response if connectivity was found
        if response_as_csv_file:
            return create_zip_response({
                "Mapped_Edges": edges_found,
                "Summary_Results": summary_df, 
                "Mapping_Statistics": staictics_df
            }, "Node_Interactions")

        return {
            "mapped_edges": edges_found.to_dict('records'),
            "summary_results": summary_df.to_dict('records'),
            "mapping_statistics": staictics_df.to_dict('records')
        }

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"An error occurred while processing the mapped genes: {str(e)}"
        )

@router.post("/Update_all_data_from_INDRA/")
async def Remove_previous_data_and_Update_INDRA(gene_list: UploadFile | None = None):
    """
    Update data files from INDRA.

    This endpoint allows you to upload a gene list file in CSV format and 
    processes the gene list to fetch data from INDRA.

    Args:
        gene_list (UploadFile | None, optional): Gene list file to process.

    Returns:
        dict: A message indicating the status of file uploads and processing.

    Raises:
        HTTPException: If no file is uploaded or if validation fails, a 400 error with the message is raised.
    """

    file_updated = []  # List to track which files have been successfully updated

    # Check if no files were uploaded
    try:
        check_files_uploaded(gene_list)

        # Validate the file type and size (expects .csv files up to 250 MB)
        validate_file_type_and_size(gene_list, "csv", 250 * 1024 * 1024)

        # Convert the uploaded file to a DataFrame
        gene_list_df = convert_uploadfile_to_dataframe(gene_list)

        # Process the gene list to fetch data from INDRA
        acquire_all_gene_data_from_INDRA(gene_list_df)

        # Return a message indicating the success of the operations
        return {"message": "\n".join(file_updated)}

    except HTTPException as http_err:
        raise HTTPException(status_code=http_err.status_code, detail=http_err.detail)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
    
@router.post("/Update_new_genes_data_from_INDRA/")
async def update_new_genes_data_from_INDRA(gene_list: UploadFile | None = None):
    """
    Endpoint to update the concatenated interactions data file with new gene data from INDRA.

    This endpoint allows you to upload a CSV file containing a list of genes.
    It processes the gene list and fetches new data from INDRA, updating the concatenated interactions file.

    Args:
        gene_list (UploadFile | None, optional): Gene list file in CSV format.

    Returns:
        dict: A message indicating the status of the file upload and INDRA data update.

    Raises:
        HTTPException: If no file is uploaded, file validation fails, or an unexpected error occurs.
    """
    try:
        file_updated = []  # List to track the status of the file update

        # Check if the gene list file is uploaded
        if gene_list is None:
            raise HTTPException(status_code=400, detail="No gene list file uploaded. Please upload a CSV file.")

        # Validate the file type and size (expects .csv files up to 250 MB)
        validate_file_type_and_size(gene_list, ["csv"], 250 * 1024 * 1024)

        # Convert the uploaded CSV file to a DataFrame
        gene_list_df = convert_uploadfile_to_dataframe(gene_list)

        # Check if the DataFrame has the required 'Node List' column
        if 'Node List' not in gene_list_df.columns:
            raise HTTPException(status_code=400, detail="'Node List' column not found in the uploaded file.")

        # Process the gene list to fetch data from INDRA and update the concatenated interactions file
        acquire_new_gene_data_from_indra(gene_list_df)

        # Update the status list
        file_updated.append("INDRA data successfully fetched and concatenated for new genes.")

        # Return a success message
        return {"message": "File processed successfully.", "status": "\n".join(file_updated)}

    except HTTPException as http_err:
        raise HTTPException(status_code=http_err.status_code, detail=http_err.detail)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")

@router.post("/Update_Signor_data/")
async def Update_Signor_data():
    """
    Endpoint to fetch pathway data from the SIGNOR API, process it, and update the concatenated interactions data.

    Returns:
        dict: A message indicating the status of the fetch and process operations.
    """
    try:
        # Step 1: Fetch the SIGNOR data and return as a DataFrame
        signor_raw_df = fetch_signor_pathway_data()
        
        # Step 2: Process the fetched SIGNOR DataFrame
        signor_processed_df = process_and_filter_signor_data(signor_raw_df)
        
        # Step 3: Concatenate the processed SIGNOR DataFrame with the existing concatenated file
        concatenate_signor_to_interactions(signor_processed_df)
        
        print("SIGNOR data update completed successfully.")
        return {"message": "SIGNOR data fetched, processed, and concatenated successfully."}
    
    except HTTPException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@router.post("/Update_and_process_omnipath_data/")
async def fetch_and_process_omnipath_data():
    """
    Endpoint to fetch data from the Omnipath API, process it, and concatenate with existing data.

    Returns:
        dict: A message indicating the status of the fetch and process operations.
    """
    try:
        # Step 1: Fetch the Omnipath data (raw DataFrame)
        omnipath_df = fetch_and_save_omnipath_data()

        # Step 2: Process the Omnipath data
        processed_omnipath_df = process_omnipath_data(omnipath_df)

        # Step 3: Concatenate the processed Omnipath DataFrame with the existing concatenated DataFrame
        concatenate_dataframes(processed_omnipath_df)

        return {
            "message": "Omnipath data fetched, processed, and concatenated successfully.",
            "processed_data_preview": processed_omnipath_df.head().to_dict()  # Optional preview of the processed data
        }

    except HTTPException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}" )

@router.post("/Update_and_process_TRRUST_data/")
async def upload_and_process_TRRUST_data(TRRUST_file: UploadFile = File(...)):
    """
    Endpoint to upload a TRRUST file, process it, and update the concatenated interactions DataFrame.

    Args:
        TRRUST_file (UploadFile): The uploaded TSV file from the user.

    Returns:
        dict: A message indicating the status of the operation.
    """
    try:
        # Validate the file type and size (expects .tsv files up to 250 MB)
        validate_file_type_and_size(TRRUST_file, ["tsv"], 250 * 1024 * 1024)

        # Define the file save location for the initial CSV file after conversion
        csv_output_path = file_paths["TRRUST_data_file"]

        # Convert the uploaded TSV file to CSV format and save it
        convert_uploaded_tsv_to_csv(TRRUST_file, csv_output_path)

        # Process the converted CSV data and get the processed DataFrame
        processed_trrust_df = process_trrust_data(csv_output_path)

        # Concatenate the processed TRRUST DataFrame with the existing concatenated interactions DataFrame
        concatenate_trrust_dataframes(processed_trrust_df)

        return {"message": "TRRUST file uploaded, processed, and concatenated successfully."}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload, process, and update TRRUST data: {str(e)}")

