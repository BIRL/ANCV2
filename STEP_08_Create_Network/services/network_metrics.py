import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
# from matplotlib.figure import Figure
from statistics import mean, stdev
from io import BytesIO


import os
import time
from statistics import mean, stdev

import networkx as nx
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path

nx.config.warnings_to_ignore.add("cache")
USE_GPU = os.environ.get("METRICS_GPU", "1") != "0"



# def make_plots(degrees, bet, G):
#     """
#     Generate and upload network visualization plots to Supabase storage.
    
#     This function creates three types of network analysis plots:
#     1. Degree distribution plot
#     2. Hub vs bridge scatter plot
#     3. Network structure visualization
    
#     All plots are uploaded to Supabase storage for easy access and sharing.
    
#     Args:
#         degrees: List of node degrees
#         bet: Dictionary of betweenness centrality values
#         G: NetworkX graph object
        
#     Raises:
#         Exception: If plot generation or upload fails
#     """
#     try:
#         # Create degree distribution plot
#         print("Creating degree distribution plot...")
#         degree_plot = create_degree_distribution_plot(degrees)
#         upload_plot_figure_to_supabase(degree_plot, "degree_distribution")
#         plt.close(degree_plot)
        
#         # Create hub vs bridge plot
#         print("Creating hub vs bridge plot...")
#         hub_bridge_plot = create_hub_vs_bridge_plot(degrees, bet)
#         upload_plot_figure_to_supabase(hub_bridge_plot, "hub_vs_bridge")
#         plt.close(hub_bridge_plot)
        
#         # Create network view plot
#         print("Creating network view plot...")
#         network_plot = create_network_view_plot(G, degrees)
#         upload_plot_figure_to_supabase(network_plot, "network_view")
#         plt.close(network_plot)
        
#         print("All plots generated and uploaded successfully")
        
#     except Exception as e:
#         error_msg = f"Error generating plots: {str(e)}"
#         print(error_msg)
#         raise Exception(error_msg)

# def main():
#     """
#     Main function to load edges, compute network metrics, and generate plots.
    
#     This function orchestrates the entire network analysis pipeline:
#     1. Loads edge data from file
#     2. Creates a directed graph
#     3. Computes network metrics
#     4. Saves metrics to CSV
#     5. Generates and uploads visualization plots
#     """
#     try:
#         # Load edges and create graph
#         edges = load_edges(EDGE_FILE)
#         G = create_directed_graph(edges)

#         # Compute network metrics
#         metrics, degrees, bet = compute_metrics(G)

#         # Print network summary
#         print("\n=== Network summary ===")
#         for k, v in metrics.items():
#             print(f"{k:25s}: {v}")

#         # Save metrics to CSV
#         metrics_df = pd.DataFrame([metrics])
#         metrics_csv_path = os.path.join(OUT_DIR, "metrics.csv")
#         metrics_df.to_csv(metrics_csv_path, index=False)
#         print(f"\nmetrics.csv written to {OUT_DIR}")

#         # Generate and upload plots if enabled
#         if GENERATE_PLOTS:
#             make_plots(degrees, bet, G)
#             print("PNG plots uploaded to Supabase storage in", NETWORK_PLOTS_DIR, "directory")
            
#     except FileNotFoundError as e:
#         print(f"Error: Edge file not found - {e}")
#         raise
#     except Exception as e:
#         print(f"Error in main function: {e}")
#         raise

def create_networkx_directed_graph(edges_df: pd.DataFrame) -> nx.DiGraph:
    """
    Create a directed graph (DiGraph) from a DataFrame.

    Args:
        edges_df: DataFrame with columns "Source_Node" and "Target_Node"

    Returns:
        networkx.DiGraph: Directed graph object
    """
    try:
        if edges_df.empty:
            raise ValueError("Edges DataFrame is empty")

        if not set(["Source_Node", "Target_Node"]).issubset(edges_df.columns):
            raise ValueError("Edges DataFrame must contain 'Source_Node' and 'Target_Node' columns")

        G = nx.DiGraph()
        G.add_edges_from(edges_df[["Source_Node", "Target_Node"]].values.tolist())
        
        return G
    except Exception as e:
        raise Exception(f"Error creating directed graph: {str(e)}")


