from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# Schema for creating a new GeneProtein relationship
class GeneProteinCreate(BaseModel):
    gene_id: int
    protein_id: int


# Schema for reading (output) a GeneProtein relationship
class GeneProteinRead(BaseModel):
    gene_id: int
    protein_id: int
    created_at: datetime
    updated_at: datetime
