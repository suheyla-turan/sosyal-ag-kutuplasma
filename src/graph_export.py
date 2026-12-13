"""Dugum tablosu (nodes.csv) ve Gephi GEXF dosyalari.

Ag insasi not defterindeki "Dugum tablosu / GEXF" hucresinin aynisidir; main.py
tarafindan cagrilabilmesi icin modüle tasindi (davranis degismedi)."""
from pathlib import Path

import pandas as pd
import networkx as nx

import centrality_analysis as cen


def node_table(df, edges, graphs):
    users = sorted(set(df.user_id.dropna()) | set(df.target_user_id.dropna()) - {""})
    nodes = pd.DataFrame({"user_id": users})
    ns = edges[~edges.is_self_loop]
    nodes["comment_count"] = nodes.user_id.map(df.user_id.value_counts()).fillna(0).astype(int)
    nodes["sent_replies"] = nodes.user_id.map(ns.groupby("Source").W.sum()).fillna(0).astype(int)
    nodes["received_replies"] = nodes.user_id.map(ns.groupby("Target").W.sum()).fillna(0).astype(int)
    nodes["self_loop_replies"] = nodes.user_id.map(
        edges[edges.is_self_loop].groupby("Source").W.sum()).fillna(0).astype(int)
    for g in ["Gdir", "Gpos", "Gneg"]:
        nodes[f"in_{g}"] = nodes.user_id.isin(graphs[g].nodes)
    # Louvain topluluk etiketi (Gdir, yonsuz agirlikli izdusum)
    U = cen._undirected_sum(graphs["Gdir"])
    comms = nx.community.louvain_communities(U, weight="weight", seed=42)
    cmap = {u: i for i, c in enumerate(comms) for u in c}
    nodes["louvain_gdir"] = nodes.user_id.map(cmap)
    return nodes, cmap


def write_gexf(graphs, cmap, graphs_dir):
    graphs_dir = Path(graphs_dir)
    graphs_dir.mkdir(parents=True, exist_ok=True)
    for name, G in graphs.items():
        H = nx.DiGraph()
        for n in G.nodes:
            H.add_node(n, louvain=int(cmap.get(n, -1)))
        for u, v, d in G.edges(data=True):
            H.add_edge(u, v, weight=float(d["weight"]), W=int(d["W"]),
                       W_pos=float(d["W_pos"]), W_neg=float(d["W_neg"]))
        nx.write_gexf(H, graphs_dir / f"{name}.gexf")


def run(data_path, edges, graphs, tables_dir, graphs_dir):
    df = pd.read_csv(data_path, encoding="utf-8-sig")
    nodes, cmap = node_table(df, edges, graphs)
    nodes.to_csv(Path(tables_dir) / "nodes.csv", index=False, encoding="utf-8-sig")
    write_gexf(graphs, cmap, graphs_dir)
    return nodes