def compute_network_metrics_old(G: nx.DiGraph) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute comprehensive network metrics for both individual nodes and the entire network.
    
    This function calculates:
    Node-level metrics:
    - Degree centralities (in/out for directed)
    - Betweenness centrality
    - Closeness centrality
    - Eigenvector centrality
    - PageRank
    - Local clustering coefficient
    - Eccentricity
    
    Global network metrics:
    - Basic properties (nodes, edges, density)
    - Component analysis
    - Path-based metrics (diameter, radius, avg path length)
    - Degree statistics
    - Centralization measures
    - Global clustering
    - Assortativity
    - Small-world metrics
    
    Args:
        G: NetworkX graph object (directed or undirected)
        
    Returns:
        tuple: (node_stats_df, global_stats_df)
            - node_stats_df: DataFrame with per-node metrics
            - global_stats_df: DataFrame with network-level metrics
            
    Raises:
        ValueError: If graph is empty or None
        NetworkXError: For various graph algorithm failures
        Exception: For other computational errors
    """
    if G is None or G.number_of_nodes() == 0:
        raise ValueError("Graph is empty or None")

    try:
        # Initialize dictionaries for node and global metrics
        node_metrics = {}
        global_metrics = {}

        # Basic network properties
        try:
            global_metrics["is_directed"] = G.is_directed()
            global_metrics["num_nodes"] = G.number_of_nodes()
            global_metrics["num_edges"] = G.number_of_edges()
            global_metrics["density"] = nx.density(G)
            global_metrics["num_weakly_connected_components"] = nx.number_weakly_connected_components(G)
        except Exception as e:
            raise Exception(f"Error computing basic network properties: {str(e)}")
        
        # Component analysis
        try:
            giant = max(nx.weakly_connected_components(G), key=len)
            SG = G.subgraph(giant)
            SG_und = SG.to_undirected()
            
            global_metrics["largest_component_size"] = len(giant)
            global_metrics["largest_component_fraction"] = len(giant) / G.number_of_nodes()
        except Exception as e:
            raise Exception(f"Error in component analysis: {str(e)}")

        # Node-level metrics
        # 1. Degree metrics
        try:
            degrees = []
            for node in G.nodes():
                deg = G.degree(node)
                degrees.append(deg if isinstance(deg, int) else 0)
            node_metrics["degree"] = {node: degrees[i] for i, node in enumerate(G.nodes())}
            
            if G.is_directed():
                in_degrees = []
                out_degrees = []
                for node in G.nodes():
                    in_deg = G.in_degree(node)
                    out_deg = G.out_degree(node)
                    in_degrees.append(in_deg if isinstance(in_deg, int) else 0)
                    out_degrees.append(out_deg if isinstance(out_deg, int) else 0)
                    
                node_metrics["in_degree"] = {node: in_degrees[i] for i, node in enumerate(G.nodes())}
                node_metrics["out_degree"] = {node: out_degrees[i] for i, node in enumerate(G.nodes())}
                global_metrics["avg_in_degree"] = float(mean(in_degrees))
                global_metrics["avg_out_degree"] = float(mean(out_degrees))
        except Exception as e:
            raise Exception(f"Error computing degree metrics: {str(e)}")

        # 2. Centrality metrics
        try:
            node_metrics["betweenness"] = nx.betweenness_centrality(G)
            node_metrics["closeness"] = nx.closeness_centrality(G)
            try:
                node_metrics["eigenvector"] = nx.eigenvector_centrality(G)
            except nx.PowerIterationFailedConvergence:
                print("Warning: Eigenvector centrality failed to converge, using zeros")
                node_metrics["eigenvector"] = {node: 0.0 for node in G.nodes()}
            
            node_metrics["pagerank"] = nx.pagerank(G)
        except Exception as e:
            raise Exception(f"Error computing centrality metrics: {str(e)}")
        
        # 3. Local clustering
        try:
            G_undir = G.to_undirected() if G.is_directed() else G
            node_metrics["clustering"] = nx.clustering(G_undir)
        except Exception as e:
            raise Exception(f"Error computing clustering coefficients: {str(e)}")
        
        # 4. Node eccentricity (in largest component)
        try:
            if nx.is_connected(SG_und):
                node_metrics["eccentricity"] = nx.eccentricity(SG_und)
                
                # Path-based global metrics
                global_metrics["diameter"] = nx.diameter(SG_und)
                global_metrics["radius"] = nx.radius(SG_und)
                global_metrics["avg_path_length"] = nx.average_shortest_path_length(SG_und)
        except Exception as e:
            print(f"Warning: Could not compute path-based metrics: {str(e)}")
            # Not raising error as these metrics are optional
        
        # Global metrics continued
        # 1. Degree statistics
        try:
            global_metrics["avg_degree"] = float(mean(degrees))
            global_metrics["degree_std"] = float(stdev(degrees)) if len(degrees) > 1 else 0.0
            if len(G) > 1:
                global_metrics["degree_centralization"] = float(max(degrees) - mean(degrees)) / (len(G) - 1)
        except Exception as e:
            raise Exception(f"Error computing degree statistics: {str(e)}")
        
        # 2. Centrality statistics
        try:
            global_metrics["avg_betweenness"] = mean(node_metrics["betweenness"].values())
            global_metrics["avg_closeness"] = mean(node_metrics["closeness"].values())
            global_metrics["avg_eigenvector"] = mean(node_metrics["eigenvector"].values())
            global_metrics["avg_pagerank"] = mean(node_metrics["pagerank"].values())
            # Add average eccentricity if eccentricity metrics are available
            if "eccentricity" in node_metrics:
                global_metrics["avg_eccentricity"] = mean(node_metrics["eccentricity"].values())
        except Exception as e:
            raise Exception(f"Error computing centrality statistics: {str(e)}")
        
        # 3. Clustering metrics
        try:
            global_metrics["avg_clustering"] = nx.average_clustering(G_undir)
            global_metrics["transitivity"] = nx.transitivity(G_undir)
        except Exception as e:
            raise Exception(f"Error computing global clustering metrics: {str(e)}")
        
        # 4. Assortativity
        try:
            global_metrics["degree_assortativity"] = nx.degree_assortativity_coefficient(G)
        except Exception as e:
            print(f"Warning: Could not compute assortativity: {str(e)}")
            global_metrics["degree_assortativity"] = None
            
        # Create DataFrames
        try:
            # Node-level DataFrame
            node_stats = []
            for node in G.nodes():
                node_stat = {
                    "node": node,
                    "degree": node_metrics["degree"][node],
                    "betweenness": node_metrics["betweenness"][node],
                    "closeness": node_metrics["closeness"][node],
                    "eigenvector": node_metrics["eigenvector"][node],
                    "pagerank": node_metrics["pagerank"][node],
                    "clustering": node_metrics["clustering"][node]
                }
                if G.is_directed():
                    node_stat["in_degree"] = node_metrics["in_degree"][node]
                    node_stat["out_degree"] = node_metrics["out_degree"][node]
                if "eccentricity" in node_metrics and node in node_metrics["eccentricity"]:
                    node_stat["eccentricity"] = node_metrics["eccentricity"][node]
                    
                node_stats.append(node_stat)
                
            node_stats_df = pd.DataFrame(node_stats)
            # Set the node name as the index for easier lookup
            node_stats_df.set_index('node', inplace=True)
            
            # Global metrics DataFrame
            global_stats_df = pd.DataFrame([global_metrics])
            
            return node_stats_df, global_stats_df
            
        except Exception as e:
            raise Exception(f"Error creating output DataFrames: {str(e)}")
        
    except Exception as e:
        error_msg = f"Error in network metrics computation: {str(e)}"
        print(error_msg)
        raise


def _csr32(G, nodelist):
    A = nx.to_scipy_sparse_array(G, nodelist=nodelist, format="csr")
    return csr_matrix((A.data, A.indices.astype(np.int32), A.indptr.astype(np.int32)), shape=A.shape)


def _betweenness(G):
    if USE_GPU:
        try:
            return nx.betweenness_centrality(G, backend="cugraph")
        except Exception as e:                       # no GPU / backend not installed -> CPU, same values
            print(f"[metrics] cugraph betweenness unavailable ({type(e).__name__}), using networkx")
    return nx.betweenness_centrality(G)


def _closeness_from_matrix(G):
    """networkx closeness_centrality(G) for a DiGraph (incoming distances, wf_improved=True)."""
    nodes = list(G.nodes())
    D = shortest_path(_csr32(G, nodes), method="D", directed=True, unweighted=True)
    n = len(nodes)
    out = {}
    for j, u in enumerate(nodes):
        col = D[:, j]
        fin = np.isfinite(col)
        reach, tot = int(fin.sum()), col[fin].sum()
        out[u] = (reach - 1) / tot * (reach - 1) / (n - 1) if tot > 0 and n > 1 else 0.0
    return out


def _path_metrics_from_matrix(SG_und):
    """eccentricity, diameter, radius, average_shortest_path_length of a connected undirected graph."""
    nodes = list(SG_und.nodes())
    U = shortest_path(_csr32(SG_und, nodes), method="D", directed=False, unweighted=True)
    ecc = U.max(axis=1)
    m = len(nodes)
    return ({u: int(e) for u, e in zip(nodes, ecc)}, int(ecc.max()), int(ecc.min()),
            float(U.sum() / (m * (m - 1))))


def compute_network_metrics(G: nx.DiGraph) -> tuple[pd.DataFrame, pd.DataFrame]:
    if G is None or G.number_of_nodes() == 0:
        raise ValueError("Graph is empty or None")
    node_metrics, global_metrics = {}, {}

    global_metrics["is_directed"] = G.is_directed()
    global_metrics["num_nodes"] = G.number_of_nodes()
    global_metrics["num_edges"] = G.number_of_edges()
    global_metrics["density"] = nx.density(G)
    global_metrics["num_weakly_connected_components"] = nx.number_weakly_connected_components(G)

    giant = max(nx.weakly_connected_components(G), key=len)
    SG = G.subgraph(giant)
    SG_und = SG.to_undirected()
    global_metrics["largest_component_size"] = len(giant)
    global_metrics["largest_component_fraction"] = len(giant) / G.number_of_nodes()

    degrees = [G.degree(n) if isinstance(G.degree(n), int) else 0 for n in G.nodes()]
    node_metrics["degree"] = dict(zip(G.nodes(), degrees))
    if G.is_directed():
        in_d = [G.in_degree(n) if isinstance(G.in_degree(n), int) else 0 for n in G.nodes()]
        out_d = [G.out_degree(n) if isinstance(G.out_degree(n), int) else 0 for n in G.nodes()]
        node_metrics["in_degree"] = dict(zip(G.nodes(), in_d))
        node_metrics["out_degree"] = dict(zip(G.nodes(), out_d))
        global_metrics["avg_in_degree"] = float(mean(in_d))
        global_metrics["avg_out_degree"] = float(mean(out_d))

    node_metrics["betweenness"] = _betweenness(G)
    node_metrics["closeness"] = (_closeness_from_matrix(G) if G.is_directed()
                                 else nx.closeness_centrality(G))
    try:
        node_metrics["eigenvector"] = nx.eigenvector_centrality(G)
    except nx.PowerIterationFailedConvergence:
        print("Warning: Eigenvector centrality failed to converge, using zeros")
        node_metrics["eigenvector"] = {n: 0.0 for n in G.nodes()}
    node_metrics["pagerank"] = nx.pagerank(G)

    G_undir = G.to_undirected() if G.is_directed() else G
    node_metrics["clustering"] = nx.clustering(G_undir)

    try:
        if nx.is_connected(SG_und):
            ecc, diam, rad, apl = _path_metrics_from_matrix(SG_und)
            node_metrics["eccentricity"] = ecc
            global_metrics["diameter"], global_metrics["radius"], global_metrics["avg_path_length"] = diam, rad, apl
    except Exception as e:
        print(f"Warning: Could not compute path-based metrics: {str(e)}")

    global_metrics["avg_degree"] = float(mean(degrees))
    global_metrics["degree_std"] = float(stdev(degrees)) if len(degrees) > 1 else 0.0
    if len(G) > 1:
        global_metrics["degree_centralization"] = float(max(degrees) - mean(degrees)) / (len(G) - 1)
    global_metrics["avg_betweenness"] = mean(node_metrics["betweenness"].values())
    global_metrics["avg_closeness"] = mean(node_metrics["closeness"].values())
    global_metrics["avg_eigenvector"] = mean(node_metrics["eigenvector"].values())
    global_metrics["avg_pagerank"] = mean(node_metrics["pagerank"].values())
    if "eccentricity" in node_metrics:
        global_metrics["avg_eccentricity"] = mean(node_metrics["eccentricity"].values())
    global_metrics["avg_clustering"] = nx.average_clustering(G_undir)
    global_metrics["transitivity"] = nx.transitivity(G_undir)
    try:
        global_metrics["degree_assortativity"] = nx.degree_assortativity_coefficient(G)
    except Exception as e:
        print(f"Warning: Could not compute assortativity: {str(e)}")
        global_metrics["degree_assortativity"] = None

    rows = []
    for n in G.nodes():
        r = {"node": n, "degree": node_metrics["degree"][n], "betweenness": node_metrics["betweenness"][n],
             "closeness": node_metrics["closeness"][n], "eigenvector": node_metrics["eigenvector"][n],
             "pagerank": node_metrics["pagerank"][n], "clustering": node_metrics["clustering"][n]}
        if G.is_directed():
            r["in_degree"], r["out_degree"] = node_metrics["in_degree"][n], node_metrics["out_degree"][n]
        if "eccentricity" in node_metrics and n in node_metrics["eccentricity"]:
            r["eccentricity"] = node_metrics["eccentricity"][n]
        rows.append(r)
    node_stats_df = pd.DataFrame(rows).set_index("node")
    return node_stats_df, pd.DataFrame([global_metrics])


# ------------------------------------------------------------------ check against plain networkx
def _reference(G):
    """The original calls, unchanged, for comparison."""
    giant = max(nx.weakly_connected_components(G), key=len)
    SG_und = G.subgraph(giant).to_undirected()
    ecc = nx.eccentricity(SG_und)
    return {"betweenness": nx.betweenness_centrality(G), "closeness": nx.closeness_centrality(G),
            "eccentricity": ecc, "diameter": nx.diameter(SG_und, e=ecc), "radius": nx.radius(SG_und, e=ecc),
            "avg_path_length": nx.average_shortest_path_length(SG_und)}


# def create_degree_distribution_plot(degrees: list, return_png_bytes: bool = False) -> Figure | tuple[Figure, bytes]:
#     """
#     Create a degree distribution plot showing the frequency of node degrees.
    
