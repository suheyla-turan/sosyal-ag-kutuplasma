"""advanced_network_analysis birim testleri + uretilmis ciktilarin matematiksel tutarliligi.

Calistirma (proje klasorunde):  python -m pytest tests -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import networkx as nx
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import advanced_network_analysis as ana  # noqa: E402

T = ROOT / "outputs" / "tables"


# ------------------------------------------------------------------ girdi kontrolleri
def test_check_graph_rejects_bad_input():
    with pytest.raises(TypeError):
        ana._check_graph(nx.Graph([(1, 2)]))
    with pytest.raises(ValueError):
        ana._check_graph(nx.DiGraph())
    with pytest.raises(ValueError):
        ana._check_graph(nx.DiGraph([(1, 1), (1, 2)]))


def test_undirected_simple_merges_reciprocal_edges():
    G = nx.DiGraph([(1, 2), (2, 1), (2, 3)])
    U = ana.undirected_simple(G)
    assert U.number_of_edges() == 2 and set(U.nodes) == {1, 2, 3}


# ------------------------------------------------------------------ derece
def test_degree_distribution_and_ccdf():
    d = ana.degree_distribution([0, 1, 1, 2, 5])
    assert d["count"].sum() == 5
    assert np.isclose(d["pk"].sum(), 1)
    assert np.isclose(d["ccdf"].iloc[0], 1) and np.isclose(d["ccdf"].iloc[-1], 0.2)
    with pytest.raises(ValueError):
        ana.degree_distribution([1, -1])


def test_heterogeneity_regular_vs_star():
    reg = ana.heterogeneity([3] * 10)
    assert np.isclose(reg["kappa"], 1) and np.isclose(reg["gini"], 0)
    star = ana.heterogeneity([9] + [1] * 9)
    assert star["kappa"] > 2 and star["max_over_mean"] == 9 / 1.8


def test_degree_table_sums():
    G = nx.DiGraph([(1, 2), (3, 2), (2, 4)])
    for u, v in G.edges:
        G[u][v]["weight"] = 0.5
    t = ana.degree_table(G)
    assert t.in_degree.sum() == t.out_degree.sum() == 3
    assert np.isclose(t.in_strength.sum(), 1.5)


# ------------------------------------------------------------------ guc kanunu
def test_discrete_powerlaw_sampler_respects_xmin():
    x = ana.sample_discrete_powerlaw(5000, 2.5, 3, np.random.default_rng(0))
    assert x.min() >= 3


def test_powerlaw_recovers_alpha_on_synthetic_data():
    x = ana.sample_discrete_powerlaw(4000, 2.5, 1, np.random.default_rng(1))
    r, _ = ana.powerlaw_test(x, n_boot=30, seed=1)
    assert abs(r["alpha"] - 2.5) < 0.15
    assert r["gof_p"] >= 0.1                       # gercek guc kanunu reddedilmemeli


def test_powerlaw_rejected_for_exponential_data():
    x = np.random.default_rng(2).geometric(0.3, 4000).astype(float)
    r, _ = ana.powerlaw_test(x, n_boot=30, seed=2)
    assert "daha iyi" in r["verdict"] or "reddedildi" in r["verdict"]
    assert not r["verdict"].startswith("guc kanunu reddedilmedi ve")


def test_powerlaw_needs_enough_data():
    with pytest.raises(ValueError):
        ana.powerlaw_test([1, 2, 3])


# ------------------------------------------------------------------ kucuk dunya
def test_path_stats_on_path_graph():
    L, D = ana.path_stats(nx.path_graph(4))
    assert np.isclose(L, 20 / 12) and D == 3
    with pytest.raises(ValueError):
        ana.path_stats(nx.Graph([(0, 1), (2, 3)]))


def test_connected_er_matches_n_m_and_is_connected():
    G = ana.connected_er(200, 260, np.random.default_rng(0))
    assert G.number_of_nodes() == 200 and G.number_of_edges() == 260 and nx.is_connected(G)
    with pytest.raises(ValueError):
        ana.connected_er(10, 5, np.random.default_rng(0))


def test_connected_configuration_preserves_degrees_and_connectivity():
    U = nx.connected_watts_strogatz_graph(150, 4, 0.2, seed=0)
    H = ana.connected_configuration(U, np.random.default_rng(0), swaps_per_edge=3)
    assert sorted(d for _, d in U.degree()) == sorted(d for _, d in H.degree())
    assert nx.is_connected(H) and H.number_of_edges() == U.number_of_edges()


def test_watts_strogatz_not_applicable_when_mean_degree_two():
    k, why = ana.watts_strogatz_reference(1000, 1100)
    assert k is None and "C=0" in why
    k, _ = ana.watts_strogatz_reference(1000, 3000)
    assert k == 6


def test_null_samples_reproducible_with_seed():
    U = nx.connected_watts_strogatz_graph(80, 4, 0.2, seed=0)
    a, _ = ana.null_samples(U, n_samples=2, seed=7, louvain=False)
    b, _ = ana.null_samples(U, n_samples=2, seed=7, louvain=False)
    pd.testing.assert_frame_equal(a, b)


def test_small_world_verdict_needs_clustering():
    real = pd.Series({"transitivity": 0.006})
    r = {"lambda": 0.8, "gamma_transitivity": 10.0}
    assert "degil" in ana.small_world_verdict(r, real)             # sigma>1 olsa da C mutlak olarak cok dusuk
    real = pd.Series({"transitivity": 0.3})
    assert ana.small_world_verdict(r, real) == "kucuk dunya"


# ------------------------------------------------------------------ k-core
def test_kcore_on_clique_with_tail():
    G = nx.DiGraph(nx.complete_graph(4).to_directed())
    G.add_edge(3, 10)
    kc = ana.kcore_table(G)
    assert kc.set_index("user_id").core.to_dict() == {0: 3, 1: 3, 2: 3, 3: 3, 10: 1}
    d = ana.kcore_distribution(kc)
    assert d.core_size.iloc[0] == 5 and d.core_size.iloc[-1] == 4


# ------------------------------------------------------------------ uretilen ciktilar (varsa)
needs_outputs = pytest.mark.skipif(not (T / "topology_powerlaw.csv").exists(),
                                   reason="once: python main.py --steps topoloji")


@needs_outputs
def test_outputs_consistent_with_network_stats():
    ns = pd.read_csv(T / "network_stats.csv", encoding="utf-8-sig", index_col=0)
    real = pd.read_csv(T / "topology_smallworld_real.csv", encoding="utf-8-sig").set_index("graph")
    dist = pd.read_csv(T / "topology_degree_distribution.csv", encoding="utf-8-sig")
    kd = pd.read_csv(T / "topology_kcore_distribution.csv", encoding="utf-8-sig")
    for g in ("Gdir", "Gpos", "Gneg"):
        n, m = ns.loc["nodes", g], ns.loc["edges", g]
        assert real.loc[g, "n"] == ns.loc["largest_wcc_size", g]          # en buyuk bilesen ayni
        assert real.loc[g, "components"] == ns.loc["weakly_connected_components", g]
        assert np.isclose(real.loc[g, "reciprocity"], ns.loc["reciprocity", g])
        for kind in ("in", "out", "total"):
            d = dist[(dist.graph == g) & (dist.kind == kind)]
            assert d["count"].sum() == n
        d = dist[(dist.graph == g) & (dist.kind == "in")]
        assert (d.k * d["count"]).sum() == m                              # sum k_in = m
        assert kd[(kd.graph == g) & (kd.k == 1)].core_size.iloc[0] == n


@needs_outputs
def test_random_comparison_well_formed():
    c = pd.read_csv(T / "topology_random_comparison.csv", encoding="utf-8-sig")
    s = pd.read_csv(T / "topology_random_samples.csv", encoding="utf-8-sig")
    assert set(c.model) >= {"ER_bagli", "konfig_bagli", "yonlu_konfig"}
    # derece korunan model en buyuk dereceyi ve n, m'yi birebir korumali
    k = c[(c.model == "konfig_bagli") & (c.metric.isin(["n", "m", "max_degree", "kappa"]))]
    assert np.allclose(k.real, k.null_mean)
    e = c[(c.model == "ER_bagli") & (c.metric.isin(["n", "m"]))]
    assert np.allclose(e.real, e.null_mean)
    assert (s.groupby(["graph", "model"]).size() == c.n_samples.max()).all()


@needs_outputs
def test_powerlaw_table_sane():
    pl = pd.read_csv(T / "topology_powerlaw.csv", encoding="utf-8-sig")
    assert len(pl) == 9
    assert pl.alpha.between(1.5, 4).all() and pl.gof_p.between(0, 1).all()
    assert (pl.n_tail >= 50).all() and pl.verdict.notna().all()


def test_top_central_in_core_shares():
    df = pd.DataFrame({"core": [3] * 5 + [1] * 95, "pagerank": list(range(100, 95, -1)) + [0.0] * 95})
    t = ana.top_central_in_core(df, 3, top_share=0.05).set_index("metric")
    assert t.loc["pagerank", "share_in_max_core"] == 1.0 and t.loc["pagerank", "baseline_max_core"] == 0.05


def test_compare_to_nulls_z_and_ratio():
    real = {"x": 10.0}
    s = pd.DataFrame({"model": ["A"] * 3, "sample": [0, 1, 2], "x": [4.0, 5.0, 6.0]})
    r = ana.compare_to_nulls(real, s).iloc[0]
    assert r.null_mean == 5 and r.z == 5 and r.ratio_real_over_null == 2
