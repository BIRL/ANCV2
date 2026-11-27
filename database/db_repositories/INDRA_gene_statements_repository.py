import asyncio

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from database.models.INDRA_gene_statements import (
    INDRAStatementCreate,
    INDRAStatementUpdate,
    INDRAStatementResponse,
)
from database.models.gene_model import GeneRead


class INDRAStatementsRepository:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        self.table = "INDRA_gene_statements"

    async def create_statement(
        self, data: INDRAStatementCreate
    ) -> Optional[INDRAStatementResponse]:
        try:
            response = (
                self.supabase.table(self.table).insert(data.model_dump()).execute()
            )
            if response.data:
                return INDRAStatementResponse(**response.data[0])
            return None
        except Exception as e:
            raise Exception(f"Error creating statement: {str(e)}")

    async def get_statement_by_id(
        self, statement_id: int
    ) -> Optional[INDRAStatementResponse]:
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("id", statement_id)
                .execute()
            )
            if response.data:
                return INDRAStatementResponse(**response.data[0])
            return None
        except Exception as e:
            raise Exception(f"Error fetching statement by ID: {str(e)}")

    async def update_statement(
        self, statement_id: int, data: INDRAStatementUpdate
    ) -> Optional[INDRAStatementResponse]:
        try:
            data_to_update = data.model_dump(exclude_unset=True)
            response = (
                self.supabase.table(self.table)
                .update(data_to_update)
                .eq("id", statement_id)
                .execute()
            )
            if response.data:
                return INDRAStatementResponse(**response.data[0])
            return None
        except Exception as e:
            raise Exception(f"Error updating statement: {str(e)}")

    async def delete_statement(self, statement_id: int) -> bool:
        try:
            response = (
                self.supabase.table(self.table)
                .delete()
                .eq("id", statement_id)
                .execute()
            )
            return response.count > 0
        except Exception as e:
            raise Exception(f"Error deleting statement: {str(e)}")

    async def list_statements(self) -> List[INDRAStatementResponse]:
        try:
            response = self.supabase.table(self.table).select("*").execute()
            if response.data:
                return [INDRAStatementResponse(**item) for item in response.data]
            return []
        except Exception as e:
            raise Exception(f"Error listing statements: {str(e)}")

    async def get_genes_not_processes(self) -> List[str]:
        """
        Retrieves all genes from the gene table that are not present in the INDRA_gene_statements table.
        
        Returns:
            List[str]: List of gene names that have not been processed in INDRA statements
        """
        try:
            # First get all gene IDs from the gene table
            response = (
                self.supabase.table("gene").select("id").execute()
            )
            all_gene_ids = [item["id"] for item in response.data]

            # Fetch all gene IDs that already exist in INDRA_gene_statements
            response = (
                self.supabase.table(self.table).select("gene_id").execute()
            )
            indra_statements_gene_ids = [item["gene_id"] for item in response.data]

            # Find gene IDs that are not in INDRA statements
            ids_not_in_indra_statements = [str(id) for id in all_gene_ids if id not in indra_statements_gene_ids]
            
            # Process genes in batches of 500 to avoid query size limits
            genes = []
            for batch_index, i in enumerate(range(0, len(ids_not_in_indra_statements), 100), start=1):
                # Query gene names for each batch of unprocessed gene IDs
                response = (
                    self.supabase.table("gene").select("*").in_("id", ids_not_in_indra_statements[i: i+100]).execute()
                )
                if response.data:
                    genes.extend([GeneRead(**item) for item in response.data])

            return genes
        except Exception as e:
            raise Exception(f"Error fetching genes not in statements: {str(e)}")


# Example Usage
# if __name__ == "__main__":
#     SUPABASE_URL = "your-supabase-url"
#     SUPABASE_KEY = "your-supabase-key"

#     supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
#     repo = INDRAStatementsRepository(supabase_client)

#     async def main():
#         # Create an example statement
#         statement_data = INDRAStatementCreate(gene_id=1, statements=[{"type": "activation", "target": "geneX"}])
#         created_statement = await repo.create_statement(statement_data)
#         print("Created:", created_statement)

#         # Fetch the statement
#         fetched_statement = await repo.get_statement_by_id(created_statement.id)
#         print("Fetched:", fetched_statement)

#         # Update the statement
#         updated_statement = await repo.update_statement(created_statement.id, INDRAStatementUpdate(statements=[{"type": "inhibition", "target": "geneY"}]))
#         print("Updated:", updated_statement)

#         # List all statements
#         statements = await repo.list_statements()
#         print("All Statements:", statements)

#         # Delete the statement
#         delete_status = await repo.delete_statement(created_statement.id)
#         print("Deleted:", delete_status)

#     asyncio.run(main())