#     This function generates a log-log plot of degree distribution, which is useful
#     for identifying whether the network follows a power-law distribution.
#     If return_png_bytes is True, the function will return the plot as a PNG bytes object.
    
#     Args:
#         degrees: List of node degrees
#         return_png_bytes: bool
        
#     Returns:
#         plt.Figure | tuple[plt.Figure, bytes]: Figure object or tuple of (Figure, PNG bytes)
        
#     Raises:
#         Exception: If plot creation fails
#     """
#     try:
#         if not degrees:
#             raise ValueError("Degree list is empty")
            
#         degree_distribution_plot = plt.figure()
#         counts, bins, _ = plt.hist(degrees, bins=30)
#         plt.xscale('log')
        
#         # Only use log scale for y-axis if there are positive values
#         if any(count > 0 for count in counts):
#             plt.yscale('log')
#         else:
#             print("Warning: No positive values in degree distribution, using linear scale for y-axis")
            
#         plt.xlabel("Degree")
#         plt.ylabel("Count")
#         plt.title("Degree distribution")
#         plt.tight_layout()
        
#         # Convert to PNG bytes and close figure to prevent memory leaks
#         if return_png_bytes:    
#             buffer = BytesIO()
#             degree_distribution_plot.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
#             png_bytes = buffer.getvalue()
#             plt.close(degree_distribution_plot)
#             buffer.close()
#             return degree_distribution_plot, png_bytes
#         else:
#             return degree_distribution_plot
        
