from io import BytesIO
from typing import List, Optional
from datetime import datetime

from typing import List

import pandas as pd
from pydantic import BaseModel

from STEP_07_Exhautive_Boolean_Modeling.enums import BooleanModelingMethodEnum
from database.models.gene_model import GeneRead
from database.models.mapped_edge_model import MappedEdgeRead

def convert_datetime(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: convert_datetime(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_datetime(item) for item in obj]
    return obj


class Metrics(BaseModel):
    degree: int
    betweenness: float
    closeness: float
    eigenvector: float
    pagerank: float
    clustering: float
    in_degree: int
    out_degree: int
    eccentricity: float

class NetworkNode(GeneRead):
    source_node_ids: Optional[List[int]] = None
    rule_string: Optional[str] = None
    incoming_edges: Optional[List[int]] = None
    outgoing_edges: Optional[List[int]] = None
    node_metrics: Optional[Metrics] = None

class NetworkEdge(MappedEdgeRead):
    pass

class Rule(BaseModel):
    target_node_id: int
    target_node_name: str
    rule: str
    bf_score: float

    def __str__(self):
        return f"{self.target_node_name} = {self.rule}"


class Network(BaseModel):
    name: str
    description: str
    nodes: List[NetworkNode]
    edges: List[NetworkEdge]
    rules: List[Rule]
    boolean_modelling_method: BooleanModelingMethodEnum
    network_metrics: Optional[Metrics] = None


    #create a functionn to get the number of parent nodes for a given node
    def get_number_of_parent_nodes(self, node_id: int) -> int:
        for node in self.nodes:
            if node.id == node_id:
                return len(node.source_node_ids)
        return 0
    
    def get_source_node_names(self, node_id: int) -> List[str]:
        source_nodes = set()
        for edge in self.edges:
            if edge.target_node_id == node_id:
                for node in self.nodes:
                    if node.id == edge.source_node_id:
                        source_nodes.add(node.name)
        return sorted(source_nodes)

    def get_inhibitory_nodes_names(self, node_id: int) -> List[str]:
        inhibitory_nodes = set()
        for edge in self.edges:
            if edge.target_node_id == node_id and edge.interaction_type == "Inhibits":
                for node in self.nodes:
                    if node.id == edge.source_node_id:
                        inhibitory_nodes.add(node.name)
        return sorted(inhibitory_nodes)
    
    def to_dict(self) -> dict:
        """
        Convert the network object to a dictionary, handling datetime objects.
        """
        data = self.model_dump()
        return convert_datetime(data)
    
    def to_TISON_rules_txt(self) -> str:
        """
        Convert the network rules to a TISON rules text file.
        """
        return "\n".join([rule.__str__().replace(".","_").replace("-","_") for rule in self.rules])

    def to_cytoscape_dataframe(self) -> pd.DataFrame:
        """
        Convert the network to a DataFrame with the following format:
        Source Node, Target Node, Interaction Type, Edge Attribute, Edge Color
        
        Edge attributes and colors are based on interaction type:
        - activation: arrow, #00FF00
        - inhibition: t, #FF0000
        """
        rows = []
        
        for edge in self.edges:
            # Get source and target node names
            source_node_name = edge.source_node
            target_node_name = edge.target_node
            
            # Map interaction type to display format
            interaction_type = edge.interaction_type
            if interaction_type.lower() in ["activates", "activate", "activation"]:
                display_interaction = "activates"
                edge_attribute = "arrow"
                edge_color = "#00FF00"
            elif interaction_type.lower() in ["inhibits", "inhibit", "inhibition"]:
                display_interaction = "inhibits"
                edge_attribute = "t"
                edge_color = "#FF0000"
            else:
                # Default for other interaction types
                display_interaction = interaction_type
                edge_attribute = "arrow"  # Default attribute
                edge_color = "#808080"    # Default to gray
            
            # Add row to results
            rows.append({
                "Source Node": source_node_name,
                "Target Node": target_node_name,
                "Interaction Type": display_interaction,
                "Edge Attribute": edge_attribute,
                "Edge Color": edge_color
            })
        
        # Create DataFrame
        df = pd.DataFrame(rows)
        
        return df
    
    
