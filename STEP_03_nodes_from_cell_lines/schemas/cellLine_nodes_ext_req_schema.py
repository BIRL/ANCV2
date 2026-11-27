from typing import List, Literal, Optional
from pydantic import BaseModel, condecimal, Field
from enums import CancerTypeEnum

# Define Pydantic model
class CancerZScoreRequest(BaseModel):
    cancer_type: CancerTypeEnum = Field(
        ...,
        description="Type of cancer to filter data by"
    )
    z_score: float = Field(
        ...,
        ge=-99.0,
        le=99.0,
        description="Z-score threshold for filtering drug sensitivity (range: -99.0 to 99.0)"
    )
    drug_list: Optional[List[str]] = Field(
        default=None,
        description="List of drugs to filter data by"
    )
    response_as_csv_file: bool = Field(
        default=False,
        description="Whether to return response as CSV file"
    )