#     except Exception as e:
#         error_msg = f"Error creating degree distribution plot: {str(e)}"
#         print(error_msg)
#         raise Exception(error_msg)


# def create_hub_vs_bridge_plot(degrees, bet, return_png_bytes: bool = False) -> Figure | tuple[Figure, bytes]:
#     """
#     Create a scatter plot comparing node degrees vs betweenness centrality.
    
#     This plot helps identify nodes that are both hubs (high degree) and bridges
#     (high betweenness), which are important for network structure and function.
#     If return_png_bytes is True, the function will return the plot as a PNG bytes object.
    
#     Args:
#         degrees: List of node degrees
#         bet: Dictionary of betweenness centrality values
#         return_png_bytes: bool
        
#     Returns:
#         plt.Figure | tuple[plt.Figure, bytes]: Figure object or tuple of (Figure, PNG bytes)
        
#     Raises:
#         Exception: If plot creation fails
#     """
#     try:
#         if not degrees or not bet:
#             raise ValueError("Degree list or betweenness dictionary is empty")
            
#         if len(degrees) != len(bet):
#             raise ValueError("Degree list and betweenness dictionary have different lengths")
            
#         hub_vs_bridge_plot = plt.figure()
#         plt.scatter(degrees, list(bet.values()), alpha=0.5)
#         plt.xscale('log')
        
