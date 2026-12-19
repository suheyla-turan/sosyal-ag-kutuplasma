"""Ag topolojisi ve gercek dunya agi degerlendirmesi (ileri ag analizi).

Mevcut Gdir / Gpos / Gneg aglari DEGISTIRILMEZ; bu modul onlari okur ve su sorulari test eder:

1. Derece dagilimi ve guc kanunu
   Giris / cikis / toplam derece dagilimi, heterojenlik olculeri, Clauset-Shalizi-Newman (2009)
   yontemiyle guc kanunu uyumu: xmin ve alfa en cok olabilirlikle, uyum iyiligi yari-parametrik
   bootstrap ile (p < 0.1 ise guc kanunu reddedilir), log-normal / ustel / kesik guc kanunu ile
   olabilirlik orani (Vuong) testi. Grafige bakarak "scale-free" denmez.
2. Kucuk dunya
   Yonsuz basit izdusum (yon ve agirlik atilir), en buyuk bilesen uzerinde: ortalama en kisa yol,
   cap, ortalama ve global kumelenme. Ayni n ve m ile uc rastgele referans (her biri ns ornek, sabit
   tohum): baglantili Erdos-Renyi (rastgele agac + rastgele ek kenar), derece korunan baglantili
   yeniden kablolama (configuration modeli), Watts-Strogatz (yalnizca uygunsa). sigma = (C/C_r)/(L/L_r).
3. k-core
   Yonsuz izdusumde core numarasi, kabuk dagilimi, en ic cekirdek kullanicilari, cekirdek-cevre
   karsilastirmasi (merkeziyet ve topluluk ile), rastgele referansta beklenen en buyuk k.
4. Gercek dunya agi degerlendirmesi
   (A) veri kaynagi kontrolleri, (B) 12 topolojik ozellik + rastgele aglarla karsilastirma,
   topluluklarin video yogunlasmasi.

Yontem notlari
- Yol uzunlugu ve kumelenme yonsuz izdusumde hesaplanir: yonlu agda guclu bagli bilesenler neredeyse
  tek dugumluk (yanit agi agac gibi, karsilikli yanit az), bu yuzden yonlu en kisa yol cogu cift icin
  tanimsizdir. Yonlu erisilebilirlik ayrica raporlanir.
- Agirliklar topolojide kullanilmaz (yol = adim sayisi). Agirlik bir etkilesim YOGUNLUGU, uzaklik degil;
  ayrica Gneg'in agirligi W- zaten |skor| (pozitif sayi) oldugu icin negatif agirlik sorunu yoktur.
  Agirlikli tarafa yalnizca guc (strength) heterojenligi bakar.
"""
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import network_construction as nc

INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
BLUE, ORANGE, GREEN, YELLOW, GRAY = "#257de0", "#f47230", "#00b894", "#f2a600", "#b4b4b4"
KIND_COLORS = {"in": BLUE, "out": ORANGE, "total": GREEN}
KIND_TR = {"in": "giriş", "out": "çıkış", "total": "toplam"}
NULL_COLORS = {"ER_bagli": ORANGE, "konfig_bagli": GREEN, "WS": YELLOW}
NULL_TR = {"ER_bagli": "Erdős–Rényi (bağlı)", "konfig_bagli": "Konfigürasyon (derece korunan, bağlı)",
           "WS": "Watts–Strogatz"}
GRAPHS = ("Gdir", "Gpos", "Gneg")
SEED = 42


def _style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#c2c2c2"); ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(colors=INK2)


def _check_graph(G, name="G"):
    if not isinstance(G, nx.DiGraph):
        raise TypeError(f"{name} yonlu bir networkx.DiGraph olmali, gelen: {type(G).__name__}")
    if G.number_of_nodes() == 0:
        raise ValueError(f"{name} bos")
    if nx.number_of_selfloops(G):
        raise ValueError(f"{name} self-loop iceriyor; ag insasi self-loop'lari cikarmaliydi")


def undirected_simple(G):
    """Yonsuz basit izdusum: u-v arasinda hangi yonde olursa olsun en az bir yanit varsa bir kenar."""
    U = nx.Graph()
    U.add_nodes_from(G.nodes)
    U.add_edges_from(G.edges)
    return U


def largest_cc(U):
    return U.subgraph(max(nx.connected_components(U), key=len)).copy()


# ======================================================================== 1. DERECE DAGILIMI
def degree_table(G):
    """Dugum basina giris/cikis/toplam derece ve guc (agirlikli derece)."""
    _check_graph(G)
    U = undirected_simple(G)
    return pd.DataFrame({
        "user_id": list(G.nodes),
        "in_degree": [G.in_degree(v) for v in G], "out_degree": [G.out_degree(v) for v in G],
        "total_degree": [G.in_degree(v) + G.out_degree(v) for v in G],
        "neighbors": [U.degree(v) for v in G],
        "in_strength": [G.in_degree(v, weight="weight") for v in G],
        "out_strength": [G.out_degree(v, weight="weight") for v in G],
    })


def degree_distribution(deg):
    """k, adet, P(k), CCDF P(K>=k). Sifir dereceler dahil (giris derecesinde cogu dugum 0)."""
    deg = np.asarray(deg, dtype=int)
    if deg.size == 0 or (deg < 0).any():
        raise ValueError("derece dizisi bos ya da negatif deger iceriyor")
    k, c = np.unique(deg, return_counts=True)
    pk = c / c.sum()
    ccdf = pk[::-1].cumsum()[::-1]
    return pd.DataFrame({"k": k, "count": c, "pk": pk, "ccdf": ccdf})


def heterogeneity(x):
    """Dagilimin ne kadar esitsiz oldugu. kappa = <k^2>/<k>^2 (Poisson'da ~1 + 1/<k>)."""
    x = np.asarray(x, dtype=float)
    m = x.mean()
    s = np.sort(x)
    n = len(s)
    gini = (2 * np.arange(1, n + 1) - n - 1).dot(s) / (n * s.sum()) if s.sum() > 0 else np.nan
    top = max(1, int(round(0.01 * n)))
    return {
        "n": n, "mean": m, "std": x.std(), "cv": x.std() / m if m else np.nan,
        "median": float(np.median(x)), "max": x.max(), "max_over_mean": x.max() / m if m else np.nan,
        "kappa": (x ** 2).mean() / m ** 2 if m else np.nan,
        "kappa_poisson": 1 + 1 / m if m else np.nan,
        "gini": gini, "share_zero": float((x == 0).mean()),
        "top1pct_share": s[-top:].sum() / s.sum() if s.sum() else np.nan,
    }


def degree_outputs(graphs):
    dist, het, tabs = [], [], {}
    for g in GRAPHS:
        t = degree_table(graphs[g])
        tabs[g] = t
        for kind, col in (("in", "in_degree"), ("out", "out_degree"), ("total", "total_degree")):
            d = degree_distribution(t[col])
            dist.append(d.assign(graph=g, kind=kind))
            het.append({"graph": g, "kind": kind, "measure": "derece", **heterogeneity(t[col])})
        for kind, col in (("in", "in_strength"), ("out", "out_strength")):
            het.append({"graph": g, "kind": kind, "measure": "guc (agirlikli)", **heterogeneity(t[col])})
    dist = pd.concat(dist)[["graph", "kind", "k", "count", "pk", "ccdf"]]
    return dist, pd.DataFrame(het), tabs


