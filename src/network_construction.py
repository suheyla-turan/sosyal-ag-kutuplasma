"""Sosyal ag insasi: dugum/kenar, self-loop ayrimi, duygu katmanli agirlik
(W yanit sayisi; W_abs, W+, W- duygu skoru mutlak degeri), Gdir / Gpos / Gneg ve ag topolojisi metrikleri."""
import numpy as np
import pandas as pd
import networkx as nx
from pathlib import Path

COLS = dict(
    author="user_id",                 # Source (yanitlayan)
    target="target_user_id",          # Target (yanit verilen yorumun sahibi)
    is_reply="is_reply",
    video="video_id",
    score="sentiment_score",
    label="predicted_sentiment",
)

LABEL_MAP = {
    "positive": 1, "pozitif": 1, "pos": 1, "olumlu": 1, "+": 1, "1": 1,
    "negative": -1, "negatif": -1, "neg": -1, "olumsuz": -1, "-": -1, "-1": -1,
    "neutral": 0, "notr": 0, "nötr": 0, "neu": 0, "tarafsiz": 0, "tarafsız": 0, "0": 0,
}


def load_replies(path, c=COLS):
    df = pd.read_csv(path, encoding="utf-8-sig", dtype={c["author"]: str, c["target"]: str})
    df[c["is_reply"]] = df[c["is_reply"]].astype(str).str.lower().eq("true")
    print("Toplam satir:", len(df), "| yanit:", int(df[c["is_reply"]].sum()))
    print("Duygu etiketi dagilimi:\n", df[c["label"]].value_counts(dropna=False))
    print("Skor ozeti:\n", df[c["score"]].describe().round(3))

    rep = df[df[c["is_reply"]] & df[c["target"]].notna() & (df[c["target"]] != "")].copy()
    lab = rep[c["label"]].astype(str).str.strip().str.lower().map(LABEL_MAP)
    if lab.isna().any():
        bad = rep.loc[lab.isna(), c["label"]].unique()
        raise ValueError(f"LABEL_MAP'te olmayan etiketler: {bad}. LABEL_MAP'e ekle.")
    rep["sign"] = lab.astype(int)
    rep["score"] = rep[c["score"]].astype(float)
    return rep


def build_edge_list(rep, c=COLS):
    """Yanit bazli tablo -> (Source, Target) bazli kenar listesi."""
    rep = rep.rename(columns={c["author"]: "Source", c["target"]: "Target"})
    rep["is_self_loop"] = rep["Source"] == rep["Target"]
    rep["n_pos"] = (rep["sign"] == 1).astype(int)
    rep["n_neg"] = (rep["sign"] == -1).astype(int)
    rep["n_neu"] = (rep["sign"] == 0).astype(int)
    rep["pos_s"] = rep["score"].abs().where(rep["sign"] == 1, 0.0)   # W+ katkisi
    rep["neg_s"] = rep["score"].abs().where(rep["sign"] == -1, 0.0)  # W- katkisi
    rep["abs_s"] = rep["score"].abs()                                 # W_abs katkisi (notr dahil)

    edges = (rep.groupby(["Source", "Target", "is_self_loop"], as_index=False)
             .agg(W=("sign", "size"),                # yanit sayisi (etkilesim hacmi)
                  W_abs=("abs_s", "sum"),            # Gdir agirligi: tum yanitlarin |skor| toplami
                  n_pos=("n_pos", "sum"), n_neg=("n_neg", "sum"), n_neu=("n_neu", "sum"),
                  W_pos=("pos_s", "sum"),            # pozitif duygu yogunlugu
                  W_neg=("neg_s", "sum"),            # negatif duygu yogunlugu
                  net_sentiment=("score", "sum"),
                  mean_score=("score", "mean"),
                  video_count=(c["video"], "nunique")))
    print(f"Yanit: {int(edges.W.sum())} | self-loop yanit: "
          f"{int(edges.loc[edges.is_self_loop, 'W'].sum())} | "
          f"self-loop disi yanit: {int(edges.loc[~edges.is_self_loop, 'W'].sum())} "
          f"(beklenen 9186) | benzersiz kenar (self-loop disi): "
          f"{int((~edges.is_self_loop).sum())} (beklenen 6048)")
    return edges


def _graph(e, wcol):
    e = e.assign(weight=e[wcol])
    return nx.from_pandas_edgelist(e, "Source", "Target", edge_attr=True,
                                   create_using=nx.DiGraph)


def build_graphs(edges):
    """Self-loop'lar cikarilir. Agirlik her agda duygu skorunun mutlak degeri:
    Gdir: tum yanitlarin |skor| toplami (W_abs), Gpos: W+, Gneg: W-.
    Yanit sayisi (W) her kenarda ayri bir oznitelik olarak durur."""
    e = edges[~edges["is_self_loop"]]
    return {"Gdir": _graph(e, "W_abs"),
            "Gpos": _graph(e[e["W_pos"] > 0], "W_pos"),
            "Gneg": _graph(e[e["W_neg"] > 0], "W_neg")}


