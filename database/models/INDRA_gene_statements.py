from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class INDRAStatementBase(BaseModel):
    gene_id: int
    statements: List[dict] = Field(default_factory=list)


class INDRAStatementCreate(INDRAStatementBase):
    pass


class INDRAStatementUpdate(BaseModel):
    statements: Optional[List[dict]] = None


class INDRAStatementResponse(INDRAStatementBase):
    id: int
    created_at: datetime
    updated_at: datetime

