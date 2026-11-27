from pydantic import BaseModel, Field, field_validator
from typing import Dict, List, Any
from STEP_05_nodes_enrichment.services.enums import Enrichment_Library_Types_Enum

class ORARequestModel(BaseModel):
    minGSSize: int = Field(10, description="Minimum gene set size for ORA (default: 10). Must be greater than 0.")
    maxGSSize: int = Field(500, description="Maximum gene set size for ORA (default: 500). Must be greater than minGSSize.")
    library_type: Enrichment_Library_Types_Enum = Field(..., description="Type of enrichment library to use")
    library_files: List[str] = Field(..., description="List of library files")
    padjust_threshold: float = Field(0.05, description="Adjusted p-value threshold for filtering results")
    response_as_csv_file: bool = Field(False, description="Return results as a CSV file (default: False).")

    # Field validator for minGSSize and maxGSSize
    @field_validator("minGSSize", "maxGSSize")
    def validate_gene_set_size(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("minGSSize and maxGSSize must be greater than 0.")
        return value

    # Field validator to check that maxGSSize is greater than or equal to minGSSize
    @field_validator("maxGSSize")
    def check_gene_set_size_range(cls, value: int, values: dict) -> int:
        minGSSize = values.get("minGSSize")
        if minGSSize is not None and value < minGSSize:
            raise ValueError("maxGSSize must be greater than or equal to minGSSize.")
        return value
    

class ORAResponseModel(BaseModel):
    detailed_enrichment_results: Dict[str, List[Dict[str, Any]]]
    detailed_pathway_info: List[Dict[str, Any]]
    summary_enrichment: List[Dict[str, Any]]
