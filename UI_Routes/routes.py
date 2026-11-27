from typing import List
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from STEP_01_nodes_from_GDC_DEGs.schemas.GDC_DEGs_nodes_ext_req_schema import BooleanModelingProjects, DegsProjectsWithCounts
from STEP_01_nodes_from_GDC_DEGs.services.DEGs.deg_projects_search import get_projects_for_boolean_modeling, get_projects_for_degs
from STEP_02_nodes_from_therapeutics.services.Approved_drugs_and_Clinical_trials.drug_list_for_approved_drug_category import get_fda_therapies_with_related_drugs
from STEP_02_nodes_from_therapeutics.services.Approved_drugs_and_Clinical_trials.drug_list_for_trial_based_category import get_trial_based_therapies_with_related_drugs
from STEP_03_nodes_from_cell_lines.services.get_unique_drug_list_for_z_score_filter import get_unique_drug_list_for_z_score_filter
from STEP_04_nodes_from_TSG_ONG_Panels.services.enums import Signature_Gene_Types_Enum
from STEP_04_nodes_from_TSG_ONG_Panels.services.get_cancer_panel_company import get_cancer_panel_company
from STEP_05_nodes_enrichment.services.enums import EnrichrFiles, Enrichment_Library_Types_Enum, MSigDBFiles
from STEP_07_Exhautive_Boolean_Modeling.enums import BooleanModelingMethodEnum
from enums import CancerTypeEnum
from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum, ClinicalTrialPhaseEnum, RepairPathwayEnum
from STEP_08_Create_Network.services.enums import NodeSetToBeEnriched
from utilities.custom_exceptions import NotFoundException
from utilities.task_queue_service import TaskQueueService

router = APIRouter(
    prefix="/UI",
    tags=["UI Enums"]
)

task_service = TaskQueueService()

@router.get("/fetch-cancer-types/")
async def get_cancer_types():
    try:
        # Convert the CancerTypeEnum into a list of values
        cancer_types = [cancer.value for cancer in CancerTypeEnum]

        # If no cancer types are found, raise NotFoundException
        if not cancer_types:
            raise NotFoundException(detail="No cancer types found.")

        # Return the cancer types as a JSON response
        response = {"cancer_types": cancer_types}
        return JSONResponse(content=response)

    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle any unexpected errors
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")    
    
@router.get("/fda-approved-therapies/")
async def get_fda_approved_therapies(cancer_type: CancerTypeEnum = Query(..., description="Cancer type")):
    """Fetch FDA approved therapies endpoint"""
    try:
        #Loop over fda therapy enum
        therapies_with_related_drugs = get_fda_therapies_with_related_drugs(cancer_type)
        
        #Return formatted JSON response
        return JSONResponse(content=therapies_with_related_drugs)
    
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
    



    
# @router.get("/clinical-trial-phases/")
# async def get_clinical_trial_phases(cancer_type: CancerTypeEnum = Query(..., description="Cancer type")):
#     """Fetch clinical trial phases endpoint"""
#     try:
#         # Get trial based therapies with related drugs
#         trial_based_therapies_with_related_drugs = get_trial_based_therapies_with_related_drugs(cancer_type)
        
#         # Return formatted JSON response
#         return JSONResponse(content=trial_based_therapies_with_related_drugs)
    
#     except NotFoundException as e:
#         raise e
#     except Exception as e:
#         # Handle unexpected errors with 500 response
#         raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


@router.get("/clinical-trial-phases/")
async def get_clinical_trial_phases():
    """Fetch clinical trial phases endpoint"""
    try:
        # Convert enum to list of string values
        phases = [phase.value for phase in ClinicalTrialPhaseEnum]

        # Validate data presence
        if not phases:
            raise NotFoundException(detail="No clinical trial phases found.")

        # Return formatted JSON response
        return JSONResponse(content={"trial_phases": phases})
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")



        

@router.get("/repair-pathways/")
async def get_repair_pathways():
    """Fetch DNA repair pathways endpoint"""
    try:
        # Convert enum to list of string values
        pathways = [pathway.value for pathway in RepairPathwayEnum]

        # Validate data presence
        if not pathways:
            raise NotFoundException(detail="No repair pathways found.")

        # Return formatted JSON response
        return JSONResponse(content={"repair_pathways": pathways})
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

#create an endpoint that takes cancer type and z-score value and returns the unique list of cell lines based drugs
@router.get("/fetch-cell-lines-based-drugs/")
async def get_cell_lines_based_drugs(cancer_type: CancerTypeEnum = Query(..., description="Cancer type"), z_score: float = Query(..., description="Z-score value")) -> List[str]:
    """
    Fetch cell lines based drugs endpoint
    
    Args:
        cancer_type (CancerTypeEnum): The type of cancer to filter by
        z_score (float): The z-score threshold to filter by
        
    Returns:
        DrugListResponse: A JSON object containing the list of drugs under the "drugs" key
        
    Raises:
        HTTPException: If no drugs are found or if there's an error processing the request
    """
    try:
        # Get cell lines based drugs (already converted to list)
        cell_lines_based_drugs = get_unique_drug_list_for_z_score_filter(cancer_type, z_score)
    
        # Return formatted JSON response
        return JSONResponse(content={"drugs": cell_lines_based_drugs})
    
    except NotFoundException as e:
        # Return 404 with the specific error message
        raise HTTPException(status_code=404, detail=str(e.detail))
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")