# ======================================================================== 1b. GUC KANUNU
def _xmin_candidates(x, min_tail=50):
    """xmin adaylari: kuyrukta en az min_tail gozlem birakan tum farkli degerler. Clauset vd. tum
    degerleri tarar; cok kucuk kuyruklu adaylar alfa'yi kararsizlastirdigi icin sinir konur."""
    u = np.unique(x)
    ok = [v for v in u if (x >= v).sum() >= min_tail]
    return ok or [u.min()]


def _fit(x, min_tail=50):
    """Kesikli guc kanunu: her xmin adayi icin en cok olabilirlik alfa, KS mesafesi D en kucuk olan secilir."""
    import powerlaw
    best = None
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        for v in _xmin_candidates(x, min_tail):
            f = powerlaw.Fit(x, discrete=True, verbose=False, xmin=v)
            # sabit xmin verilince Fit bu ozetleri kendisi tutmaz; power_law nesnesinden alinir
            f.D, f.alpha, f.sigma = f.power_law.D, f.power_law.alpha, f.power_law.sigma
            if np.isfinite(f.D) and (best is None or f.D < best.D):
                best = f
    if best is None:
        raise ValueError("guc kanunu uyumu bulunamadi")
    return best


def sample_discrete_powerlaw(n, alpha, xmin, rng):
    """Clauset vd. (2009) Ek D, denklem D.6: x = floor((xmin - 1/2)(1 - r)^(-1/(alpha-1)) + 1/2)."""
    r = rng.random(n)
    return np.floor((xmin - 0.5) * (1 - r) ** (-1 / (alpha - 1)) + 0.5)


def bootstrap_gof(x, fit, n_boot=200, seed=SEED, min_tail=50):
    """Clauset vd. (2009) yari-parametrik bootstrap: xmin altindan ampirik, ustunden uydurulan
    kesikli guc kanunundan yapay veri; her birine xmin dahil yeniden uyum; p = P(D_yapay >= D_gercek)."""
    x = np.asarray(x)
    below = x[x < fit.xmin]
    p_tail = (x >= fit.xmin).mean()
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_boot):
        nt = rng.binomial(len(x), p_tail)
        syn = sample_discrete_powerlaw(nt, fit.alpha, fit.xmin, rng)
        if len(below) and nt < len(x):
            syn = np.concatenate([rng.choice(below, len(x) - nt), syn])
        hits += _fit(syn, min_tail).D >= fit.D
    return hits / n_boot


def powerlaw_test(deg, n_boot=200, seed=SEED, min_tail=50):
    """Tek bir derece dizisi icin guc kanunu testi. Sifirlar log olcekte tanimsiz oldugu icin atilir."""
    x = np.asarray(deg, dtype=float)
    x = x[x > 0]
    if len(x) < min_tail or np.unique(x).size < 3:
        raise ValueError("guc kanunu testi icin yetersiz veri")
    f = _fit(x, min_tail)
    tail = x[x >= f.xmin]
    out = {"n_positive": len(x), "xmin": f.xmin, "alpha": f.alpha, "alpha_se": f.sigma,
           "n_tail": len(tail), "tail_share": len(tail) / len(x), "k_max": x.max(),
           "tail_decades": np.log10(x.max() / f.xmin), "ks_D": f.D,
           "gof_p": bootstrap_gof(x, f, n_boot, seed, min_tail), "n_boot": n_boot}
    for alt, nested in (("lognormal", False), ("exponential", False), ("truncated_power_law", True)):
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore")
            R, p = f.distribution_compare("power_law", alt, normalized_ratio=not nested, nested=nested)
        out[f"LR_vs_{alt}"], out[f"p_vs_{alt}"] = R, p
    out["lognormal_mu"], out["lognormal_sigma"] = f.lognormal.mu, f.lognormal.sigma
    out["exponential_lambda"] = f.exponential.Lambda
    out["verdict"] = powerlaw_verdict(out, min_tail)
    return out, f


def powerlaw_verdict(r, min_tail=50, alpha_level=0.1):
    """Broido & Clauset (2019) mantigina yakin, temkinli bir siniflama."""
    if r["n_tail"] < min_tail:
        return "karar verilemez: kuyruk cok kucuk"
    if r["gof_p"] < alpha_level:
        return "guc kanunu reddedildi (bootstrap p<0.1)"
    better = []
    if r["LR_vs_lognormal"] < 0 and r["p_vs_lognormal"] < alpha_level:
        better.append("log-normal daha iyi")
    if r["LR_vs_exponential"] < 0 and r["p_vs_exponential"] < alpha_level:
        better.append("ustel daha iyi")
    if r["LR_vs_truncated_power_law"] < 0 and r["p_vs_truncated_power_law"] < alpha_level:
        better.append("kesik guc kanunu daha iyi")
    if better:
        return "makul ama alternatif daha iyi: " + ", ".join(better)
    if r["p_vs_lognormal"] >= alpha_level:
        return "guc kanunu reddedilmedi; log-normalden ayirt edilemiyor (zayif kanit)"
    return "guc kanunu reddedilmedi ve log-normalden daha iyi"


def powerlaw_outputs(tabs, n_boot=200, seed=SEED):
    rows, fits = [], {}
    for g in GRAPHS:
        for kind, col in (("in", "in_degree"), ("out", "out_degree"), ("total", "total_degree")):
            r, f = powerlaw_test(tabs[g][col], n_boot=n_boot, seed=seed)
            rows.append({"graph": g, "kind": kind, **r})
            fits[(g, kind)] = f
    return pd.DataFrame(rows), fits


# ======================================================================== 2. KUCUK DUNYA
def path_stats(U):
    """Bagli yonsuz agda kesin ortalama en kisa yol ve cap (tum ciftler BFS, scipy csgraph)."""
    from scipy.sparse.csgraph import shortest_path
    if not nx.is_connected(U):
        raise ValueError("path_stats bagli bir ag ister (once en buyuk bileseni al)")
    n = U.number_of_nodes()
    A = nx.to_scipy_sparse_array(U, format="csr", weight=None)
    tot, diam = 0.0, 0
    for i in range(0, n, 1000):                       # bellek icin parca parca
        d = shortest_path(A, method="D", unweighted=True, directed=False, indices=np.arange(i, min(i + 1000, n)))
        tot += d.sum()
        diam = max(diam, int(d.max()))
    return tot / (n * (n - 1)), diam


def structure_metrics(U, louvain=True, seed=SEED):
    """Bir yonsuz baglantili ag icin karsilastirmada kullanilan olculer."""
    L, D = path_stats(U)
    deg = np.array([d for _, d in U.degree()])
    out = {"n": U.number_of_nodes(), "m": U.number_of_edges(), "mean_degree": deg.mean(),
           "max_degree": deg.max(), "kappa": (deg ** 2).mean() / deg.mean() ** 2,
           "avg_shortest_path": L, "diameter": D,
           "avg_clustering": nx.average_clustering(U), "transitivity": nx.transitivity(U),
           "triangles": sum(nx.triangles(U).values()) // 3,
           "degree_assortativity": nx.degree_assortativity_coefficient(U),
           "max_core": max(nx.core_number(U).values()),
           "two_core_share": np.mean([c >= 2 for c in nx.core_number(U).values()])}
    if louvain:
        comms = nx.community.louvain_communities(U, seed=seed)
        out["louvain_communities"] = len(comms)
        out["modularity"] = nx.community.modularity(U, comms)
    return out


