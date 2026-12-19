"""Merkeziyet olcutleri: in-degree, out-degree, betweenness, closeness,
PageRank, eigenvector (yonsuz izdusum) + HITS hub/authority.
Gdir'de agirliga bagli olcutler iki agirlikla da verilir: sutun adi ekisiz ise
|duygu skoru| toplami (W_abs), "_sayi" ekli ise yanit sayisi (W) agirliklidir.
Eigenvector ve HITS, ag cok sayida kopuk parcadan olustugu icin yalnizca
en buyuk zayif bagli bilesende hesaplanir (diger dugumler NaN)."""
import numpy as np
import pandas as pd
import networkx as nx
from pathlib import Path


def _dist_graph(G):
    """Betweenness/closeness icin guclu bag = kisa mesafe (1/agirlik)."""
    H = G.copy()
    for _, _, d in H.edges(data=True):
        d["dist"] = 1.0 / d["weight"] if d["weight"] > 0 else np.inf
    return H


def _undirected_sum(G):
    U = nx.Graph()
    U.add_nodes_from(G.nodes)
    for u, v, d in G.edges(data=True):
        w = d["weight"] + (U[u][v]["weight"] if U.has_edge(u, v) else 0)
        U.add_edge(u, v, weight=w)
    return U


def _with_weight(G, attr):
    """Ayni ag, 'weight' olarak kenarin baska bir ozniteligi secilmis hali (kopya)."""
    H = G.copy()
    for _, _, d in H.edges(data=True):
        d["weight"] = d[attr]
    return H


def _largest_wcc(G):
    return G.subgraph(max(nx.weakly_connected_components(G), key=len)).copy()


def _spectral_on_lwcc(G):
    """Eigenvector (yonsuz) ve HITS: sadece en buyuk bilesen."""
    B = _largest_wcc(G)
    nan = {v: np.nan for v in G}
    try:
        eig = nx.eigenvector_centrality(_undirected_sum(B), max_iter=10000,
                                        tol=1e-10, weight="weight")
    except Exception:
        try:
            eig = nx.eigenvector_centrality_numpy(_undirected_sum(B), weight="weight")
        except Exception:
            eig = {}
    try:
        hub, auth = nx.hits(B, max_iter=10000, tol=1e-12, normalized=True)
    except Exception:
        hub, auth = {}, {}
    full = lambda d: {v: d.get(v, np.nan) for v in G}
    return full(eig), full(hub), full(auth), set(B.nodes)


def compute_centralities(G, k_sample=None):
    if G.number_of_nodes() == 0:
        return pd.DataFrame()
    H = _dist_graph(G)
    eig, hub, auth, lwcc = _spectral_on_lwcc(G)
    df = pd.DataFrame({
        "in_degree": nx.in_degree_centrality(G),
        "out_degree": nx.out_degree_centrality(G),
        "betweenness": nx.betweenness_centrality(H, weight="dist", k=k_sample, seed=42),
        "closeness": nx.closeness_centrality(H, distance="dist"),
        "pagerank": nx.pagerank(G, weight="weight"),
        "eigenvector_lwcc": eig,
        "hits_hub_lwcc": hub,
        "hits_authority_lwcc": auth,
        "in_strength": dict(G.in_degree(weight="weight")),
        "out_strength": dict(G.out_degree(weight="weight")),
    })
    df["in_largest_wcc"] = [v in lwcc for v in df.index]
    df.index.name = "user_id"
    return df.reset_index()


# Agirliga bagli sutunlar (in_degree / out_degree agirliksizdir, iki agirlikta aynidir)
WEIGHTED_COLS = ["betweenness", "closeness", "pagerank", "eigenvector_lwcc",
                 "hits_hub_lwcc", "hits_authority_lwcc", "in_strength", "out_strength"]


def run(graphs, out_dir, k_sample=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    parts = []
    for name, G in graphs.items():
        print(name, G.number_of_nodes(), "dugum")
        r = compute_centralities(G, k_sample)
        if name == "Gdir":
            # Ayni ag, yanit sayisi agirligiyla: agirliga bagli sutunlar "_sayi" ekiyle yan yana
            alt = compute_centralities(_with_weight(G, "W"), k_sample).set_index("user_id")
            for c in WEIGHTED_COLS:
                r[f"{c}_sayi"] = r.user_id.map(alt[c])
        r.insert(0, "graph", name)
        parts.append(r)
    res = pd.concat(parts, ignore_index=True)
    res.to_csv(out / "centrality_results.csv", index=False, encoding="utf-8-sig")
    return res
