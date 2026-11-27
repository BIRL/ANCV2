from pydantic import BaseModel
from typing import Optional, List


# Schema for creating a new gene
class GeneCreate(BaseModel):
    name: str
    uniprot_name: str
    ensemble_id: Optional[str] = None
    alternative_names: Optional[List[str]] = None


# Schema for updating an existing gene
class GeneUpdate(BaseModel):
    name: Optional[str] = None
    uniprot_name: str
    ensemble_id: Optional[str] = None
    alternative_names: Optional[List[str]] = None


# Schema for reading (output) a gene
class GeneRead(BaseModel):
    id: int
    name: str
    uniprot_name: str
    ensemble_id: Optional[str] = None
    alternative_names: Optional[List[str]] = None

    def __hash__(self):
        """
        Make the model hashable using its unique identifier.
        """
        return hash(self.id)

    def __eq__(self, other):
        """
        Define equality based on the unique identifier.
        """
        if not isinstance(other, GeneRead):
            return False
        return self.id == other.id

class GeneModel(GeneRead):
    pass