def connected_er(n, m, rng):
    """Bagli ve n, m'si ayni rastgele ag: duzgun rastgele etiketli agac (Prufer) + m-n+1 rastgele kenar.
    G(n,m) bu yogunlukta (<k>~2) bagli cikmaz; bagliligi esitlemek icin bu varyant kullanilir."""
    if m < n - 1:
        raise ValueError("bagli ag icin m >= n-1 olmali")
    T = nx.random_labeled_tree(n, seed=int(rng.integers(2**31)))
    G = nx.Graph(T)
    while G.number_of_edges() < m:
        u, v = rng.integers(n, size=2)
        if u != v:
            G.add_edge(int(u), int(v))
    return G


def connected_configuration(U, rng, swaps_per_edge=10):
    """Derece dizisini ve bagliligi koruyan rastgele yeniden kablolama (connected double edge swap)."""
    H = nx.Graph(U)
    nx.connected_double_edge_swap(H, nswap=swaps_per_edge * H.number_of_edges(),
                                  seed=int(rng.integers(2**31)))
    return H


def watts_strogatz_reference(n, m):
    """WS ayni <k>'yi cift sayili halka komsulugu k ile kurar. <k>=2m/n ~ 2 ise k=2'dir ve
    halka kafesinde hic ucgen yoktur (C=0): WS bu yogunlukta anlamli bir referans degildir."""
    k = int(round(2 * m / n / 2) * 2)
    if k < 4:
        return None, (f"<k>=2m/n={2*m/n:.2f}: en yakin cift k={k}. k=2 halka kafesinde C=0 oldugu icin "
                      "WS ve kafes tabanli omega tanimsiz; WS karsilastirmasi yapilmadi.")
    return k, ""


def null_samples(U, n_samples=20, seed=SEED, louvain=True, log=None):
    """Her rastgele model icin n_samples ornek; ornek basina structure_metrics."""
    rng = np.random.default_rng(seed)
    n, m = U.number_of_nodes(), U.number_of_edges()
    rows = []
    for i in range(n_samples):
        rows.append({"model": "ER_bagli", "sample": i, **structure_metrics(connected_er(n, m, rng), louvain, seed)})
        rows.append({"model": "konfig_bagli", "sample": i,
                     **structure_metrics(connected_configuration(U, rng), louvain, seed)})
        if log and (i + 1) % 5 == 0:
            log(f"      rastgele ornek {i + 1}/{n_samples}")
    k, why = watts_strogatz_reference(n, m)
    if k:
        for i in range(n_samples):
            W = nx.connected_watts_strogatz_graph(n, k, 0.1, seed=int(rng.integers(2**31)))
            rows.append({"model": "WS", "sample": i, **structure_metrics(W, louvain, seed)})
    return pd.DataFrame(rows), why


def directed_reachability(G):
    """Yonlu agda (i->j yonlu yol var) erisilebilir sirali cift orani ve bu ciftlerde ortalama yol."""
    n = G.number_of_nodes()
    reach, tot = 0, 0
    for _, d in nx.all_pairs_shortest_path_length(G):
        reach += len(d) - 1
        tot += sum(d.values())
    return {"reachable_pair_share": reach / (n * (n - 1)), "avg_directed_path_reachable": tot / reach if reach else np.nan,
            "largest_scc": len(max(nx.strongly_connected_components(G), key=len))}


def directed_reciprocity_null(G, n_samples=20, seed=SEED):
    """Giris/cikis derecelerini koruyan yonlu configuration modelinde beklenen karsiliklilik."""
    rng = np.random.default_rng(seed)
    nodes = list(G)
    din = [G.in_degree(v) for v in nodes]
    dout = [G.out_degree(v) for v in nodes]
    vals = []
    for _ in range(n_samples):
        H = nx.DiGraph(nx.directed_configuration_model(din, dout, seed=int(rng.integers(2**31))))
        H.remove_edges_from(nx.selfloop_edges(H))
        vals.append(nx.reciprocity(H))
    return np.array(vals)


def compare_to_nulls(real, samples):
    """Gercek deger, model ortalamasi, std, z, gercek/model orani."""
    rows = []
    for model, grp in samples.groupby("model"):
        for met in [c for c in grp.columns if c not in ("model", "sample")]:
            v = grp[met].astype(float)
            mu, sd = v.mean(), v.std(ddof=1)
            r = float(real[met])
            rows.append({"model": model, "metric": met, "real": r, "null_mean": mu, "null_sd": sd,
                         "null_min": v.min(), "null_max": v.max(), "n_samples": len(v),
                         "z": (r - mu) / sd if sd > 0 else np.nan,
                         "ratio_real_over_null": r / mu if mu else np.nan})
    return pd.DataFrame(rows)


def small_world_index(real, samples, model):
    s = samples[samples.model == model]
    if s.empty:
        return {}
    out = {}
    for cm in ("avg_clustering", "transitivity"):
        Cr, Lr = s[cm].mean(), s["avg_shortest_path"].mean()
        gam = real[cm] / Cr if Cr > 0 else np.nan
        lam = real["avg_shortest_path"] / Lr
        out[f"gamma_{cm}"] = gam
        out[f"lambda"] = lam
        out[f"sigma_{cm}"] = gam / lam if np.isfinite(gam) else np.nan
    return out


def small_world_outputs(graphs, n_samples=20, seed=SEED, log=print):
    real_rows, cmp_rows, sample_rows, sw_rows, notes = [], [], [], [], {}
    for g in GRAPHS:
        G = graphs[g]
        U = undirected_simple(G)
        L = largest_cc(U)
        log(f"    {g}: en buyuk bilesen {L.number_of_nodes()} dugum / {L.number_of_edges()} kenar")
        real = structure_metrics(L, seed=seed)
        real.update({"lcc_share": L.number_of_nodes() / U.number_of_nodes(),
                     "components": nx.number_connected_components(U),
                     "density_undirected": nx.density(U),
                     "log_n_over_log_k": np.log(real["n"]) / np.log(real["mean_degree"]),
                     "cycle_rank": real["m"] - real["n"] + 1,
                     "local_clustering_zero_share": np.mean([c == 0 for c in nx.clustering(L).values()]),
                     "local_clustering_nonzero_mean": np.mean([c for c in nx.clustering(L).values() if c > 0] or [0]),
                     **directed_reachability(G)})
        rec_null = directed_reciprocity_null(G, n_samples, seed)
        real["reciprocity"] = nx.reciprocity(G)
        real_rows.append({"graph": g, **real})
        samples, why = null_samples(L, n_samples, seed, log=log)
        notes[g] = why
        sample_rows.append(samples.assign(graph=g))
        c = compare_to_nulls(real, samples)
        rr = {"model": "yonlu_konfig", "metric": "reciprocity", "real": real["reciprocity"],
              "null_mean": rec_null.mean(), "null_sd": rec_null.std(ddof=1), "null_min": rec_null.min(),
              "null_max": rec_null.max(), "n_samples": len(rec_null),
              "z": (real["reciprocity"] - rec_null.mean()) / rec_null.std(ddof=1) if rec_null.std() > 0 else np.nan,
              "ratio_real_over_null": real["reciprocity"] / rec_null.mean() if rec_null.mean() else np.nan}
        cmp_rows.append(pd.concat([c, pd.DataFrame([rr])]).assign(graph=g))
        for model in samples.model.unique():
            sw_rows.append({"graph": g, "model": model, **small_world_index(real, samples, model)})
        sw_rows.append({"graph": g, "model": "WS", "note": why or "WS hesaplandi"})
    real = pd.DataFrame(real_rows)
    cmp = pd.concat(cmp_rows)[["graph", "model", "metric", "real", "null_mean", "null_sd", "null_min",
                               "null_max", "n_samples", "z", "ratio_real_over_null"]]
    sw = pd.DataFrame(sw_rows)
    sw["small_world_verdict"] = sw.apply(lambda r: small_world_verdict(r, real.set_index("graph").loc[r.graph]), axis=1)
    return real, cmp, pd.concat(sample_rows), sw, notes


