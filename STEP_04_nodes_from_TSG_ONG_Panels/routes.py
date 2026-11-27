from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from utils import create_csv_zip_response 
from file_paths_enum import file_paths 
from STEP_04_nodes_from_TSG_ONG_Panels.schemas.TSG_ONG_Panels_nodes_ext_req_schema import Panels_Request, TSG_ONG_Driver_Request
from STEP_04_nodes_from_TSG_ONG_Panels.services.get_cancer_specific_TSG_ONG import process_tsg_ong_driver_genes
from STEP_04_nodes_from_TSG_ONG_Panels.services.get_cancer_specific_panels import get_cancer_specific_panels
from utilities.custom_exceptions import NotFoundException

router = APIRouter(
    prefix="/nodes_TSG_ONG_driver",
    tags=["Nodes from TSG-ONG-Driver-Panels"]
)

@router.post("/process-tsg-ong/")
async def get_tsg_ong_driver_genes(request: TSG_ONG_Driver_Request):
    """
    API to process TSG, ONG, and Driver genes based on user input.

    Args:
    - request (TSG_ONG_Driver_Request): User input containing cancer type and gene type.
    
    Returns:
    - JSONResponse or CSV file response.
    """
    try:
        # Attempt to process the data
        try:
            detailed_df, summary_df = process_tsg_ong_driver_genes(request.cancer_type, request.gene_types)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error processing TSG, ONG, and Driver genes: {str(e)}")

        # Prepare DataFrames for response
        df_to_return_as_csv_files = {
            "Detailed_TSG_ONG_Driver_Nodes": detailed_df,
            "Summary_TSG_ONG_Driver_Nodes": summary_df
        }

        # Check if the user requested the output as a CSV
        if request.response_as_csv_file:
            try:
                return create_csv_zip_response(df_to_return_as_csv_files, "TSG_ONG_Driver_Nodes")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Error creating zip response: {str(e)}")

        # Prepare JSON response
        try:
            response = {
                'detail': detailed_df.to_dict(orient='records'),
                'summary': summary_df.to_dict(orient='records')
            }
            return response
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error preparing JSON response: {str(e)}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred during processing: {str(e)}")


@router.post("/process-panels/")
async def get_panel_genes(request: Panels_Request):
    """
    API endpoint to process cancer panels based on user input.
    
    This endpoint retrieves and processes cancer panel data for a specific cancer type.
    It can return the data either as JSON or as CSV files in a zip archive.
    
    Args:
        request (Panels_Request): Request object containing:
            - cancer_type (CancerTypeEnum): The cancer type to get panels for
            - response_as_csv_file (bool): Whether to return response as CSV files
            
    Returns:
        Union[JSONResponse, StreamingResponse]: Either:
            - JSON containing detailed and summary panel data
            - ZIP file containing CSV files for detailed and summary data
            
    Raises:
        HTTPException: For various error conditions:
            - 404: If no panels found for cancer type
            - 400: For invalid input parameters
            - 500: For unexpected processing errors
    """
    try:
        # Get the panel data
        detailed_df, summary_df = get_cancer_specific_panels(request.cancer_type, request.list_of_company_name)
        
        # Ensure DataFrames are not empty
        if detailed_df.empty or summary_df.empty:
            raise NotFoundException(detail=f"No panel data found for cancer type: {request.cancer_type.value} and company name: {request.list_of_company_name}")

        # Prepare DataFrames for response
        df_to_return_as_csv_files = {
            "Detailed_Cancer_Panels": detailed_df,
            "Summary_Cancer_Panels": summary_df
        }

        # Return CSV files if requested
        if request.response_as_csv_file:
            return create_csv_zip_response(df_to_return_as_csv_files, "Cancer_Panels")

        # Prepare JSON response
        response = {
            'detail': detailed_df.to_dict(orient='records'),
            'summary': summary_df.to_dict(orient='records')
        }

        return JSONResponse(content=response)

    except NotFoundException as nf:
        raise HTTPException(status_code=404, detail=str(nf))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        # Log the error here if you have logging set up
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing cancer panels: {str(e)}"
        )