@router.get("/signatures-gene-types/")
async def get_signatures_gene_types():
    """Fetch signatures gene types endpoint (TSG, ONG, Driver)"""
    try:
        # Convert enum to list of string values
        signature_genes = [gene_type.value for gene_type in Signature_Gene_Types_Enum]

        # Validate data presence
        if not signature_genes:
            raise NotFoundException(detail="No gene types found.")

        # Return formatted JSON response
        return JSONResponse(content=signature_genes)
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


@router.get("/cancer-panel-companies/")
async def get_cancer_panel_companies(cancer_type: CancerTypeEnum = Query(..., description="Cancer type")):
    """Fetch cancer panel companies endpoint"""
    try:
        # Get cancer panel companies
        cancer_panel_companies = get_cancer_panel_company(cancer_type)
    
        # Return formatted JSON response
        return JSONResponse(content=cancer_panel_companies)
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


@router.get("/enrichment-libraries/")
async def get_enrichment_libraries():
    """Fetch enrichment libraries endpoint (MSigDB, Enrichr, Both)"""
    try:
        # Convert enum to list of string values
        library_types = [lib_type.value for lib_type in Enrichment_Library_Types_Enum]

        # Validate data presence
        if not library_types:
            raise NotFoundException(detail="No library types found.")

        # Return formatted JSON response
        return JSONResponse(content=library_types)
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@router.get("/library-files/{library_type}")
async def get_library_files(library_type: Enrichment_Library_Types_Enum):
    """
    Fetch database files endpoint based on library type
    
    Args:
        library_type (LibraryType): Type of library (enrichr or msigdb)
    """
    try:
        if library_type == Enrichment_Library_Types_Enum.Enrichr:
            files = [file.value for file in EnrichrFiles]
            library_name = "Enrichr"
        else:  # MSigDB
            files = [file.value for file in MSigDBFiles]
            library_name = "MSigDB"

        # Validate data presence
        if not files:
            raise NotFoundException(detail=f"No {library_name} files found.")

        # Return formatted JSON response
        return JSONResponse(content=files)
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@router.get("/node-sets-to-enrich")
async def get_node_sets_to_enrich():
    """Fetch available node sets that can be enriched"""
    try:
        # Convert enum to list of string values
        node_sets = [node_set.value for node_set in NodeSetToBeEnriched]

        # Validate data presence
        if not node_sets:
            raise NotFoundException(detail="No node sets found.")

        # Return formatted JSON response
        return JSONResponse(content=node_sets)
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@router.get("/get-degs-project-folders/", response_model=None)
async def get_degs_project_folders(cancer_type: CancerTypeEnum = Query(..., description="The cancer type to fetch project folders for")) -> List[DegsProjectsWithCounts] | HTTPException:
    """
    Fetch DEGs project folders for a specific cancer type from Supabase storage.
    The projects are located in the GDC_PROCESSED_FILES_BASE_DIR directory.
    
    Args:
        cancer_type (CancerTypeEnum): The cancer type to fetch project folders for.
        
    Returns:
        List[ProjectWithSampleCounts]: List of project folders with their sample counts
    """
    try:
        # Call the function to list all project folders in the specified directory
        project_folders_and_metadata = get_projects_for_degs(cancer_type)

        # Validate data presence
        if not project_folders_and_metadata:
            raise NotFoundException(detail=f"No project with both normal and tumor samples found for cancer type: {cancer_type.value}")

        # Return the list directly - FastAPI will handle the serialization
        return project_folders_and_metadata

    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
    
@router.get("/boolean-modeling-projects/", response_model=None)
async def get_boolean_modeling_projects(cancer_type: CancerTypeEnum = Query(..., description="The cancer type to fetch boolean modeling projects for")) -> List[BooleanModelingProjects] | HTTPException:
    """
    Fetch boolean modeling projects for a specific cancer type from Supabase storage.
    The projects are located in the GDC_PROCESSED_FILES_BASE_DIR directory.
    """
    try:
        # Call the function to list all project folders in the specified directory
        boolean_modeling_projects = get_projects_for_boolean_modeling(cancer_type)

        # Validate data presence
        if not boolean_modeling_projects:
            raise NotFoundException(detail=f"No boolean modeling projects found for cancer type: {cancer_type.value}")

        # Return the list directly - FastAPI will handle the serialization
        return boolean_modeling_projects

    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@router.get("/boolean-modeling-methods/")
async def get_boolean_modeling_methods():
    """Fetch available boolean modeling methods"""
    try:
        # Convert enum to list of string values
        methods = [method.value for method in BooleanModelingMethodEnum]

        # Validate data presence
        if not methods:
            raise NotFoundException(detail="No boolean modeling methods found.")

        # Return formatted JSON response
        return JSONResponse(content=methods)
    
    except NotFoundException as e:
        raise e
    except Exception as e:
        # Handle unexpected errors with 500 response
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