def small_world_verdict(r, real):
    """sigma tek basina yeterli degil (seyrek aglarda C_r cok kucuk oldugu icin sisebilir).
    Kosullar: L rastgele kadar kisa (lambda <= 1.5), C rastgeleden belirgin buyuk (gamma >= 3) VE
    kumelenme mutlak olarak kayda deger (transitivity >= 0.05; tipik sosyal aglarda 0.1-0.5)."""
    if not isinstance(r.get("note"), float) and r.get("note"):
        return "uygulanamadi" if "yapilmadi" in str(r["note"]) else ""
    lam, gam = r.get("lambda"), r.get("gamma_transitivity")
    if lam is None or pd.isna(lam):
        return ""
    short = lam <= 1.5
    clustered = (gam >= 3) and (real["transitivity"] >= 0.05)
    if short and clustered:
        return "kucuk dunya"
    if short and not clustered:
        return ("yollar rastgeleden kisa" if lam < 1 else "yollar rastgele olceginde (lambda<=1.5)") + \
            " ama yuksek kumelenme yok -> kucuk dunya degil"
    return "yollar rastgeleye gore uzun -> kucuk dunya degil"


# ======================================================================== 3. k-CORE
def kcore_table(G):
    U = undirected_simple(G)
    core = nx.core_number(U)
    return pd.DataFrame({"user_id": list(core), "core": list(core.values()),
                         "neighbors": [U.degree(v) for v in core]})


def kcore_distribution(kc):
    d = kc.core.value_counts().sort_index()
    out = pd.DataFrame({"k": d.index, "shell_size": d.values})
    out["core_size"] = out.shell_size[::-1].cumsum()[::-1].values   # k-core = core >= k
    out["core_share"] = out.core_size / len(kc)
    return out


def kcore_profile(kc, cent=None, community=None):
    """Kabuk (core numarasi) basina merkeziyet ortalamalari ve topluluk sayisi."""
    df = kc.copy()
    if cent is not None:
        df = df.merge(cent, on="user_id", how="left")
    if community is not None:
        df = df.merge(community, on="user_id", how="left")
    agg = {"user_id": "size", "neighbors": "mean"}
    for c in ("in_degree", "out_degree", "betweenness", "pagerank", "closeness", "in_strength", "out_strength"):
        if c in df:
            agg[c] = "mean"
    prof = df.groupby("core").agg(agg).rename(columns={"user_id": "users"})
    if community is not None:
        prof["communities"] = df.groupby("core")["community"].nunique()
    return prof.reset_index(), df


def core_vs_periphery(df, top_k):
    """En ic cekirdek (core == top_k) ile geri kalan: merkeziyet orani ve Mann-Whitney."""
    from scipy.stats import mannwhitneyu
    core = df[df.core == top_k]
    per = df[df.core < top_k]
    rows = []
    for c in ("neighbors", "in_degree", "out_degree", "betweenness", "pagerank", "closeness"):
        if c not in df:
            continue
        a, b = core[c].dropna(), per[c].dropna()
        if len(a) < 2 or len(b) < 2:
            continue
        p = mannwhitneyu(a, b, alternative="two-sided").pvalue
        rows.append({"metric": c, "core_n": len(a), "periphery_n": len(b), "core_median": a.median(),
                     "periphery_median": b.median(), "core_mean": a.mean(), "periphery_mean": b.mean(),
                     "mannwhitney_p": p})
    return pd.DataFrame(rows)


def top_central_in_core(df, kmax, top_share=0.01):
    """Her merkeziyet olcutunde ilk %1'lik kullanicilarin kacta kaci 2-core'da / en ic cekirdekte?"""
    rows = []
    n_top = max(1, int(round(top_share * len(df))))
    base2, basek = (df.core >= 2).mean(), (df.core == kmax).mean()
    for c in ("in_degree", "out_degree", "betweenness", "closeness", "pagerank", "in_strength"):
        if c not in df or df[c].isna().all():
            continue
        top = df.nlargest(n_top, c)
        rows.append({"metric": c, "top_n": n_top, "share_in_2core": (top.core >= 2).mean(),
                     "share_in_max_core": (top.core == kmax).mean(),
                     "baseline_2core": base2, "baseline_max_core": basek})
    return pd.DataFrame(rows)


def kcore_outputs(graphs, cent=None, communities=None):
    nodes, dist, prof, cvp, top, tc = [], [], [], [], [], []
    for g in GRAPHS:
        kc = kcore_table(graphs[g])
        kmax = kc.core.max()
        cg = cent[cent.graph == g].drop(columns="graph") if cent is not None else None
        comm = communities.get(g) if communities else None
        p, df = kcore_profile(kc, cg, comm)
        nodes.append(kc.assign(graph=g))
        dist.append(kcore_distribution(kc).assign(graph=g))
        prof.append(p.assign(graph=g))
        cvp.append(core_vs_periphery(df, kmax).assign(graph=g, top_k=kmax))
        tc.append(top_central_in_core(df, kmax).assign(graph=g, top_k=kmax))
        t = df[df.core == kmax].copy()
        sort = "pagerank" if "pagerank" in t else "neighbors"
        t = t.sort_values(sort, ascending=False)
        keep = [c for c in ("user_id", "core", "neighbors", "in_degree", "out_degree", "pagerank",
                            "betweenness", "community") if c in t]
        top.append(t[keep].assign(graph=g))
    return (pd.concat(nodes), pd.concat(dist), pd.concat(prof), pd.concat(cvp), pd.concat(top), pd.concat(tc))


