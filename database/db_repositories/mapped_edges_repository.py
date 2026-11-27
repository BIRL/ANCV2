import copy
from typing import List, Optional, Set, Union
import time
from functools import wraps
from fastapi import HTTPException
from database.models.mapped_edge_model import MappedEdgeCreate, MappedEdgeUpdate, MappedEdgeRead


def retry_on_timeout(max_retries=3, delay=1):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    error_str = str(e).lower()
                    # Check for various connection, server, and timeout errors
                    if any(keyword in error_str for keyword in [
                        "timed out", "502", "503", "504", "gateway", "connection", 
                        "network", "server", "unavailable", "timeout", "error"
                    ]) and retries < max_retries - 1:
                        retries += 1
                        time.sleep(delay * retries)  # Exponential backoff
                        print(f"Retrying {func.__name__} after {retries} retries due to: {str(e)}")
                        continue
                    # If it's not a retryable error or max retries reached, raise the exception
                    raise HTTPException(
                        status_code=500,
                        detail=f"Error in {func.__name__}: {str(e)} (after {retries} retries)"
                    )
            return func(*args, **kwargs)
        return wrapper
    return decorator


class MappedEdgesRepository:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
        self.table = "all_mapped_edges"

    def create_edge(self, edge_data: MappedEdgeCreate) -> Optional[MappedEdgeRead]:
        """
        Insert a new edge into the table.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .insert(edge_data.model_dump())
                .execute()
            )
            if response.data:
                return MappedEdgeRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error creating edge: {str(e)}"
            )

    def get_edge_by_id(self, edge_id: int) -> Optional[MappedEdgeRead]:
        """
        Retrieve an edge by its ID.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("id", edge_id)
                .execute()
            )
            if response.data:
                return MappedEdgeRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error fetching edge by ID: {str(e)}"
            )

    def get_edges_by_source_id(self, source_id: int) -> List[MappedEdgeRead]:
        """
        Retrieve all edges with a specific source node ID.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("source_node_id", source_id)
                .execute()
            )
            return [MappedEdgeRead(**edge) for edge in response.data]
        except Exception as e:
            # Add more detailed error information
            print(f"Detailed error in get_edges_by_source_id: {str(e)}")
            print(f"Error type: {type(e)}")
            print(f"Source ID: {source_id}")
            
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching edges by source ID: {str(e)}"
            )

    def get_edges_by_target_id(self, target_id: int) -> List[MappedEdgeRead]:
        """
        Retrieve all edges with a specific target node ID.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("target_node_id", target_id)  # Note: Using the typo from schema
                .execute()
            )
            return [MappedEdgeRead(**edge) for edge in response.data]
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching edges by target ID: {str(e)}",
            )

    def update_edge(
        self, edge_id: int, edge_data: MappedEdgeUpdate
    ) -> Optional[MappedEdgeRead]:
        """
        Update an existing edge by its ID.
        """
        try:
            data_to_update = edge_data.model_dump(exclude_unset=True)
            response = (
                self.supabase.table(self.table)
                .update(data_to_update)
                .eq("id", edge_id)
                .execute()
            )
            if response.data:
                return MappedEdgeRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error updating edge: {str(e)}"
            )

    def delete_edge(self, edge_id: int) -> bool:
        """
        Delete an edge by its ID.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .delete()
                .eq("id", edge_id)
                .execute()
            )
            return response.data
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error deleting edge: {str(e)}"
            )

    def list_all_edges(self, page_size: int = 1000) -> List[MappedEdgeRead]:
        """
        Retrieve all edges from the table using pagination to avoid timeouts.
        
        This method implements pagination to handle large datasets efficiently:
        1. Fetches edges in batches of page_size
        2. Uses range queries for efficient data retrieval
        3. Continues fetching until no more data is available
        
        Args:
            page_size: Number of records to fetch per page. Default is 1000 to balance
                      between memory usage and number of database calls.
            
        Returns:
            List[MappedEdgeRead]: Complete list of all edges from the database
            
        Raises:
            HTTPException: If there's an error fetching the edges
        """
        try:
            all_edges = []
            start = 0
            while True:
                response = (
                    self.supabase.table(self.table)
                    .select("*")
                    .range(start, start + page_size - 1)
                    .execute()
                )
                if not response.data:
                    break
                all_edges.extend([MappedEdgeRead(**edge) for edge in response.data])
                if len(response.data) < page_size:
                    break
                start += page_size
            return all_edges
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error listing edges: {str(e)}"
            )

    def list_edges_for_node_ids(
        self, node_ids: Union[Set[int], List[int]], page_size: int = 1000
    ) -> List[MappedEdgeRead]:
        """
        Return edges whose source and target both belong to node_ids (induced subgraph).

        V1: loads all edges via pagination then filters in Python (~56k rows today).
        """
        try:
            ids = set(node_ids)
            if not ids:
                return []
            all_edges = self.list_all_edges(page_size=page_size)
            return [
                edge
                for edge in all_edges
                if edge.source_node_id in ids and edge.target_node_id in ids
            ]
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error listing edges for node ids: {str(e)}",
            )

    def list_edges_with_ids(self, edge_ids: List[int]) -> List[MappedEdgeRead]:
        """
        Retrieve edges by their IDs.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .in_("id", edge_ids)
                .execute()
            )
            return [MappedEdgeRead(**edge) for edge in response.data]
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error listing edges with IDs: {str(e)}"
            )
        
    def get_edges_by_interaction_type(
        self, interaction_type: str
    ) -> List[MappedEdgeRead]:
        """
        Retrieve all edges with a specific interaction type.
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("interaction_type", interaction_type)
                .execute()
            )
            return [MappedEdgeRead(**edge) for edge in response.data]
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching edges by interaction type: {str(e)}",
            )

    def get_edge_by_source_target(self, source_id: int, target_id: int) -> List[MappedEdgeRead]:

        """
        Retrieve edges by both source and target node IDs.
        
        Args:
            source_id: ID of the source node
            target_id: ID of the target node (matches target_node_id)
            
        Returns:
            List[MappedEdgeRead]: List of matching edges
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("source_node_id", source_id)
                .eq("target_node_id", target_id)  # Note: Using the typo from schema
                .execute()
            )
            return [MappedEdgeRead(**edge) for edge in response.data]
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching edge by source and target IDs: {str(e)}"
            )
        

    def get_edges_by_source_target_interaction(
        self, source_id: int, target_id: int, interaction_type: str
    ) -> List[MappedEdgeRead]:
        """
        Retrieve edges by source ID, target ID, and interaction type.
        
        Args:
            source_id: ID of the source node
            target_id: ID of the target node (matches target_node_id)
            interaction_type: Type of interaction (e.g., "Activates", "Inhibits")
            
        Returns:
            List[MappedEdgeRead]: List of matching edges
        """
        try:
            response = (
                self.supabase.table(self.table)
                .select("*")
                .eq("source_node_id", source_id)
                .eq("target_node_id", target_id)  # Note: Using the typo from schema
                .eq("interaction_type", interaction_type)
                .execute()
            )
            return [MappedEdgeRead(**edge) for edge in response.data]
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching edges by source, target, and interaction type: {str(e)}"
            )

    def add_new_source_info_to_existing_edge(
        self, existing_edge: MappedEdgeRead, new_source: str, new_evidences: List[dict]
    ) -> Optional[MappedEdgeRead]:
        """
        Add new evidence to an existing edge.
        
        Args:
            existing_edge: The existing edge to update
            new_evidence: New evidence to append
            
        Returns:
            MappedEdgeRead: Updated edge with new evidence
        """
        try:
            updated_info_source = []
            if 'source'in  existing_edge.info_source:
                updated_info_source = {'references':[{'source': new_source, 'evidences': new_evidences}]}
            else:
                
                updated_info_source = copy.deepcopy(existing_edge.info_source)

                source_found = False
                for source in updated_info_source['references']:
                    if source['source'] == new_source:
                        source_found = True
                        for new_evidence in new_evidences:
                            if new_evidence not in source['evidences']:
                                source['evidences'].append(new_evidence)
                if not source_found:
                    updated_info_source['references'].append({'source': new_source, 'evidences': new_evidences})
                  
            #No need to update if they are same 
            if existing_edge.info_source == updated_info_source:
                return None
            
            response = (
                self.supabase.table(self.table)
                .update({"info_source": updated_info_source})
                .eq("id", existing_edge.id)
                .execute()
            )

            if response.data:
                return MappedEdgeRead(**response.data[0])
            return None
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error adding evidence to edge: {str(e)}"
            )