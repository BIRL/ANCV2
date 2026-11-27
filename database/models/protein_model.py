from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# Schema for creating a new protein
class ProteinCreate(BaseModel):
    """
    Pydantic model for creating a new protein entry.
    Contains the essential fields needed when creating a protein record.
    """
    name: str  # The primary name/symbol of the protein
    uniprot_primary_id: str  # The main UniProt identifier for the protein
    uniprot_secondary_ids: Optional[List[str]] = None  # Additional UniProt IDs associated with this protein
    alternate_names: Optional[List[str]] = None  # Alternative names or symbols for the protein


# Schema for updating an existing protein
class ProteinUpdate(BaseModel):
    """
    Pydantic model for updating an existing protein entry.
    All fields are optional since updates may modify only specific fields.
    """
    name: Optional[str] = None  # Updated protein name
    uniprot_primary_id: Optional[str] = None  # Updated primary UniProt ID
    uniprot_secondary_ids: Optional[List[str]] = None  # Updated list of secondary UniProt IDs
    alternate_names: Optional[List[str]] = None  # Updated list of alternate names


# Schema for reading (output) a protein
class ProteinRead(BaseModel):
    """
    Pydantic model for reading/returning protein data.
    Includes all fields from create schema plus system-generated fields.
    """
    id: int  # Database primary key
    created_at: datetime  # Timestamp when the protein record was created
    updated_at: datetime  # Timestamp when the protein record was last updated
    name: str  # The primary name/symbol of the protein
    uniprot_primary_id: str  # The main UniProt identifier for the protein
    uniprot_secondary_ids: Optional[List[str]] = None  # Additional UniProt IDs associated with this protein
    alternate_names: Optional[List[str]] = None  # Alternative names or symbols for the protein