# ======================================================================== 4. GERCEK DUNYA
def data_provenance(df):
    """(A) Verinin gercekligine dair YALNIZCA dosyadan dogrulanabilen kontroller."""
    key = df["comment_record_key"].astype(str)
    cid = key.str.split(":").str[-1]
    local = key.str.startswith("local_reply:")
    rep = df[df.is_reply.astype(str).str.lower().eq("true")]
    vc = df.video_id.value_counts()
    t = df.comment_text.astype(str).str.strip()
    long_t = t.str.len() >= 20
    ts = pd.to_datetime(df.published_at, utc=True, errors="coerce")
    uc = df.user_id.value_counts()
    per_parent = rep.groupby("parent_id").size()
    target_is_parent = (rep.target_user_id == rep.parent_record_key.map(df.set_index("comment_record_key").user_id)).mean()
    rows = [
        ("satir", len(df), ""),
        ("benzersiz yorum anahtari", key.nunique(), "tekrar eden kayit yok" if key.is_unique else "TEKRAR VAR"),
        ("anahtar bicimi yt_comment:<video>:<yorum>", key.str.match(r"^yt_comment:[\w-]{11}:").mean(),
         "YouTube video kimligi 11 karakter"),
        ("anahtar bicimi local_reply:<hash> (YouTube kimligi YOK)", int(local.sum()),
         f"yalniz yanitlar; {df.loc[local, 'video_id'].nunique()} video; ust yorumlari YouTube kimlikli; "
         "bu videolarda tum yanitlar yerel anahtarli: farkli bir toplama yolu, kaynagi dosyadan dogrulanamaz"),
        ("yorum kimligi YouTube bicimi (Ug...)", cid.str.match(r"^Ug[\w-]{20,}").mean(),
         "YouTube Data API yorum kimlikleriyle uyumlu bicim"),
        ("YouTube anahtarli yanitlarda <ust>.<yanit> bicimi", cid[df.is_reply.astype(str).str.lower().eq("true") & ~local].str.contains(r"\.").mean(),
         "YouTube yanit kimligi <ust>.<yanit> bicimindedir"),
        ("video sayisi", df.video_id.nunique(), ""),
        ("en buyuk videonun satir payi", vc.iloc[0] / len(df), "ornek tek videoya yogunlasmis"),
        ("ilk 5 videonun satir payi", vc.head(5).sum() / len(df), ""),
        ("tarih araligi (ilk)", str(ts.min().date()), ""),
        ("tarih araligi (son)", str(ts.max().date()), ""),
        ("kullanici kimligi anonim u_<20 hex>", df.user_id.str.match(r"^u_[0-9a-f]{20}$").mean(),
         "gercek kanal kimligi yok; eslestirme dosyasi projede yok"),
        ("benzersiz kullanici", df.user_id.nunique(), ""),
        ("kullanici basina yorum (medyan)", uc.median(), ""),
        ("en aktif kullanicinin yorum sayisi", uc.iloc[0], ""),
        ("ana yorumlar: K-pop anahtar kelimesi eslesmis", df.loc[~df.is_reply.astype(str).str.lower().eq("true"), "matched_keywords"].notna().mean(),
         "ornekleme: anahtar kelimeyle secilen ana yorumlar + altindaki yanitlar"),
        ("yanitlarin ust yorumu veride", rep.parent_record_key.isin(key).mean(), ""),
        ("ust yorum basina yanit (medyan)", per_parent.median(), ""),
        ("ust yorum basina yanit (en fazla)", per_parent.max(),
         "5'ten fazla yanit: yanitlar tam cekilmis (commentThreads 5 ile sinirli degil)"),
        ("hedef = ust yorumun sahibi", target_is_parent, "geri kalanlar zincirde onceki yanitlayan"),
        ("20+ karakterlik tekrar eden metin (ayni kullanici)", int(df.assign(t=t)[long_t].duplicated(["user_id", "t"]).sum()),
         "olasi kopyala-yapistir / spam; az sayida"),
        ("20+ karakterlik tekrar eden metin (tum)", int(t[long_t].duplicated().sum()), ""),
        ("baglanti (URL) iceren yorum", int(t.str.contains(r"https?://|www\.", regex=True).sum()), "spam isareti yok"),
        ("duygu modeli guveni (medyan)", float(df.confidence_score.median()), "etiketler model ciktisi, elle degil"),
    ]
    return pd.DataFrame(rows, columns=["check", "value", "note"])


def video_concentration(replies, membership, min_size=10, scheme=""):
    """Topluluk ici yanitlarin kacinin tek bir videodan geldigi. Yuksekse topluluk ~ video yorum dizisi."""
    m = membership.set_index("user_id")["community"]
    r = replies.assign(cs=replies.Source.map(m), ct=replies.Target.map(m)).dropna(subset=["cs", "ct"])
    r = r[r.cs == r.ct]
    sizes = m.value_counts()
    rows = []
    for c, grp in r.groupby("cs"):
        if sizes.get(c, 0) < min_size:
            continue
        vc = grp.video.value_counts()
        rows.append({"scheme": scheme, "community": int(c), "size": int(sizes[c]), "internal_replies": len(grp),
                     "videos": grp.video.nunique(), "top_video_share": vc.iloc[0] / len(grp)})
    return pd.DataFrame(rows)


def compact_profile(graphs):
    """Rastgele referanssiz kisa topoloji ozeti (duyarlilik karsilastirmasi icin)."""
    rows = []
    for g in GRAPHS:
        G = graphs[g]
        U = undirected_simple(G)
        L = largest_cc(U)
        x = np.array([d for _, d in U.degree()], dtype=float)
        f = _fit(x[x > 0])
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore")
            R, pv = f.distribution_compare("power_law", "lognormal", normalized_ratio=True)
        Lp, D = path_stats(L)
        rows.append({"graph": g, "nodes": G.number_of_nodes(), "edges": G.number_of_edges(),
                     "lcc_nodes": L.number_of_nodes(), "avg_clustering_lcc": nx.average_clustering(L),
                     "transitivity_lcc": nx.transitivity(L), "avg_shortest_path_lcc": Lp, "diameter_lcc": D,
                     "max_core": max(nx.core_number(U).values()),
                     "degree_assortativity_lcc": nx.degree_assortativity_coefficient(L),
                     "reciprocity": nx.reciprocity(G), "neighbor_degree_alpha": f.alpha, "neighbor_degree_xmin": f.xmin,
                     "LR_vs_lognormal": R, "p_vs_lognormal": pv})
    return pd.DataFrame(rows)


def local_reply_sensitivity(rep, key_col="comment_record_key"):
    """YouTube kimligi tasimayan local_reply kayitlari cikarilinca topoloji degisiyor mu?"""
    import contextlib, io
    out = []
    for label, sub in (("tum veri", rep), ("local_reply haric", rep[~rep[key_col].astype(str).str.startswith("local_reply:")])):
        with contextlib.redirect_stdout(io.StringIO()):
            gr = nc.build_graphs(nc.build_edge_list(sub))
        out.append(compact_profile(gr).assign(scenario=label, replies=len(sub)))
    return pd.concat(out)


