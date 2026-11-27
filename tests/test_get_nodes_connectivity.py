"""Tests for edge connectivity subgraph filter (Phase 1 RAM fix)."""

import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pandas as pd

from database.models.gene_model import GeneRead
from database.models.mapped_edge_model import MappedEdgeRead
from STEP_06_nodes_connectivity.services.get_nodes_connectivity import (
    _pairs_not_found_count,
    generate_node_statistics,
    get_nodes_connectivity,
)
from utilities.custom_exceptions import NotFoundException


def _edge(
    edge_id: int,
    source_id: int,
    target_id: int,
    source_name: str = "A",
    target_name: str = "B",
) -> MappedEdgeRead:
    return MappedEdgeRead(
        id=edge_id,
        created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        source_node=source_name,
        source_node_id=source_id,
        target_node_id=target_id,
        target_node=target_name,
        interaction_type="Activates",
        info_source=None,
        description=None,
    )


class TestPairsNotFoundCount(unittest.TestCase):
    def test_no_edges_all_pairs_missing(self):
        self.assertEqual(_pairs_not_found_count(pd.DataFrame(), 3), 9)

    def test_one_edge_pair(self):
        df = pd.DataFrame([{"Source_Node_Id": 1, "Target_Node_Id": 2}])
        self.assertEqual(_pairs_not_found_count(df, 2), 3)  # 4 - 1


class TestGetNodesConnectivity(unittest.TestCase):
    def _mapped_df(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "Node_ID": [1, 2, 3],
                "Node_Name": ["G1", "G2", "G3"],
                "UniProt_Name": ["U1", "U2", "U3"],
                "Ensemble_ID": ["E1", "E2", "E3"],
                "Alternative_Names": [[], [], []],
            }
        )

    @patch("STEP_06_nodes_connectivity.services.get_nodes_connectivity.DatabaseContext")
    def test_returns_subgraph_edges(self, mock_db_cls):
        mock_db = MagicMock()
        mock_db_cls.return_value = mock_db
        mock_db.mapped_edges.list_edges_for_node_ids.return_value = [
            _edge(10, 1, 2, "G1", "G2"),
            _edge(11, 2, 3, "G2", "G3"),
        ]

        found, summary, stats = get_nodes_connectivity(self._mapped_df())

        self.assertEqual(len(found), 2)
        self.assertEqual(stats.iloc[0]["Total_Pairs_Found"], 2)
        self.assertEqual(stats.iloc[0]["Total_Pairs_Not_Found"], 7)  # 9 - 2 unique pairs
        mock_db.mapped_edges.list_edges_for_node_ids.assert_called_once()
        called_ids = mock_db.mapped_edges.list_edges_for_node_ids.call_args[0][0]
        self.assertEqual(set(called_ids), {1, 2, 3})

    @patch("STEP_06_nodes_connectivity.services.get_nodes_connectivity.DatabaseContext")
    def test_raises_when_no_edges(self, mock_db_cls):
        mock_db = MagicMock()
        mock_db_cls.return_value = mock_db
        mock_db.mapped_edges.list_edges_for_node_ids.return_value = []

        with self.assertRaises(NotFoundException):
            get_nodes_connectivity(self._mapped_df())


class TestGenerateNodeStatistics(unittest.TestCase):
    def test_uses_pairs_not_found_count(self):
        edges = pd.DataFrame(
            {
                "Source_Node": ["A"],
                "Target_Node": ["B"],
                "Source_Node_Id": [1],
                "Target_Node_Id": [2],
            }
        )
        genes = [GeneRead(id=1, name="A", uniprot_name="u", ensemble_id="e", alternative_names=[])]
        _, stats = generate_node_statistics(edges, pairs_not_found_count=42, list_of_genes_obj=genes)
        self.assertEqual(stats.iloc[0]["Total_Pairs_Not_Found"], 42)


if __name__ == "__main__":
    unittest.main()