# Gdir'in iki agirligi: algoritmalar hangisini kullanacagini bu adlarla secer.
# Ag tektir; her kenar iki agirligi birden tasir (W ve W_abs).
GDIR_WEIGHTS = {"skor": "W_abs",   # varsayilan: tum yanitlarin |duygu skoru| toplami
                "sayi": "W"}       # yanit sayisi
# Agirliga bagli olan ag metrikleri (Gdir icin iki kez, "_sayi" ekiyle de raporlanir)
WEIGHTED_STATS = ["louvain_communities", "modularity", "largest_wcc_louvain_communities",
                  "largest_wcc_modularity", "total_weight"]


def with_weight(G, attr):
    """Ayni ag, 'weight' olarak kenarin baska bir ozniteligi secilmis hali (kopya).
    Ornek: with_weight(graphs["Gdir"], "W") -> yanit sayisi agirlikli Gdir."""
    H = G.copy()
    for _, _, d in H.edges(data=True):
        d["weight"] = d[attr]
    return H


def _undirected_sum(G):
    U = nx.Graph()
    U.add_nodes_from(G.nodes)
    for u, v, d in G.edges(data=True):
        w = d["weight"] + (U[u][v]["weight"] if U.has_edge(u, v) else 0)
        U.add_edge(u, v, weight=w)
    return U


def graph_stats(G):
    n, m = G.number_of_nodes(), G.number_of_edges()
    if n == 0:
        return {"nodes": 0, "edges": 0}
    U = _undirected_sum(G)
    wcc = list(nx.weakly_connected_components(G))
    big = max(wcc, key=len)
    comms = nx.community.louvain_communities(U, weight="weight", seed=42)
    Ub = U.subgraph(big)
    comms_b = nx.community.louvain_communities(Ub, weight="weight", seed=42)
    try:
        assort = nx.degree_assortativity_coefficient(G)
    except Exception:
        assort = np.nan
    return {
        "nodes": n, "edges": m,
        "density": nx.density(G),
        "avg_degree_in_or_out": m / n,
        "reciprocity": nx.reciprocity(G),
        "weakly_connected_components": len(wcc),
        "largest_wcc_size": len(big),
        "largest_wcc_ratio": len(big) / n,
        "strongly_connected_components": nx.number_strongly_connected_components(G),
        "avg_clustering_undirected": nx.average_clustering(U),
        "transitivity_undirected": nx.transitivity(U),
        "degree_assortativity": assort,
        "louvain_communities": len(comms),
        "modularity": nx.community.modularity(U, comms, weight="weight"),
        "largest_wcc_louvain_communities": len(comms_b),
        "largest_wcc_modularity": nx.community.modularity(Ub, comms_b, weight="weight"),
        "total_weight": sum(d["weight"] for _, _, d in G.edges(data=True)),
    }


def network_stats(edges, graphs):
    st = pd.DataFrame({k: pd.Series(graph_stats(G)) for k, G in graphs.items()})
    # Gdir'in agirliga bagli metrikleri yanit sayisi agirligiyla da (satir adi: <metrik>_sayi)
    alt = graph_stats(with_weight(graphs["Gdir"], GDIR_WEIGHTS["sayi"]))
    st = pd.concat([st, pd.DataFrame({"Gdir": {f"{k}_sayi": alt[k] for k in WEIGHTED_STATS}})])
    ns = edges[~edges.is_self_loop]
    tot = ns.W.sum()
    extra = pd.DataFrame({"Gdir": {
        "self_loop_edges": int(edges.is_self_loop.sum()),
        "self_loop_replies": int(edges.loc[edges.is_self_loop, "W"].sum()),
        "replies_without_selfloop": int(tot),
        "pos_reply_ratio": ns.n_pos.sum() / tot,
        "neg_reply_ratio": ns.n_neg.sum() / tot,
        "neu_reply_ratio": ns.n_neu.sum() / tot,
        "pos_to_neg_ratio": ns.n_pos.sum() / max(ns.n_neg.sum(), 1),
    }})
    return pd.concat([st, extra]).rename_axis("metric")


def run(data_path, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rep = load_replies(data_path)
    edges = build_edge_list(rep)
    edges.to_csv(out / "edges.csv", index=False, encoding="utf-8-sig")
    graphs = build_graphs(edges)
    stats = network_stats(edges, graphs)
    stats.to_csv(out / "network_stats.csv", encoding="utf-8-sig")
    return edges, graphs, stats
