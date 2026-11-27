from enum import Enum
from typing import List, Dict, Optional


# CancerTypeEnum definition (as before)
class NodeTypeEnum(str, Enum):
    gene = "Gene"
    protein = "Protein"


class SourceReference:
    def __init__(
        self,
        source: str,
        references: list[str],
        sources: List[str] = None,
    ):
        self.source = source
        self.referencses = references


class Node:
    def __init__(
        self,
        node_id: str,
        node_name: str,
        node_type: str,
        sources: List[SourceReference],
    ):
        """
        Represents a node in a network. The node ID is dynamically fetched from a database.

        :param node_name: Human-readable name of the node.
        :param node_type: Type of node (e.g., 'gene' or 'protein').
        :param db_query_function: A function that queries the database for the node ID.
        """
        self.node_name = node_name
        self.node_type = node_type

        # Query the database for the node ID
        self.node_id = node_id
        self.sources = sources

    def to_dict(self) -> dict:
        """
        Converts the Node object to a dictionary.

        :return: A dictionary representation of the node.
        """
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "node_type": self.node_type,
            "sources": self.sources,
        }

    def __repr__(self):
        """
        String representation of the Node object for debugging purposes.
        """
        return (
            f"Node(id={self.node_id}, name={self.node_name}, type={self.node_type}, "
            f"sources={len(self.sources)} sources)"
        )


class Edge:
    def __init__(
        self,
        source_id: str,
        target_id: str,
        source_name: str,
        target_name: str,
        description: str,
        interaction_type: str,
        sources: List[SourceReference],
    ):
        """
        Represents an edge in the network.

        :param source_id: ID of the source node.
        :param target_id: ID of the target node.
        :param source_name: Name of the source node.
        :param target_name: Name of the target node.
        :param description: Description of the edge.
        :param interaction_type: Type of interaction (e.g., 'activation', 'inhibition').
        :param sources: A list of dictionaries containing details of different sources.
        """
        self.source_id = source_id
        self.target_id = target_id
        self.source_name = source_name
        self.target_name = target_name
        self.description = description
        self.interaction_type = interaction_type
        self.sources = sources if sources is not None else []

    def to_dict(self) -> dict:
        """
        Converts the Edge object to a dictionary.

        :return: A dictionary representation of the edge.
        """
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "source_name": self.source_name,
            "target_name": self.target_name,
            "description": self.description,
            "interaction_type": self.interaction_type,
            "sources": self.sources,
        }

    def __repr__(self):
        """
        String representation of the Edge object for debugging purposes.
        """
        return (
            f"Edge(source_id={self.source_id}, target_id={self.target_id}, "
            f"source_name={self.source_name}, target_name={self.target_name}, "
            f"description={self.description}, type={self.interaction_type}, "
            f"sources={len(self.sources)} sources)"
        )


class Rule:
    def __init__(self, target_node_id: str, rule_string: str = "undefined"):
        """
        Represents a rule associated with a specific node.

        :param target_node_id: The ID of the node the rule is associated with.
        :param rule_string: The boolean rule as a string (default: "undefined").
        """
        self.target_node_id = target_node_id
        self.rule_string = rule_string

    def to_dict(self) -> dict:
        """
        Converts the Rule object to a dictionary.

        :return: A dictionary representation of the rule.
        """
        return {"target_node_id": self.target_node_id, "rule_string": self.rule_string}

    def __repr__(self):
        """
        String representation of the Rule object for debugging purposes.
        """
        return f"Rule(target_node_id={self.target_node_id}, rule_string={self.rule_string})"


class Network:
    def __init__(self):
        """
        Represents a biomolecular network, containing nodes, edges, and rules.
        """
        self.nodes: Dict[str, Node] = {}  # Dictionary of nodes with node_id as key
        self.edges: List[Edge] = []  # List of edges
        self.rules: Dict[str, Rule] = (
            {}
        )  # Dictionary of Rule objects with node_id as key

    def add_node(self, node: Node):
        """
        Adds a node to the network and assigns a default rule.

        :param node: A Node object to add.
        """
        if node.node_id in self.nodes:
            raise ValueError(f"Node with ID {node.node_id} already exists.")
        self.nodes[node.node_id] = node
        # Assign a default rule with "undefined" as the rule string
        self.rules[node.node_id] = Rule(target_node_id=node.node_id)

    def add_edge(self, edge: Edge):
        """
        Adds an edge to the network.

        :param edge: An Edge object to add.
        """
        if edge.source_id not in self.nodes or edge.target_id not in self.nodes:
            raise ValueError("Both source and target nodes must exist in the network.")
        self.edges.append(edge)

    def add_rule(self, node_id: str, rule_string: str):
        """
        Updates the boolean rule for a specific node.

        :param node_id: The ID of the node to associate the rule with.
        :param rule_string: The boolean rule as a string.
        """
        if node_id not in self.nodes:
            raise ValueError(f"Node with ID {node_id} does not exist in the network.")
        self.rules[node_id] = Rule(target_node_id=node_id, rule_string=rule_string)

    def get_rule(self, node_id: str) -> Optional[Rule]:
        """
        Retrieves the rule for a specific node.

        :param node_id: The ID of the node to retrieve the rule for.
        :return: The Rule object or None if no rule exists.
        """
        return self.rules.get(node_id)

    def evaluate_rule(self, node_id: str, context: Dict[str, bool]) -> bool:
        """
        Evaluates the boolean rule for a specific node given a context.

        :param node_id: The ID of the node to evaluate the rule for.
        :param context: A dictionary mapping variable names to boolean values.
        :return: The boolean result of the rule.
        """
        rule = self.get_rule(node_id)
        if not rule or rule.rule_string == "undefined":
            raise ValueError(f"No valid rule defined for node {node_id}.")
        try:
            return eval(rule.rule_string, {}, context)
        except Exception as e:
            raise ValueError(f"Error evaluating rule for node {node_id}: {e}")

    def to_dict(self) -> dict:
        """
        Converts the entire network to a dictionary representation.

        :return: A dictionary representation of the network.
        """
        return {
            "nodes": {node_id: node.to_dict() for node_id, node in self.nodes.items()},
            "edges": [edge.to_dict() for edge in self.edges],
            "rules": {node_id: rule.to_dict() for node_id, rule in self.rules.items()},
        }

    def __repr__(self):
        """
        String representation of the Network object for debugging purposes.
        """
        return (
            f"Network(nodes={len(self.nodes)}, edges={len(self.edges)}, "
            f"rules={len(self.rules)} rules)"
        )
