from typing import List, Optional
import time
from functools import wraps
from database.models.protein_model import ProteinCreate, ProteinUpdate, ProteinRead
from fastapi import HTTPException


def retry_on_error(max_retries=3, delay=1):
    """
    Generic decorator to retry functions on any error.
    
    :param max_retries: Maximum number of retry attempts
    :param delay: Initial delay between retries in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        sleep_time = delay * (2 ** attempt)  # Exponential backoff
                        print(f"Error in {func.__name__}, retrying in {sleep_time}s (attempt {attempt + 1}/{max_retries}): {str(e)}")
                        time.sleep(sleep_time)
                        continue
                    else:
                        # Last attempt failed, break and raise the exception
                        break
            
            # If we get here, all retries failed
            raise HTTPException(
                status_code=500,
                detail=f"Error in {func.__name__}: {str(last_exception)} (after {max_retries} attempts)"
            )
        return wrapper
    return decorator


class ProteinRepository:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        self.table = "protein"

    @retry_on_error()
    def create_protein(self, protein_data: ProteinCreate) -> Optional[ProteinRead]:
        """
        Insert a new protein into the table.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .insert(protein_data.model_dump())
                .execute()
            )
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error creating protein: {str(e)}"
            )

    @retry_on_error()
    def get_protein_by_id(self, protein_id: int) -> Optional[ProteinRead]:
        """
        Retrieve a protein by its ID.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("id", protein_id)
                .execute()
            )
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching protein by ID: {str(e)}"
            )

    @retry_on_error()
    def get_protein_by_name(self, protein_name: str, case_sensitive: bool = False) -> Optional[ProteinRead]:
        """
        Retrieve a protein by its name.
        
        :param protein_name: Name of the protein to search for
        :param case_sensitive: If True, performs exact match. If False, performs case-insensitive match (default)
        """
        try:
            query = self.supabase.table(self.table).select("*")
            if case_sensitive:
                query = query.eq("name", protein_name)
            else:
                query = query.ilike("name", protein_name)
                
            response = query.execute()
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching protein by name: {str(e)}"
            )
        
    @retry_on_error()
    def get_protein_by_uniprot_primary_id(self, protein_uniprot_primary_id: str, case_sensitive: bool = False) -> Optional[ProteinRead]:
        """
        Retrieve a protein by its UniProt primary ID.
        
        :param protein_uniprot_primary_id: UniProt primary ID of the protein to search for
        :param case_sensitive: If True, performs exact match. If False, performs case-insensitive match (default)
        """
        try:
            query = self.supabase.table(self.table).select("*")
            if case_sensitive:
                query = query.eq("uniprot_primary_id", protein_uniprot_primary_id)
            else:
                query = query.ilike("uniprot_primary_id", protein_uniprot_primary_id)
                
            response = query.execute()
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching protein by UniProt primary ID: {str(e)}"
            )

    @retry_on_error()
    def get_protein_by_secondary_id(self, protein_secondary_id: str, case_sensitive: bool = False) -> Optional[ProteinRead]:
        """
        Retrieve a protein by its secondary ID.
        
        :param protein_secondary_id: Secondary ID to search for
        :param case_sensitive: If True, performs exact match. If False, converts query to uppercase (default)
        """
        try:
            query = self.supabase.table(self.table).select("*")
            if case_sensitive:
                query = query.contains("uniprot_secondary_ids", [protein_secondary_id])
            else:
                # Convert query to uppercase since DB data is uppercase
                query = query.contains("uniprot_secondary_ids", [protein_secondary_id.upper()])
            
            response = query.execute()
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching protein by secondary ID: {str(e)}"
            )

    @retry_on_error()
    def get_protein_by_alt_names(self, protein_alt_names: str, case_sensitive: bool = False) -> Optional[ProteinRead]:
        """
        Retrieve a protein by its alternative name.
        
        :param protein_alt_names: Alternative name to search for
        :param case_sensitive: If True, performs exact match. If False, converts query to uppercase (default)
        """
        try:
            query = self.supabase.table(self.table).select("*")
            if case_sensitive:
                query = query.contains("alternate_names", [protein_alt_names])
            else:
                # Convert query to uppercase since DB data is uppercase
                query = query.contains("alternate_names", [protein_alt_names.upper()])
            
            response = query.execute()
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching protein by alternative name: {str(e)}"
            )

    @retry_on_error()
    def update_protein(
        self, protein_id: int, protein_data: ProteinUpdate
    ) -> Optional[ProteinRead]:
        """
        Update an existing protein by its ID.
        """
        try:
            data_to_update = protein_data.model_dump(exclude_unset=True)
            response = (
                self.supabase.table(self.table)
                .update(data_to_update)
                .eq("id", protein_id)
                .execute()
            )
            if response.data:
                return ProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error updating protein: {str(e)}"
            )

    @retry_on_error()
    def delete_protein(self, protein_id: int) -> bool:
        """
        Delete a protein by its ID.
        """
        try:
            response = (
                self.supabase.table(self.table).delete().eq("id", protein_id).execute()
            )
            return response.count > 0
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error deleting protein: {str(e)}"
            )

    @retry_on_error()
    def list_proteins(self) -> List[ProteinRead]:
        """
        Retrieve all proteins from the table.
        """
        try:
            response = self.supabase.table(self.table).select("*").execute()
            if response.data:
                return [ProteinRead(**protein) for protein in response.data]
            return []
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error listing proteins: {str(e)}"
            )
