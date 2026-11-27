from pydantic import BaseModel, Field
from typing import Optional, List
from enums import CancerTypeEnum


class DEGRequest(BaseModel):
    cancer_type: CancerTypeEnum
    project_id: List[str]
    min_log2FoldChange: Optional[float] = Field(-2.0, description="Minimum log2 fold change")
    max_log2FoldChange: Optional[float] = Field(2.0, description="Maximum log2 fold change")
    pvalue: Optional[float] = Field(0.05, description="p-value threshold")
    response_as_csv_file: bool = False

    
class MutationalFrequencyRequest(BaseModel):
    cancer_type: CancerTypeEnum  # User can only select one cancer type at once
    response_as_csv_file: bool = False  # Optional: Whether to return the response as a CSV file


class DESeq2AnalysisRequest(BaseModel):
    """
    Request model for DESeq2 analysis of a specific cancer type.
    
    Attributes:
        cancer_type (List[CancerTypeEnum]): The type of cancer to analyze
    """
    cancer_type: List[CancerTypeEnum]

class ProcessTsvFilesRequest(BaseModel):
    """
    Request model for processing TSV files for a specific cancer type.
    
    Attributes:
        cancer_types (List[CancerTypeEnum]): The types of cancer to process
    """
    cancer_types: List[CancerTypeEnum]  # Changed from single cancer_type to list of cancer_types


class DegsProjectsWithCounts(BaseModel):
    project_id: str
    tumor_samples: int
    normal_samples: int


class BooleanModelingProjects(BaseModel):
    project_id: str
    tumor_samples: int