#         # Only use log scale for y-axis if there are positive values
#         bet_values = list(bet.values())
#         if any(val > 0 for val in bet_values):
#             plt.yscale('log')
#         else:
#             print("Warning: No positive values in betweenness centrality, using linear scale for y-axis")
            
#         plt.xlabel("Degree")
#         plt.ylabel("Betweenness")
#         plt.title("Hub vs bridge")
#         plt.tight_layout()

#         # Convert to PNG bytes and close figure to prevent memory leaks
#         if return_png_bytes:
#             buffer = BytesIO()
#             hub_vs_bridge_plot.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
#             png_bytes = buffer.getvalue()
#             plt.close(hub_vs_bridge_plot)
#             buffer.close()
#             return hub_vs_bridge_plot, png_bytes
#         else:
#             return hub_vs_bridge_plot
        
#     except Exception as e:
#         error_msg = f"Error creating hub vs bridge plot: {str(e)}"
#         print(error_msg)
#         raise Exception(error_msg)
    

# def create_network_view_plot(G, degrees=None, return_png_bytes: bool = False) -> Figure | tuple[Figure, bytes]:
#     """
#     Create a visual representation of the network structure.
    
#     This function generates a spring layout visualization of the network where
#     node sizes are proportional to their degrees, providing an intuitive view
#     of network topology and node importance.
#     If return_png_bytes is True, the function will return the plot as a PNG bytes object.
    
