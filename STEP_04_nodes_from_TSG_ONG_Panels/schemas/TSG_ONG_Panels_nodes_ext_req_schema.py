from pydantic import BaseModel, Field
from typing import List, Optional
from STEP_04_nodes_from_TSG_ONG_Panels.services.enums import Signature_Gene_Types_Enum
from enums import CancerTypeEnum


class TSG_ONG_Driver_Request(BaseModel):
    cancer_type: CancerTypeEnum  # User can select one cancer type at once
    gene_types: Optional[List[Signature_Gene_Types_Enum]] = Field(
        default=[],
        description="Gene types to filter (empty for all types)"
    )
    response_as_csv_file: bool = False  # Optional: Whether to return the response as a CSV file

class Panels_Request(BaseModel): 
    cancer_type: CancerTypeEnum  # User can select one cancer type at once
    list_of_company_name: Optional[List[str]] = None  # Optional: List of company names to filter by
    response_as_csv_file: bool = False  # Optional: Whether to return the response as a CSV file