def realworld_table(graphs, het, pl, real, cmp, kdist, fandom_assort=None, edges=None):
    """(B) 12 ozellik: deger, rastgele referans, yorum. Hepsi bu modulde ya da mevcut tablolarda hesaplanmis."""
    rows = []
    R = real.set_index("graph")

    def c(g, model, metric):
        s = cmp[(cmp.graph == g) & (cmp.model == model) & (cmp.metric == metric)]
        return s.iloc[0] if len(s) else None

    for g in GRAPHS:
        G = graphs[g]
        n, m = G.number_of_nodes(), G.number_of_edges()
        h = het[(het.graph == g) & (het.kind == "total") & (het.measure == "derece")].iloc[0]
        hi = het[(het.graph == g) & (het.kind == "in") & (het.measure == "derece")].iloc[0]
        p = pl[(pl.graph == g) & (pl.kind == "total")].iloc[0]
        r = R.loc[g]
        er, cf = c(g, "ER_bagli", "transitivity"), c(g, "konfig_bagli", "transitivity")
        erL, cfL = c(g, "ER_bagli", "avg_shortest_path"), c(g, "konfig_bagli", "avg_shortest_path")
        erD = c(g, "ER_bagli", "diameter")
        erQ, cfQ = c(g, "ER_bagli", "modularity"), c(g, "konfig_bagli", "modularity")
        cfA = c(g, "konfig_bagli", "degree_assortativity")
        cfK = c(g, "konfig_bagli", "max_core")
        rec = c(g, "yonlu_konfig", "reciprocity")
        add = lambda prop, val, ref, verdict: rows.append({"graph": g, "property": prop, "value": val,
                                                           "random_reference": ref, "verdict": verdict})
        cfD = c(g, "konfig_bagli", "diameter")
        erK = c(g, "ER_bagli", "max_core")

        def vs(real_v, null_row):                    # gercek / rastgele orani metni
            return f"{real_v / null_row.null_mean:.2f}x" if null_row is not None and null_row.null_mean else "tanimsiz"

        add("1 seyreklik", f"yogunluk {nx.density(G):.2e}, <k_giris>=<k_cikis>={m/n:.2f}",
            "-", "seyrek (gercek sosyal aglarin cogu gibi)")
        add("2 derece dagilimi", f"toplam: xmin={p.xmin:.0f}, alfa={p.alpha:.2f}, bootstrap p={p.gof_p:.2f}, "
            f"LR(log-normal) R={p.LR_vs_lognormal:.2f} p={p.p_vs_lognormal:.3f}",
            "ustel: LR p=%.2g (ustel reddedildi)" % p.p_vs_exponential,
            "agir kuyruklu; " + p.verdict)
        add("3 heterojenlik", f"tum ag kappa={h.kappa:.1f} (Poisson ~{h.kappa_poisson:.1f}), CV={h.cv:.2f}, Gini={h.gini:.2f}; "
            f"en buyuk bilesen kappa={r.kappa:.1f}",
            f"ER (en buyuk bilesen) kappa={c(g,'ER_bagli','kappa').null_mean:.2f}", "yuksek (Poisson'a gore 3-4 kat)")
        add("4 hub", f"en yuksek giris derecesi {hi['max']:.0f} (ortalama {hi['mean']:.2f}); "
            f"giris derecelerinin %{100*hi.top1pct_share:.0f}'i kullanicilarin ilk %1'inde",
            f"ER en buyuk derece ~{c(g,'ER_bagli','max_degree').null_mean:.1f}", "var: cok yanit alan ana yorum sahipleri")
        cl = ("ER'den yuksek, derece korunan rastgeleden " +
              ("yuksek" if r.transitivity > cf.null_max else "ayirt edilemez" if r.transitivity >= cf.null_min else "DUSUK"))
        add("5 kumelenme", f"ortalama C={r.avg_clustering:.4f}, transitivity={r.transitivity:.4f}, ucgen={r.triangles:.0f}",
            f"ER {er.null_mean:.4f}, konfig {cf.null_mean:.4f}",
            cl + "; mutlak deger cok dusuk (sosyal aglarda tipik 0.1-0.5): ag agac benzeri")
        add("6 ortalama yol", f"L={r.avg_shortest_path:.2f} (lnN/ln<k>={r.log_n_over_log_k:.1f})",
            f"ER {erL.null_mean:.2f}, konfig {cfL.null_mean:.2f}",
            f"ER'ye gore {vs(r.avg_shortest_path, erL)} (hub'lar kisaltiyor), derece korunan rastgeleye gore "
            f"{vs(r.avg_shortest_path, cfL)} (daha uzun: yorum dizileri birbirine az bagli)")
        add("7 cap", f"{r.diameter:.0f}", f"ER {erD.null_mean:.1f}, konfig {cfD.null_mean:.1f}",
            f"derece korunan rastgeleye gore {vs(r.diameter, cfD)}")
        add("8 bilesenler", f"{r.components:.0f} zayif bilesen; en buyugu %{100*r.lcc_share:.0f}; en buyuk SCC {r.largest_scc:.0f} dugum",
            "-", "parcali (video/dizi adalari); yonlu olarak neredeyse hic dongu yok")
        add("9 topluluk yapisi", f"Louvain Q={r.modularity:.3f} ({r.louvain_communities:.0f} topluluk, en buyuk bilesen)",
            f"ER Q={erQ.null_mean:.3f}, konfig Q={cfQ.null_mean:.3f}",
            f"Q rastgeleden yalnizca {r.modularity - cfQ.null_mean:+.3f} fazla: yuksek Q buyuk olcude seyreklik/agac "
            "yapisindan geliyor, tek basina guclu topluluk kaniti degil")
        fa = ""
        if fandom_assort is not None and "graph" in fandom_assort:
            fr = fandom_assort[fandom_assort.graph == g]
            if len(fr):
                fa = (f"; fandom r={fr.r.iloc[0]:.2f} (video korunan rastgele {fr.r_null_video_mean.iloc[0]:.2f})"
                      if "r_null_video_mean" in fr else f"; fandom r={fr.r.iloc[0]:.2f}")
        add("10 homofili / assortativity", f"derece r={r.degree_assortativity:.3f}{fa}",
            f"konfig derece r={cfA.null_mean:.3f}",
            "derece: disassortatif, rastgeleden de guclu (hub-yaprak, yanit yildizlari); fandom: homofilik, "
            "ama bir kismi ayni videoda bulunmaktan")
        add("11 yonlu yapi", f"karsiliklilik={r.reciprocity:.3f}; yonlu yolla erisilebilir sirali cift %{100*r.reachable_pair_share:.3f}",
            f"yonlu konfig karsiliklilik {rec.null_mean:.4f}", "karsilikli yanit rastgeleden cok fazla ama mutlak olarak az")
        if edges is not None:
            ns = edges[~edges.is_self_loop]
            pos, neg, neu = ns.n_pos.sum(), ns.n_neg.sum(), ns.n_neu.sum()
            tot = pos + neg + neu
            add("12 pozitif / negatif", f"tum yanitlar: %{100*pos/tot:.1f} poz, %{100*neg/tot:.1f} neg, %{100*neu/tot:.1f} notr; "
                f"Gpos {graphs['Gpos'].number_of_edges()} / Gneg {graphs['Gneg'].number_of_edges()} kenar",
                "-", "negatif baskin (duygu modeli etiketi)")
        add("ek: k-core", f"en buyuk k: tum ag {kdist[kdist.graph == g].k.max()}, en buyuk bilesen {r.max_core:.0f}; "
            f"2-core payi (en buyuk bilesen) %{100*r.two_core_share:.0f}",
            f"ER {erK.null_mean:.1f}, konfig {cfK.null_mean:.1f}",
            "en buyuk k derece dagilimiyla aciklaniyor (konfig ile ayni ya da dusuk)")
    return pd.DataFrame(rows)