#     Args:
#         G: NetworkX graph object
#         degrees: Optional list of node degrees for sizing. If None, will be computed.
#         return_png_bytes: bool  
#     Returns:
#         plt.Figure | tuple[plt.Figure, bytes]: Figure object or tuple of (Figure, PNG bytes)
        
#     Raises:
#         Exception: If plot creation fails
#     """
#     try:
#         if G is None or G.number_of_nodes() == 0:
#             raise ValueError("Graph is empty or None")
            
#         # Compute degrees if not provided
#         if degrees is None:
#             degrees = [d for _, d in G.degree()]
            
#         network_view_plot = plt.figure()
#         pos = nx.spring_layout(G, k=0.15, seed=1)
        
#         # Draw nodes with size proportional to degree
#         nx.draw_networkx_nodes(G, pos, node_size=[d*5 for d in degrees],
#                                 node_color='skyblue', alpha=0.8)
        
#         # Draw edges
#         nx.draw_networkx_edges(G, pos, width=0.2, alpha=0.4)
        
#         plt.axis('off')
#         plt.tight_layout()
        
#         # Convert to PNG bytes and close figure to prevent memory leaks
#         if return_png_bytes:
#             buffer = BytesIO()
#             network_view_plot.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
#             png_bytes = buffer.getvalue()
#             plt.close(network_view_plot)
#             buffer.close()
#             return network_view_plot, png_bytes
#         else:
#             return network_view_plot
        
#     except Exception as e:
#         error_msg = f"Error creating network view plot: {str(e)}"
#         print(error_msg)
#         raise Exception(error_msg)



