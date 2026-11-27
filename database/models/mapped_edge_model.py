from database.models.gene_model import GeneRead
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from STEP_06_nodes_connectivity.services.helper_functions import search_gene_in_db, search_protein_in_db



class MappedEdgeBase(BaseModel):
    """Base model for mapped edges between genes/proteins in the network."""

    source_node: str  # Name of the source node
    source_node_id: int  # Database ID of the source node
    target_node_id: int  # Database ID of the target node (Note: typo maintained for DB compatibility)
    target_node: str  # Name of the target node
    interaction_type: str  # Type of interaction between nodes
    info_source: Optional[Dict] = None  # Source information and references
    description: Optional[str] = (
        None  # Description of the interaction (Note: typo maintained for DB compatibility)
    )

    #convert the model to camel case
    def model_dump_to_camel_case(self) -> dict:
        #convert each key to camel case by looping over the keys
        return {self.camel_case(key): value for key, value in super().model_dump().items()}

    def camel_case(self, key: str) -> str:
        #convert the key to camel case
        return '_'.join(word.capitalize() for word in key.split('_'))

class MappedEdgeCreate(MappedEdgeBase):
    """Model for creating new mapped edges. Inherits all fields from base."""

    pass


class MappedEdgeUpdate(BaseModel):
    """Model for updating existing mapped edges. All fields are optional."""

    source_node: Optional[str] = None
    source_node_id: Optional[int] = None
    target_node_id: Optional[int] = None
    target_node: Optional[str] = None
    interaction_type: Optional[str] = None
    info_source: Optional[Dict[str, Any]] = None
    descripton: Optional[str] = None


class MappedEdgeRead(MappedEdgeBase):
    """Model for reading mapped edges, includes additional DB fields."""

    id: int  # Database ID of the edge
    created_at: datetime  # Timestamp when the edge was created

    def __hash__(self):
        """Make the object hashable based on its id"""
        return hash(self.id)
    
    def __eq__(self, other):
        """Define equality based on id"""
        if not isinstance(other, MappedEdgeRead):
            return False
        return self.id == other.id


class MappedEdge(MappedEdgeBase):
    """Main class for handling mapped edge operations and gene/protein mapping logic."""

    @staticmethod
    def get_edge_by_source_target(source_node_id: int, target_node_id: int) -> List[MappedEdgeRead]:
        """Retrieve all edges where the source node is the given ID and the target node is the given ID."""
        from database.db_context import DatabaseContext
        db = DatabaseContext()
        return db.mapped_edges.get_edge_by_source_target(source_node_id, target_node_id)


    @staticmethod
    def get_edges_by_target_node(target_node_id: int) -> List[MappedEdgeRead]:
        """Retrieve all edges where the target node is the given ID."""
        from database.db_context import DatabaseContext
        db = DatabaseContext()
        return db.mapped_edges.get_edges_by_target_id(target_node_id)

    @staticmethod
    def get_gene_for_protein_id(protein_id) -> list[GeneRead]:
        """Retrieve associated genes for a given protein ID."""
        from database.db_context import DatabaseContext

        db = DatabaseContext()
        return db.gene_protein.get_genes_by_protein_id(protein_id)

    @staticmethod
    def map_gene_with_db(name: str) -> list[GeneRead]:
        """
        Map a gene/protein name to corresponding gene entries in the database.
        First tries to find the gene directly, then looks for protein mappings.
        """
        genes_obj_list: list[GeneRead] = []

        gene_obj = search_gene_in_db(name)
        if gene_obj:
            genes_obj_list.append(gene_obj)
        else:
            protein_obj = search_protein_in_db(name)
            if protein_obj:
                genes_obj_list = MappedEdge.get_gene_for_protein_id(
                    protein_id=protein_obj.id
                )
        return genes_obj_list

    @staticmethod
    def map_edge_with_gene_in_db(
        s_node_name: str,
        t_node_name: str,
        interaction_type: str,
        source: str,
        references: str,
        descripion: str,
    ) -> "list[MappedEdgeBase]":
        """
        Create mapped edges between genes/proteins, handling protein-to-gene conversions.
        Returns a list of mapped edges for all possible gene combinations.
        """
        # Map source and target nodes to genes
        mapped_s_genes = MappedEdge.map_gene_with_db(s_node_name)
        if not mapped_s_genes:
            return []

        mapped_t_genes = MappedEdge.map_gene_with_db(t_node_name)
        if not mapped_t_genes:
            return []

        # Create edges for all gene combinations
        mapped_edges: list[MappedEdgeBase] = []
        for mapped_s_gene in mapped_s_genes:
            for mapped_t_gene in mapped_t_genes:
                new_edge = MappedEdgeBase(
                    source_node=mapped_s_gene.name,
                    source_node_id=mapped_s_gene.id,
                    target_node=mapped_t_gene.name,
                    target_node_id=mapped_t_gene.id,
                    interaction_type=interaction_type,
                    descripton=descripion,
                    info_source={"source": source, "references": references},
                )

                # Add protein-to-gene conversion information to description
                if mapped_s_gene:
                    new_edge.descripton = f"{new_edge.descripton} Source Node: {s_node_name} was a protein and converted to its relavent gene: {mapped_s_gene.name}"
                if mapped_t_gene:
                    new_edge.descripton = f"{new_edge.descripton} Target Node: {t_node_name} was a protein and converted to its relavent gene: {mapped_t_gene.name}"

                mapped_edges.append(new_edge)

        return mapped_edges