# ======================================================================== GRAFIKLER
def plot_degree_distributions(dist, path):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    for ax, g in zip(axes, GRAPHS):
        for kind in ("in", "out", "total"):
            d = dist[(dist.graph == g) & (dist.kind == kind) & (dist.k > 0)]
            ax.loglog(d.k, d.ccdf, "-o", color=KIND_COLORS[kind], ms=3.5, lw=1.6, label=KIND_TR[kind])
        ax.set_title(g, color=INK, fontsize=12, loc="left")
        ax.set_xlabel("derece k (log)", color=INK2)
        ax.grid(True, which="major", color=GRID, lw=0.8)
        _style(ax)
    axes[0].set_ylabel("P(K ≥ k)  (log; k=0 log eksende gösterilemez)", color=INK2)
    axes[0].legend(frameon=False, title="derece", loc="lower left")
    fig.suptitle("Derece dağılımları (tamamlayıcı birikimli dağılım, CCDF)", x=0.01, ha="left", color=INK, fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_powerlaw(fits, pl, path, kind="total"):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, g in zip(axes, GRAPHS):
        f = fits[(g, kind)]
        r = pl[(pl.graph == g) & (pl.kind == kind)].iloc[0]
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore")
            f.plot_ccdf(ax=ax, color=INK, marker="o", ls="none", ms=3.5, label="veri (k ≥ xmin)")
            f.power_law.plot_ccdf(ax=ax, color=BLUE, lw=1.8, label=f"güç kanunu α={r.alpha:.2f}")
            f.lognormal.plot_ccdf(ax=ax, color=ORANGE, lw=1.8, ls="--", label="log-normal")
            f.exponential.plot_ccdf(ax=ax, color=GREEN, lw=1.8, ls=":", label="üstel")
        ax.set_ylim(bottom=max(1e-4, 0.5 / r.n_tail))
        ax.set_title(f"{g}  (xmin={r.xmin:.0f}, kuyruk n={r.n_tail:.0f})", color=INK, fontsize=11, loc="left")
        ax.text(0.03, 0.04, f"bootstrap p={r.gof_p:.2f}\nLR log-normal p={r.p_vs_lognormal:.2f}\n"
                f"LR üstel p={r.p_vs_exponential:.1g}", transform=ax.transAxes, fontsize=8.5, color=INK2, va="bottom")
        ax.set_xlabel("toplam derece k (log)", color=INK2)
        ax.grid(True, which="major", color=GRID, lw=0.8)
        _style(ax)
    axes[0].set_ylabel("P(K ≥ k | k ≥ xmin)", color=INK2)
    axes[0].legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.suptitle("Güç kanunu, log-normal ve üstel uyum (toplam derece)", x=0.01, ha="left", color=INK, fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _real_vs_null_panel(ax, cmp, metric, title, log=False):
    ys = np.arange(len(GRAPHS))
    for i, g in enumerate(GRAPHS):
        s = cmp[(cmp.graph == g) & (cmp.metric == metric)]
        for j, (model, off) in enumerate((("ER_bagli", -0.15), ("konfig_bagli", 0.15))):
            r = s[s.model == model]
            if r.empty:
                continue
            r = r.iloc[0]
            ax.plot([r.null_min, r.null_max], [i + off] * 2, color=NULL_COLORS[model], lw=2, solid_capstyle="round")
            ax.plot(r.null_mean, i + off, "o", color=NULL_COLORS[model], ms=8, mec="white", mew=1.5)
        ax.plot(s.real.iloc[0], i, "D", color=BLUE, ms=9, mec="white", mew=1.5)
        ax.annotate(f"{s.real.iloc[0]:.3g}", (s.real.iloc[0], i), xytext=(0, 9), textcoords="offset points",
                    ha="center", fontsize=8.5, color=INK)
    ax.set_yticks(ys, GRAPHS)
    ax.invert_yaxis()
    if log:
        ax.set_xscale("log")
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.grid(True, axis="x", color=GRID, lw=0.8)
    _style(ax)


def _null_legend(fig):
    h = [Line2D([], [], marker="D", ls="none", color=BLUE, ms=8, label="gerçek ağ"),
         Line2D([], [], marker="o", color=NULL_COLORS["ER_bagli"], lw=2, ms=7, label=NULL_TR["ER_bagli"] + " (ort., min–maks)"),
         Line2D([], [], marker="o", color=NULL_COLORS["konfig_bagli"], lw=2, ms=7, label=NULL_TR["konfig_bagli"] + " (ort., min–maks)")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.02))


def plot_path_clustering(cmp, path, n_samples):
    fig, axes = plt.subplots(1, 3, figsize=(14, 3.8))
    _real_vs_null_panel(axes[0], cmp, "avg_shortest_path", "Ortalama en kısa yol L")
    _real_vs_null_panel(axes[1], cmp, "avg_clustering", "Ortalama kümelenme C (log)", log=True)
    _real_vs_null_panel(axes[2], cmp, "transitivity", "Global kümelenme (transitivity, log)", log=True)
    fig.suptitle(f"Küçük dünya testi: en büyük bileşen vs aynı n, m ile rastgele ağlar ({n_samples}'er örnek)",
                 x=0.01, ha="left", color=INK, fontsize=13)
    _null_legend(fig)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_real_vs_random(cmp, path, n_samples):
    mets = [("avg_shortest_path", "L"), ("diameter", "çap"), ("avg_clustering", "C"),
            ("transitivity", "transitivity"), ("degree_assortativity", "derece r"),
            ("modularity", "Louvain Q"), ("max_core", "en büyük k-core"), ("max_degree", "en büyük derece")]
    fig, axes = plt.subplots(2, 4, figsize=(15, 6.2))
    for ax, (m, t) in zip(axes.ravel(), mets):
        _real_vs_null_panel(ax, cmp, m, t, log=m in ("avg_clustering", "transitivity"))
    fig.suptitle(f"Gerçek ağ ile rastgele ağlar (en büyük bileşen, aynı n ve m, {n_samples}'er örnek)",
                 x=0.01, ha="left", color=INK, fontsize=13)
    _null_legend(fig)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_kcore(graphs, kdist, path, seed=SEED):
    fig = plt.figure(figsize=(14, 5.2))
    ax = fig.add_subplot(1, 2, 1)
    width = 0.26
    ks = sorted(kdist.k.unique())
    for i, (g, col) in enumerate(zip(GRAPHS, (BLUE, ORANGE, GREEN))):
        d = kdist[kdist.graph == g].set_index("k").reindex(ks)
        x = np.arange(len(ks)) + (i - 1) * width
        ax.bar(x, d.shell_size, width - 0.03, color=col, label=g)
        for xi, v in zip(x, d.shell_size):
            if pd.notna(v):
                ax.text(xi, v * 1.15, f"{int(v)}", ha="center", fontsize=8, color=INK)
    ax.set_yscale("log")
    ax.set_xticks(np.arange(len(ks)), [f"k={k}" for k in ks])
    ax.set_ylabel("kabuktaki kullanıcı (log)", color=INK2)
    ax.set_title("k-kabuk büyüklükleri (core numarası = k)", color=INK, fontsize=11, loc="left")
    ax.legend(frameon=False)
    ax.grid(True, axis="y", color=GRID, lw=0.8)
    _style(ax)

    ax2 = fig.add_subplot(1, 2, 2)
    U = undirected_simple(graphs["Gdir"])
    core = nx.core_number(U)
    H = U.subgraph([v for v, c in core.items() if c >= 2]).copy()
    pos = nx.spring_layout(H, seed=seed, k=0.6 / np.sqrt(max(H.number_of_nodes(), 1)), iterations=150)
    shell_cols = {2: "#a9c8ee", 3: "#5b9be5", 4: "#0d4fa0", 5: "#08306b"}
    nx.draw_networkx_edges(H, pos, ax=ax2, edge_color="#cfcfcf", width=0.5)
    for k in sorted(set(core[v] for v in H)):
        nl = [v for v in H if core[v] == k]
        nx.draw_networkx_nodes(H, pos, nodelist=nl, ax=ax2, node_size=[6 + 2.5 * H.degree(v) for v in nl],
                               node_color=shell_cols.get(k, "#08306b"), edgecolors="white", linewidths=0.3,
                               label=f"core {k} ({len(nl)})")
    ax2.legend(frameon=False, loc="lower right", fontsize=9, title="Gdir, 2-core ve üstü")
    ax2.set_title(f"Gdir 2-core: {H.number_of_nodes()} kullanıcı (ağın %{100*H.number_of_nodes()/U.number_of_nodes():.0f}'i)",
                  color=INK, fontsize=11, loc="left")
    ax2.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ======================================================================== CALISTIRMA
def run(data_path, tables_dir, figures_dir=None, n_boot=200, n_samples=20, seed=SEED, log=print):
    """main.py icin. Mevcut tablolardan yalnizca OKUR (centrality_results, nodes, community_membership,
    fandom_assortativity); hicbir mevcut dosyanin uzerine yazmaz. Ciktilar topology_*.csv ve topoloji_*.png."""
    import contextlib, io
    T = Path(tables_dir)
    with contextlib.redirect_stdout(io.StringIO()):
        rep = nc.load_replies(data_path)
        edges = nc.build_edge_list(rep)
    graphs = nc.build_graphs(edges)
    for g in GRAPHS:
        _check_graph(graphs[g], g)

    log("    derece dagilimi ve heterojenlik")
    dist, het, tabs = degree_outputs(graphs)
    dist.to_csv(T / "topology_degree_distribution.csv", index=False, encoding="utf-8-sig")
    het.to_csv(T / "topology_degree_heterogeneity.csv", index=False, encoding="utf-8-sig")
    pd.concat([t.assign(graph=g) for g, t in tabs.items()]).to_csv(
        T / "topology_node_degrees.csv", index=False, encoding="utf-8-sig")

    log(f"    guc kanunu (Clauset; {n_boot} bootstrap)")
    pl, fits = powerlaw_outputs(tabs, n_boot, seed)
    pl.to_csv(T / "topology_powerlaw.csv", index=False, encoding="utf-8-sig")

    log(f"    kucuk dunya ve rastgele referanslar ({n_samples} ornek / model)")
    real, cmp, samples, sw, notes = small_world_outputs(graphs, n_samples, seed, log)
    real.to_csv(T / "topology_smallworld_real.csv", index=False, encoding="utf-8-sig")
    cmp.to_csv(T / "topology_random_comparison.csv", index=False, encoding="utf-8-sig")
    samples.to_csv(T / "topology_random_samples.csv", index=False, encoding="utf-8-sig")
    sw.to_csv(T / "topology_smallworld_index.csv", index=False, encoding="utf-8-sig")

    log("    k-core")
    cent = pd.read_csv(T / "centrality_results.csv", encoding="utf-8-sig") if (T / "centrality_results.csv").exists() else None
    if cent is not None:
        cent = cent[["graph", "user_id", "in_degree", "out_degree", "betweenness", "closeness", "pagerank",
                     "in_strength", "out_strength"]]
    comms = {}
    if (T / "nodes.csv").exists():
        nd = pd.read_csv(T / "nodes.csv", encoding="utf-8-sig")
        comms["Gdir"] = nd[["user_id", "louvain_gdir"]].dropna().rename(columns={"louvain_gdir": "community"})
    if (T / "community_membership.csv").exists():
        cm = pd.read_csv(T / "community_membership.csv", encoding="utf-8-sig")
        comms["Gpos"] = cm[["user_id", "community"]]
    knodes, kdist, kprof, kcvp, ktop, ktc = kcore_outputs(graphs, cent, comms)
    ktc.to_csv(T / "topology_kcore_top_centrality.csv", index=False, encoding="utf-8-sig")
    knodes.to_csv(T / "topology_kcore_nodes.csv", index=False, encoding="utf-8-sig")
    kdist.to_csv(T / "topology_kcore_distribution.csv", index=False, encoding="utf-8-sig")
    kprof.to_csv(T / "topology_kcore_profile.csv", index=False, encoding="utf-8-sig")
    kcvp.to_csv(T / "topology_kcore_core_vs_periphery.csv", index=False, encoding="utf-8-sig")
    ktop.to_csv(T / "topology_kcore_top_users.csv", index=False, encoding="utf-8-sig")

    log("    gercek dunya degerlendirmesi")
    df = pd.read_csv(data_path, encoding="utf-8-sig")
    data_provenance(df).to_csv(T / "topology_data_provenance.csv", index=False, encoding="utf-8-sig")
    rr = rep.rename(columns={"user_id": "Source", "target_user_id": "Target", "video_id": "video"})
    rr = rr[rr.Source != rr.Target]
    vcs = [video_concentration(rr, comms[g], scheme=s) for g, s in (("Gdir", "Gdir Louvain (|skor|)"),
                                                                     ("Gpos", "Gpos Louvain (5. uye)")) if g in comms]
    if vcs:
        pd.concat(vcs).to_csv(T / "topology_video_concentration.csv", index=False, encoding="utf-8-sig")
    local_reply_sensitivity(rep).to_csv(T / "topology_sensitivity_local_replies.csv", index=False, encoding="utf-8-sig")
    fa = pd.read_csv(T / "fandom_assortativity.csv", encoding="utf-8-sig") if (T / "fandom_assortativity.csv").exists() else None
    rw = realworld_table(graphs, het, pl, real, cmp, kdist, fa, edges)
    rw.to_csv(T / "topology_realworld_properties.csv", index=False, encoding="utf-8-sig")

    if figures_dir:
        F = Path(figures_dir)
        plot_degree_distributions(dist, F / "topoloji_derece_dagilimi.png")
        plot_powerlaw(fits, pl, F / "topoloji_guc_kanunu.png")
        plot_path_clustering(cmp, F / "topoloji_kucuk_dunya.png", n_samples)
        plot_real_vs_random(cmp, F / "topoloji_gercek_vs_rastgele.png", n_samples)
        plot_kcore(graphs, kdist, F / "topoloji_kcore.png", seed)
    return {"powerlaw": pl, "real": real, "compare": cmp, "smallworld": sw, "kcore": kdist, "realworld": rw}
