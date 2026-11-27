from typing import List, Optional
import time
from functools import wraps
from database.models.gene_model import GeneCreate, GeneUpdate, GeneRead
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

class GeneRepository:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        self.table = "gene"

    @retry_on_error()
    def create_gene(self, gene_data: GeneCreate) -> Optional[GeneRead]:
        """
        Insert a new gene into the table.
        """
        response = (
            self.supabase.table(self.table).insert(gene_data.model_dump()).execute()
        )
        if response.data:
            return GeneRead(**response.data[0])
        return None

    @retry_on_error()
    def get_gene_by_id(self, gene_id: int) -> Optional[GeneRead]:
        """
        Retrieve a gene by its ID.
        """
        response = (
            self.supabase.table(self.table).select("*").eq("id", gene_id).execute()
        )
        if response.data:
            return GeneRead(**response.data[0])
        return None

    @retry_on_error()
    def get_gene_by_name(self, gene_name: str, case_sensitive: bool = False) -> Optional[GeneRead]:
        """
        Retrieve a gene by its name.
        
        :param gene_name: Name of the gene to search for
        :param case_sensitive: If True, performs exact match. If False, performs case-insensitive match (default)
        """
        query = self.supabase.table(self.table).select("*")
        if case_sensitive:
            query = query.eq("name", gene_name)
        else:
            query = query.ilike("name", gene_name)
        
        response = query.execute()
        if response.data:
            return GeneRead(**response.data[0])
        return None

    @retry_on_error()
    def get_gene_by_uniprot_name(self, uniprot_name: str, case_sensitive: bool = False) -> Optional[GeneRead]:
        """        Retrieve a gene by its UniProt name.
        :param uniprot_name: UniProt name of the gene to search for
        :param case_sensitive: If True, performs exact match. If False, performs case-insensitive match (default)
        """
        query = self.supabase.table(self.table).select("*")
        if case_sensitive:
            query = query.eq("uniprot_name", uniprot_name)
        else:
            query = query.ilike("uniprot_name", uniprot_name)
        
        response = query.execute()
        if response.data:
            return GeneRead(**response.data[0])
        return None

    @retry_on_error()
    def get_by_alt_name(self, alt_name: str, case_sensitive: bool = False) -> Optional[GeneRead]:
        """
        Retrieve a gene by its alternative name.
        
        :param alt_name: Alternative name to search for
        :param case_sensitive: If True, performs exact match. If False, converts query to uppercase (default)
        """
        try:
            query = self.supabase.table(self.table).select("*")
            if case_sensitive:
                query = query.contains("alternative_names", [alt_name])
            else:
                # Convert query to uppercase since DB data is uppercase
                query = query.contains("alternative_names", [alt_name.upper()])
            
            response = query.execute()
            if response.data:
                return GeneRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching gene by alternative name: {str(e)}"
            )

    @retry_on_error()
    def get_by_column(self, column: str, value, case_sensitive: bool = False) -> Optional[GeneRead]:
        """
        Retrieve the first row matching a specific column and value.

        :param column: The column name to filter by
        :param value: The value to filter on
        :param case_sensitive: If True, performs exact match. If False, performs case-insensitive match (default)
        """
        try:
            query = self.supabase.table(self.table).select("*")
            
            # Always use exact match for ID fields
            if column.lower().endswith('id'):
                query = query.eq(column, value)
            else:
                if case_sensitive:
                    query = query.eq(column, value)
                else:
                    query = query.ilike(column, value)
            
            response = query.execute()
            if response.data:
                return GeneRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching data by {column}: {str(e)}",
            )

    @retry_on_error()
    def update_gene(self, gene_id: int, gene_data: GeneUpdate) -> Optional[GeneRead]:
        """
        Update an existing gene by its ID.
        """
        try:
            data_to_update = gene_data.model_dump(exclude_unset=True)
            response = (
                self.supabase.table(self.table)
                .update(data_to_update)
                .eq("id", gene_id)
                .execute()
            )
            if response.data:
                return GeneRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error updating gene: {str(e)}"
            )

    @retry_on_error()
    def delete_gene(self, gene_id: int) -> bool:
        """
        Delete a gene by its ID.
        """
        try:
            response = (
                self.supabase.table(self.table).delete().eq("id", gene_id).execute()
            )
            return response.count > 0
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error deleting gene: {str(e)}"
            )

    @retry_on_error()
    def list_genes(self, chunk_size: int = 1000) -> List[GeneRead]:
        """
        Retrieve all genes from the table in chunks using pagination.

        :param chunk_size: Number of genes to retrieve per chunk (default: 100)
        """
        genes = []
        offset = 0
        while True:
            try:
                response = (
                    self.supabase
                    .table(self.table)
                    .select("*")
                    .range(offset, offset + chunk_size - 1)
                    .execute()
                )
                if not response.data:
                    break
                genes.extend([GeneRead(**gene) for gene in response.data])
                if len(response.data) < chunk_size:
                    break
                offset += chunk_size
            except Exception as e:
                raise HTTPException(
                    status_code=500, detail=f"Error listing genes: {str(e)}"
                )
        return genes
 