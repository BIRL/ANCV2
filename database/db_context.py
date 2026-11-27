from database.db_repositories.INDRA_gene_statements_repository import (
    INDRAStatementsRepository,
)
from database.db_repositories.gene_protein_repository import GeneProteinRepository
from database.db_repositories.gene_repository import GeneRepository
from database.db_repositories.protein_repository import ProteinRepository
from database.db_repositories.mapped_edges_repository import MappedEdgesRepository

import logging

#dont log anything from supabase_client
logging.basicConfig(level=logging.WARNING)
from supabase_services.supabase_client import supabase_client


class DatabaseContext:
    """
    A centralized context for handling database repositories as properties.
    """

    def __init__(self):
        self.supabase = supabase_client
        self.gene = GeneRepository(  # Initialize repositories as properties
            supabase_client
        )
        self.protein = ProteinRepository(supabase_client)
        self.gene_protein = GeneProteinRepository(supabase_client)
        self.INDRA_gene_statements = INDRAStatementsRepository(supabase_client)
        self.mapped_edges = MappedEdgesRepository(supabase_client)

    # Add other repositories as properties as needed
    # self.another_repo = AnotherRepository()
