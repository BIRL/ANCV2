from fastapi import APIRouter, HTTPException

from Gene_Naming_UniProt.uniprot_search_service import start_uniprot_naming_service


# Define the router for therapeutically targetable nodes
router = APIRouter(prefix="/Uniprot_Gene_Naming", tags=["Uniprot Naming"])


@router.post("/fetch_and_save_uniprot_names/")
async def fetch_and_save_uniprot_names():
    """API endpoint to fetch mutational frequency data for all cancer types."""
    try:
        await start_uniprot_naming_service()
    except HTTPException as e:
        # Handle specific HTTP exceptions raised in the fetch_all_mutational_frequencies function
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        # Handle any other exceptions
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")
