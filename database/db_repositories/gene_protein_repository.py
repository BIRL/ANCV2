from typing import List, Optional
import time
from functools import wraps
from database.models.gene_protein_model import GeneProteinRead
from database.models.protein_model import ProteinRead
from database.models.gene_model import GeneRead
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


class GeneProteinRepository:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        self.table = "gene_protein"

    @retry_on_error()
    def create_relationship(
        self, gene_id: int, protein_id: int
    ) -> Optional[GeneProteinRead]:
        """
        Insert a new gene-protein relationship into the table.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .insert({"gene_id": gene_id, "protein_id": protein_id})
                .execute()
            )
            if response.data:
                return GeneProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error creating gene-protein relationship: {str(e)}",
            )

    @retry_on_error()
    def get_relationship(
        self, gene_id: int, protein_id: int
    ) -> Optional[GeneProteinRead]:
        """
        Retrieve a specific gene-protein relationship.
        Note: No case sensitivity option as IDs are always exact matches
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("gene_id", gene_id)
                .eq("protein_id", protein_id)
                .execute()
            )
            if response.data:
                return GeneProteinRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching gene-protein relationship: {str(e)}",
            )

    @retry_on_error()
    def delete_relationship(self, gene_id: int, protein_id: int) -> bool:
        """
        Delete a specific gene-protein relationship.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .delete()
                .eq("gene_id", gene_id)
                .eq("protein_id", protein_id)
                .execute()
            )
            return response.count > 0
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error deleting gene-protein relationship: {str(e)}",
            )

    @retry_on_error()
    def list_relationships(self) -> List[GeneProteinRead]:
        """
        Retrieve all gene-protein relationships from the table.
        """
        try:
            response = self.supabase.table(self.table).select("*").execute()
            if response.data:
                return [GeneProteinRead(**rel) for rel in response.data]
            return []
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error listing gene-protein relationships: {str(e)}",
            )

    @retry_on_error()
    def get_proteins_by_gene_id(self, gene_id: int) -> List[ProteinRead]:
        """
        Retrieve all proteins associated with a specific gene ID.
        Note: No case sensitivity option as IDs are always exact matches
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("protein:protein_id(*)")
                .eq("gene_id", gene_id)
                .execute()
            )
            if response.data:
                return [ProteinRead(**rel["protein"]) for rel in response.data]
            return []
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching proteins for gene ID {gene_id}: {str(e)}",
            )
        

    @retry_on_error()
    def get_genes_by_protein_id(self, protein_id: int) -> List[GeneRead]:
        """
        Retrieve all genes associated with a specific protein ID.
        Note: No case sensitivity option as IDs are always exact matches
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("gene:gene_id(*)")
                .eq("protein_id", protein_id)
                .execute()
            )
            if response.data:
                return [GeneRead(**rel["gene"]) for rel in response.data]
            return []
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching genes for protein ID {protein_id}: {str(e)}",
            )
