"""Bag gucu, kopruler, benzerlik, HITS/SimRank, uclu kapanma ve Louvain-Leiden karsilastirmasi.

Calistirma (proje klasorunde, main.py ciktilari hazirken):
    python src/tie_link_analysis.py                       # tum bolumler, paralel
    python src/tie_link_analysis.py --sections bag kopru  # secili bolumler

Yontem notlari
- Aksi yazilmadikca ag, Gdir'in yonsuz izdusumudur: iki kullanici arasinda herhangi bir yonde en az bir
  yanit varsa bir kenar. Bag gucu = iki yondeki toplam yanit sayisi.
- Bag sinifi: zayif = 1 yanit, orta = 2, guclu = 3 ve uzeri. Esikler tercihtir.
- Fandom etiketi kullanicinin en cok andigi gruptur; hayranlik anlamina gelmez.
Ciktilar: outputs/tables/link_*.csv ve outputs/figures/baglanti_*.png
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":   # main.py ile ayni gerekce
    sys.exit(subprocess.call([sys.executable, *sys.argv],
                             env={**os.environ, "PYTHONHASHSEED": "0", "OPENBLAS_NUM_THREADS": "2",
                                  "PYTHONIOENCODING": "utf-8"}))

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import contextlib
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import scipy.sparse as sp
from matplotlib.colors import LinearSegmentedColormap
from scipy.sparse.csgraph import connected_components, shortest_path
from scipy.stats import fisher_exact, spearmanr
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

import network_construction as nc
from advanced_network_analysis import BLUE, GRAY, GREEN, INK, INK2, ORANGE, _style, largest_cc, undirected_simple
from intercommunity import BLUES, wilson_interval

SEED = 42
RED = "#ec4647"
CLASSES = ["zayıf (1)", "orta (2)", "güçlü (3+)"]
SENT = {"negatif": RED, "nötr": GRAY, "pozitif": BLUE}
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelcolor": INK2, "text.color": INK,
                     "savefig.dpi": 160, "savefig.bbox": "tight"})


def tr(x, nd=1):
    return f"{x:.{nd}f}".replace(".", ",")


def short(u):
    return u[:6]


def measures(rows):
    return pd.DataFrame(rows, columns=["ölçü", "değer"])


class Ctx:
    def __init__(self, data, out):
        self.data, self.T, self.F = Path(data), Path(out) / "tables", Path(out) / "figures"
        with contextlib.redirect_stdout(io.StringIO()):
            rep = nc.load_replies(data)
            self.edges = nc.build_edge_list(rep)
            self.graphs = nc.build_graphs(self.edges)
        self.rep = rep[rep.user_id != rep.target_user_id].copy()
        self.U = undirected_simple(self.graphs["Gdir"])
        lab = self.read("user_fandom_group_labels").dropna(subset=["group"])
        self.group = dict(zip(lab.user_id, lab.group))

    def read(self, name):
        return pd.read_csv(self.T / f"{name}.csv", encoding="utf-8-sig")

    def save(self, df, name):
        df.to_csv(self.T / f"link_{name}.csv", index=False, encoding="utf-8-sig")

    def fig(self, f, name):
        f.savefig(self.F / f"baglanti_{name}.png", facecolor="white")
        plt.close(f)

    def big_community(self):
        """Kullanici -> Gpos Louvain toplulugu (yalnizca etiketlenmis 41 buyuk topluluk)."""
        big = set(self.read("community_fandom_labels").community)
        m = self.read("community_membership")
        return {u: k for u, k in zip(m.user_id, m.community) if k in big}

    def ties(self):
        """Yonsuz kullanici cifti tablosu."""
        e = self.edges[~self.edges.is_self_loop].copy()
        e["a"], e["b"] = np.minimum(e.Source, e.Target), np.maximum(e.Source, e.Target)
        t = e.groupby(["a", "b"], as_index=False).agg(
            n=("W", "sum"), pos=("n_pos", "sum"), neg=("n_neg", "sum"), neu=("n_neu", "sum"),
            yon=("W", "size"), net=("net_sentiment", "sum"))
        t["sinif"] = np.select([t.n == 1, t.n == 2], CLASSES[:2], CLASSES[2])
        t["ortak"] = [len(set(self.U[a]) & set(self.U[b])) for a, b in zip(t.a, t.b)]
        ga, gb = t.a.map(self.group), t.b.map(self.group)
        t["fandom"] = np.select([ga.isna() | gb.isna(), ga == gb], ["etiketsiz", "aynı"], "farklı")
        return t


# ------------------------------------------------------------------ cizim yardimcilari
def pbar(ax, labels, vals, color, fmt, pad=.25):
    b = ax.barh(range(len(vals)), vals, color=color, height=.62)
    ax.set_yticks(range(len(vals)), labels)
    ax.invert_yaxis()
    ax.bar_label(b, [fmt(v) for v in vals], padding=4, color=INK)
    _style(ax)
    ax.set_xticks([])
    ax.set_xlim(0, max(vals) * (1 + pad))


def err(ax, x, p, lo, hi, color, nd=0, **kw):
    """Yuzde + guven araligi noktalari, degerleri yaninda."""
    p, lo, hi = (100 * np.asarray(v, float) for v in (p, lo, hi))
    ax.errorbar(x, p, [p - lo, hi - p], fmt="o", ms=8, color=color, lw=2, **kw)
    for i, v in zip(x, p):
        ax.annotate(f"%{tr(v, nd)}", (i, v), (9, 0), textcoords="offset points", va="center")
    _style(ax)


def stacked(ax, p, n):
    left = np.zeros(len(p))
    for k in SENT:
        ax.barh(range(len(p)), p[k], left=left, color=SENT[k], height=.62, edgecolor="white", linewidth=1.5, label=k)
        for i, v in enumerate(p[k]):
            ax.text(left[i] + v / 2, i, f"%{tr(100 * v)}", ha="center", va="center",
                    color=INK if k == "nötr" else "white", fontweight="bold")
        left += p[k].values
    ax.set_yticks(range(len(p)), [f"{i}\n(n = {int(v)})" for i, v in n.items()])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, .97), borderpad=0)


def heat(ax, M, labels, cmap, lo, hi):
    ax.imshow(M, cmap=cmap, vmin=lo, vmax=hi, aspect="auto")
    ax.set_xticks(range(len(labels)), labels, rotation=40, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    for i, j in np.ndindex(M.shape):
        ax.text(j, i, tr(M[i, j], 2), ha="center", va="center", fontsize=8.5,
                color="white" if abs(M[i, j]) > .6 * hi else INK)
    ax.set_xticks(np.arange(-.5, len(labels)), minor=True)
    ax.set_yticks(np.arange(-.5, len(labels)), minor=True)
    ax.grid(which="minor", color="white", lw=1.5)
    ax.tick_params(which="both", length=0)
    for s in ax.spines.values():
        s.set_visible(False)


# ------------------------------------------------------------------ 1-2. Veri ve duygu ozeti
def sec_veri(c):
    d = pd.read_csv(c.data, encoding="utf-8-sig")
    isr = d.is_reply.astype(str).str.lower().eq("true")
    per = d.groupby("user_id").size()
    c.save(measures([
        ("yorum", len(d)), ("yanıt", isr.sum()), ("ana yorum", (~isr).sum()), ("video", d.video_id.nunique()),
        ("yorum yazan kullanıcı", per.size), ("tek yorumlu kullanıcı payı", (per == 1).mean()),
        ("en büyük videonun yorum payı", d.video_id.value_counts(normalize=True).iloc[0])]), "veri_ozeti")
    yr = d.published_at.str[:4].value_counts().sort_index()
    f, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    ax[0].bar_label(ax[0].bar(yr.index, yr.values, color=BLUE, width=.65), padding=3, color=INK)
    ax[0].set_title("Yıla göre yorum sayısı")
    bins = pd.cut(per, [0, 1, 2, 5, 10, 1e9], labels=["1", "2", "3-5", "6-10", "11+"]).value_counts().sort_index()
    ax[1].bar_label(ax[1].bar(bins.index.astype(str), bins.values, color=BLUE, width=.65), padding=3, color=INK)
    ax[1].set(title="Kullanıcı başına yorum sayısı", xlabel="yazdığı yorum", ylabel="kullanıcı")
    for a in ax:
        _style(a)
        a.margins(y=.12)
    f.tight_layout()
    c.fig(f, "veri_ozeti")

    m = {"negative": "negatif", "neutral": "nötr", "positive": "pozitif"}
    sets = {"Ana yorumlar": d[~isr], "Tüm yanıtlar": d[isr], "Kullanıcılar arası yanıtlar": c.rep}
    tab = pd.DataFrame({k: v.predicted_sentiment.map(m).value_counts() for k, v in sets.items()}).T[list(SENT)]
    n = tab.sum(axis=1)
    c.save(tab.assign(n=n).rename_axis("küme").reset_index(), "duygu_dagilimi")
    f, ax = plt.subplots(figsize=(9, 2.8))
    stacked(ax, tab.div(n, axis=0), n)
    ax.set_title("Duygu dağılımı (BERTürk etiketi)", pad=26)
    c.fig(f, "duygu_dagilimi")


# ------------------------------------------------------------------ 3. Guclu / zayif baglar
def sec_bag(c):
    t = c.ties()
    rng = np.random.default_rng(SEED)
    rows = []
    for k in CLASSES:
        s = t[t.sinif == k]
        # Aralik, baglar yeniden orneklenerek bulunur: ayni ciftin yanitlari birbirinden bagimsiz degil.
        idx = rng.integers(0, len(s), (2000, len(s)))
        n = s.n.values[idx].sum(1)
        bn, bp = s.neg.values[idx].sum(1) / n, s.pos.values[idx].sum(1) / n
        fl = s[s.fandom != "etiketsiz"]
        rows.append({"sınıf": k, "bağ": len(s), "bağ_payı": len(s) / len(t), "yanıt": s.n.sum(),
                     "yanıt_payı": s.n.sum() / t.n.sum(),
                     "negatif": s.neg.sum() / s.n.sum(), "neg_alt": np.quantile(bn, .025), "neg_üst": np.quantile(bn, .975),
                     "pozitif": s.pos.sum() / s.n.sum(), "poz_alt": np.quantile(bp, .025), "poz_üst": np.quantile(bp, .975),
                     "nötr": s.neu.sum() / s.n.sum(), "karşılıklı": (s.yon == 2).mean(),
                     "ortak_komşulu": (s.ortak > 0).mean(),
                     "farklı_fandom": (fl.fandom == "farklı").mean(), "fandom_etiketli_bağ": len(fl)})
    R = pd.DataFrame(rows)
    c.save(R, "bag_gucu")
    two = t[t.n >= 2]
    kind = np.select([(two.pos > 0) & (two.neg > 0), two.neg > 0, two.pos > 0],
                     ["hem pozitif hem negatif", "negatif (nötr olabilir)", "pozitif (nötr olabilir)"], "yalnız nötr")
    c.save(pd.Series(kind).value_counts().rename_axis("2+ yanıtlı bağın içeriği").reset_index(name="bağ"), "bag_duygu_karisimi")

    f, ax = plt.subplots(1, 3, figsize=(14, 3.9), gridspec_kw=dict(wspace=.3))
    vc = t.n.value_counts().sort_index()
    ax[0].loglog(vc.index, vc.values, "o", color=BLUE, ms=7, mec="white")
    ax[0].set(title="Bağ gücü dağılımı", xlabel="çift arasındaki yanıt sayısı", ylabel="bağ sayısı")
    _style(ax[0])
    x = np.arange(3)
    for i, (col, color, lab) in enumerate([("bağ_payı", BLUE, "bağların payı"), ("yanıt_payı", ORANGE, "yanıtların payı")]):
        b = ax[1].bar(x + (i - .5) * .38, 100 * R[col], .36, color=color, label=lab)
        ax[1].bar_label(b, [f"%{tr(100 * v, 0)}" for v in R[col]], padding=2, color=INK)
    ax[1].set_xticks(x, CLASSES)
    ax[1].set_yticks([])
    ax[1].margins(y=.12)
    ax[1].legend(frameon=False)
    ax[1].set_title("Bağ ve yanıt payı")
    _style(ax[1])
    err(ax[2], x - .05, R.negatif, R.neg_alt, R["neg_üst"], RED, label="negatif")
    err(ax[2], x + .05, R.pozitif, R.poz_alt, R["poz_üst"], BLUE, label="pozitif")
    ax[2].set_xticks(x, CLASSES)
    ax[2].set(title="Bağ gücüne göre duygu (%95 aralık)", ylabel="yanıtların yüzdesi", xlim=(-.4, 2.6), ylim=(0, 85))
    ax[2].legend(frameon=False, ncol=2, loc="upper left")
    c.fig(f, "bag_gucu")


# ------------------------------------------------------------------ 5. Yol uzunlugu, bilesenler
def sec_yol(c):
    f, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    rows = []
    for (name, G), col in zip(c.graphs.items(), [BLUE, GREEN, RED]):
        U = undirected_simple(G)
        L = largest_cc(U)
        D = shortest_path(nx.to_scipy_sparse_array(L, weight=None, format="csr"), unweighted=True)
        v = D[np.triu_indices_from(D, 1)].astype(int)
        h = np.bincount(v) / len(v)
        ax[0].plot(range(1, len(h)), 100 * h[1:], color=col, lw=2, label=f"{name} (ort. {tr(v.mean(), 2)}, çap {v.max()})")
        sizes = np.sort([len(x) for x in nx.connected_components(U)])[::-1]
        ax[1].loglog(range(1, len(sizes) + 1), sizes, color=col, lw=2, label=name)
        rows.append({"ağ": name, "en_büyük_bileşen": len(L), "ortalama_yol": v.mean(), "medyan_yol": np.median(v),
                     "çap": v.max(), "bileşen": len(sizes), "iki_kişilik_bileşen": (sizes == 2).sum()})
    ax[0].set(title="En kısa yol uzunluğu (en büyük bileşen)", xlabel="adım sayısı", ylabel="çiftlerin yüzdesi")
    ax[1].set(title="Bileşen büyüklükleri", xlabel="sıra", ylabel="kullanıcı")
    for a in ax:
        a.legend(frameon=False)
        _style(a)
    f.tight_layout()
    c.fig(f, "yol_bilesen")
    c.save(pd.DataFrame(rows), "yol_bilesen")


# ------------------------------------------------------------------ 6. Merkezilik
MES = {"in_degree": "İç derece", "out_degree": "Dış derece", "betweenness_sayi": "Arasındalık",
       "closeness_sayi": "Yakınlık", "eigenvector_lwcc_sayi": "Özvektör", "pagerank_sayi": "PageRank",
       "hits_hub_lwcc_sayi": "HITS hub", "hits_authority_lwcc_sayi": "HITS authority"}


def sec_merkez(c):
    d = c.read("centrality_results")
    d = d[(d.graph == "Gdir") & d.in_largest_wcc]
    S = d[list(MES)].corr("spearman")
    S.index = S.columns = list(MES.values())
    c.save(S.round(4).rename_axis("ölçüt").reset_index(), "merkezilik_spearman")
    top = pd.DataFrame({lab: d.nlargest(10, k).user_id.map(short).values for k, lab in MES.items()})
    top.insert(0, "sıra", range(1, 11))
    c.save(top, "merkezilik_ilk10")
    f, ax = plt.subplots(figsize=(7.6, 6))
    heat(ax, S.values, list(S), LinearSegmentedColormap.from_list("d", [RED, "#efefef", BLUE]), -1, 1)
    ax.set_title("Merkezilik ölçütleri arası Spearman korelasyonu\n(Gdir, en büyük bileşen)")
    c.fig(f, "merkezilik_korelasyon")
    f, ax = plt.subplots(1, 4, figsize=(14, 3.8))
    for a, k in zip(ax, ["in_degree", "betweenness_sayi", "closeness_sayi", "eigenvector_lwcc_sayi"]):
        s = d.nlargest(8, k)
        small = s[k].max() < 1e-3       # arasindalik cok kucuk: 100 000 ile carpilip gosterilir
        pbar(a, s.user_id.map(short), s[k].values * (1e5 if small else 1), BLUE, lambda v, nd=2 if small else 4: tr(v, nd))
        a.set_title(MES[k] + (" (× 100.000)" if small else ""))
    f.tight_layout()
    c.fig(f, "merkezilik_ilk8")


# ------------------------------------------------------------------ 7. Ortak komsu, Jaccard, kosinus
def adjacency(t, nodes):
    """Ikili (A) ve yanit sayisi agirlikli (W) simetrik komsuluk matrisi."""
    ix = {u: i for i, u in enumerate(nodes)}
    t = t[t.a.isin(ix) & t.b.isin(ix)]
    i, j = t.a.map(ix).values, t.b.map(ix).values
    W = sp.coo_matrix((np.r_[t.n, t.n].astype(float), (np.r_[i, j], np.r_[j, i])), shape=(len(nodes),) * 2).tocsr()
    return (W > 0).astype(float).tocsr(), W


def similarity_pairs(A, W, nodes):
    """En az bir ortak komsusu olan butun ciftler."""
    cn = sp.triu(A @ A.T, 1).tocoo()
    i, j = cn.row, cn.col
    d = np.asarray(A.sum(1)).ravel()
    nw = np.sqrt(np.asarray(W.multiply(W).sum(1)).ravel())
    dot = np.asarray((W @ W.T).tocsr()[i, j]).ravel()
    n = np.array(nodes)
    return pd.DataFrame(dict(a=n[i], b=n[j], i=i, j=j, ortak=cn.data.astype(int),
                             jaccard=cn.data / (d[i] + d[j] - cn.data), kosinus=dot / (nw[i] * nw[j]),
                             deg_a=d[i].astype(int), deg_b=d[j].astype(int)))


def sec_benzer(c):
    nodes = list(c.U)
    A, W = adjacency(c.ties(), nodes)
    P = similarity_pairs(A, W, nodes)
    core = P[P[["deg_a", "deg_b"]].min(axis=1) >= 3].copy()
    core["grup_a"], core["grup_b"] = core.a.map(c.group), core.b.map(c.group)
    n = len(nodes)
    c.save(measures([
        ("tüm kullanıcı çiftleri", n * (n - 1) // 2), ("en az 1 ortak komşulu çift", len(P)),
        ("en az 2 ortak komşulu çift", (P.ortak >= 2).sum()),
        ("ortak komşulu çiftlerde Jaccard = 1 payı", (P.jaccard > .999).mean()),
        ("3+ komşulu kullanıcı", int((A.sum(1) >= 3).sum())), ("3+ komşulu, ortak komşulu çift", len(core)),
        ("bunlarda medyan Jaccard", core.jaccard.median()), ("bunlarda medyan kosinüs", core.kosinus.median()),
        ("Spearman (Jaccard, kosinüs)", spearmanr(core.jaccard, core.kosinus)[0])]), "benzerlik_ozet")
    out = core.sort_values(["jaccard", "ortak"], ascending=False).head(50).drop(columns=["i", "j"])
    c.save(out, "benzerlik_en_yakin_ciftler")

    lab = core.dropna(subset=["grup_a", "grup_b"]).copy()
    lab["ayni"] = lab.grup_a == lab.grup_b
    lab["dilim"] = pd.cut(lab.jaccard, [0, .1, .2, .3, 1], labels=["0-0,1", "0,1-0,2", "0,2-0,3", "0,3+"])
    g = lab.groupby("dilim", observed=False).ayni.agg(aynı="sum", çift="size").reset_index()
    g["oran"] = g["aynı"] / g["çift"]
    g["alt"], g["üst"] = wilson_interval(g["aynı"], g["çift"])
    # Taban: 3+ komsulu etiketli kullanicilardan rastgele secilen ciftin ayni grupta olma olasiligi
    gs = pd.Series([c.group[u] for u, k in c.U.degree() if k >= 3 and u in c.group]).value_counts()
    base = (gs * (gs - 1)).sum() / (gs.sum() * (gs.sum() - 1))
    g["rastgele_çift"] = base
    c.save(g, "benzerlik_fandom")

    f, ax = plt.subplots(1, 3, figsize=(14, 3.9), gridspec_kw=dict(wspace=.3))
    vc = P.ortak.value_counts().sort_index()
    ax[0].bar_label(ax[0].bar(vc.index.astype(str), vc.values, color=BLUE, width=.65), padding=2, color=INK)
    ax[0].set_yscale("log")
    ax[0].set_ylim(1, 2e5)
    ax[0].set(title="Ortak komşu sayısı", xlabel="ortak komşu", ylabel="kullanıcı çifti")
    ax[1].scatter(core.jaccard, core.kosinus, s=14, color=BLUE, alpha=.35, lw=0)
    ax[1].set(title="Jaccard ve kosinüs (3+ komşulu çiftler)", xlabel="Jaccard", ylabel="kosinüs (yanıt sayısı ağırlıklı)")
    err(ax[2], np.arange(4), g.oran, g["alt"], g["üst"], BLUE)
    ax[2].axhline(100 * base, color=INK2, ls="--", lw=1)
    ax[2].text(3.8, 100 * base - 2, f"rastgele çift %{tr(100 * base, 0)}", ha="right", va="top", color=INK2, fontsize=9)
    ax[2].set_xticks(range(4), [f"{a}\nn={b}" for a, b in zip(g.dilim, g["çift"])])
    ax[2].set(title="Benzer çiftler aynı grubu mu konuşuyor?", xlabel="Jaccard", ylabel="aynı grup (%)", xlim=(-.3, 3.8), ylim=(0, 105))
    for a in ax:
        _style(a)
    c.fig(f, "benzerlik")

    us = list(dict.fromkeys(u for r in out.head(12).itertuples() for u in (r.a, r.b)))[:14]
    X = W[[nodes.index(u) for u in us]].toarray()
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    f, ax = plt.subplots(figsize=(8, 6.4))
    heat(ax, X @ X.T, [short(u) for u in us], BLUES, 0, 1)
    ax.set_title("En benzer kullanıcılar arasında kosinüs benzerliği")
    c.fig(f, "benzerlik_matris")


# ------------------------------------------------------------------ 8. HITS, PageRank, SimRank
def simrank(A, C=.8, tol=1e-4, max_iter=100):
    """Yonsuz SimRank (Jeh ve Widom, 2002): s(a,a) = 1, s(a,b) = C * komsu ciftlerinin ortalama benzerligi."""
    d = np.asarray(A.sum(0)).ravel()
    P = (A @ sp.diags(1 / d)).astype(np.float32).T.tocsr()
    S = np.eye(A.shape[0], dtype=np.float32)
    for it in range(1, max_iter + 1):
        N = C * (P @ (P @ S).T)
        np.fill_diagonal(N, 1)
        delta = float(np.abs(N - S).max())
        S = N
        if delta < tol:
            return S, it
    raise RuntimeError(f"SimRank {max_iter} adimda yakinsamadi (fark {delta:.2e})")


def sec_link(c):
    d = c.read("centrality_results")
    d = d[(d.graph == "Gdir") & d.in_largest_wcc].copy()
    PR, AU, HU = "pagerank_sayi", "hits_authority_lwcc_sayi", "hits_hub_lwcc_sayi"
    top = {k: set(d.nlargest(20, k).user_id) for k in (PR, AU, HU)}
    rows = [("Spearman PageRank - authority", spearmanr(d[PR], d[AU])[0]),
            ("Spearman PageRank - hub", spearmanr(d[PR], d[HU])[0]),
            ("ilk 20 ortak: PageRank ve authority", len(top[PR] & top[AU])),
            ("ilk 20 ortak: PageRank ve hub", len(top[PR] & top[HU])),
            ("ilk 20 ortak: hub ve authority", len(top[HU] & top[AU])),
            ("en yüksek authority değerinin payı", d[AU].max() / d[AU].sum()),
            ("en yüksek PageRank değerinin payı", d[PR].max() / d[PR].sum())]
    L = largest_cc(c.U)
    nodes = [u for u in c.U if u in L]
    A, W = adjacency(c.ties(), nodes)
    S, it = simrank(A)
    P = similarity_pairs(A, W, nodes)
    P["simrank"] = S[P.i.values, P.j.values]
    core = P[P[["deg_a", "deg_b"]].min(axis=1) >= 3]
    total = len(nodes) * (len(nodes) - 1) // 2
    rows += [("SimRank yineleme sayısı", it), ("SimRank > 0,001 olan çift payı", ((S > .001).sum() - len(nodes)) / 2 / total),
             ("ortak komşulu çift payı", len(P) / total),
             ("Spearman SimRank - Jaccard (3+ komşulu)", spearmanr(core.simrank, core.jaccard)[0]),
             ("Spearman SimRank - kosinüs (3+ komşulu)", spearmanr(core.simrank, core.kosinus)[0])]
    c.save(measures(rows), "hits_pagerank_simrank")
    c.save(core.sort_values("simrank", ascending=False).head(50).drop(columns=["i", "j"]), "simrank_en_yakin_ciftler")

    f, ax = plt.subplots(1, 4, figsize=(17, 4.1), gridspec_kw=dict(wspace=.4))
    for a, k, t in [(ax[0], AU, "Authority: en çok yanıt çekenler"), (ax[1], HU, "Hub: authority'lere yazanlar")]:
        s = d.nlargest(8, k)
        pbar(a, s.user_id.map(short), s[k].values, BLUE, lambda v: tr(v, 3))
        a.set_title(t)
    both = d.user_id.isin(top[PR] | top[AU])
    ax[2].scatter(d[PR].rank(ascending=False)[both], d[AU].rank(ascending=False)[both], s=45, color=ORANGE, ec="white")
    ax[2].set_xscale("log")
    ax[2].set_yscale("log")
    ax[2].axhline(20.5, color=GRAY, lw=1, ls="--")
    ax[2].axvline(20.5, color=GRAY, lw=1, ls="--")
    ax[2].invert_xaxis()
    ax[2].invert_yaxis()
    ax[2].set(title="İlk 20'ye girenlerin sıraları", xlabel="PageRank sırası (sağ = yüksek)", ylabel="authority sırası (yukarı = yüksek)")
    ax[3].scatter(core.jaccard, core.simrank, s=14, alpha=.35, color=BLUE, lw=0)
    ax[3].set(title="SimRank ve Jaccard", xlabel="Jaccard", ylabel="SimRank (C = 0,8)")
    _style(ax[2])
    _style(ax[3])
    c.fig(f, "hits_simrank")


# ------------------------------------------------------------------ 10. Kopruler
def bridge_table(U):
    """Kopru -> kaldirilinca ayrilan kucuk tarafin kullanici sayisi (DFS alt agac boyutundan)."""
    sub, comp_size, parent = {}, {}, {}
    for comp in nx.connected_components(U):
        r = min(comp)
        order = list(nx.dfs_preorder_nodes(U, r))
        pred = nx.dfs_predecessors(U, r)
        parent.update(pred)
        for u in order:
            sub[u], comp_size[u] = 1, len(comp)
        for u in reversed(order):
            if u in pred:
                sub[pred[u]] += sub[u]
    out = {}
    for u, v in nx.bridges(U):
        ch = v if parent.get(v) == u else u
        out[frozenset((u, v))] = min(sub[ch], comp_size[ch] - sub[ch])
    return out


def lcc_curve(i, j, n, order, fr):
    out = []
    for f in fr:
        keep = order[int(round(f * len(order))):]
        m = sp.coo_matrix((np.ones(len(keep)), (i[keep], j[keep])), shape=(n, n))
        out.append(np.bincount(connected_components(m, directed=False)[1]).max() / n)
    return out


def _fisher(x, y, lab):
    a, b = int(x.sum()), int(y.sum())
    o, p = fisher_exact([[a, len(x) - a], [b, len(y) - b]])
    return {"karşılaştırma": lab, "oran_1": a / len(x), "n_1": len(x), "oran_2": b / len(y), "n_2": len(y),
            "odds": o, "fisher_p": p}


def sec_kopru(c):
    U, t = c.U, c.ties()
    B = bridge_table(U)
    art = set(nx.articulation_points(U))
    t["kucuk"] = [B.get(frozenset(x), 0) for x in zip(t.a, t.b)]
    t["tur"] = np.select([t.kucuk == 1, t.kucuk > 1], ["uç köprü", "iç köprü"], "köprü değil")
    weak, order = t.n == 1, ["uç köprü", "iç köprü", "köprü değil"]
    rows = []
    for k in order:
        s = t[t.tur == k]
        lo, hi = wilson_interval((s.n == 1).sum(), len(s))
        fl = s[s.fandom != "etiketsiz"]
        rows.append({"tür": k, "bağ": len(s), "pay": len(s) / len(t), "zayıf_bağ_oranı": (s.n == 1).mean(),
                     "alt": float(lo), "üst": float(hi), "farklı_fandom": (fl.fandom == "farklı").mean(),
                     "etiketli": len(fl), "negatif_yanıt": s.neg.sum() / s.n.sum()})
    R = pd.DataFrame(rows)
    c.save(R, "kopru_turleri")

    com = c.big_community()
    ka, kb = t.a.map(com), t.b.map(com)
    k = ka.notna() & kb.notna()
    ic = t[t.tur == "iç köprü"]
    c.save(pd.DataFrame([
        _fisher(ic.n == 1, t[t.tur == "köprü değil"].n == 1, "zayıf bağ oranı: iç köprü / köprü olmayan"),
        _fisher(weak[k & (ka != kb)], weak[k & (ka == kb)], "zayıf bağ oranı: topluluklar arası / topluluk içi"),
        _fisher(weak[t.fandom == "farklı"], weak[t.fandom == "aynı"], "zayıf bağ oranı: farklı grup / aynı grup"),
        _fisher(t[weak].ortak > 0, t[t.n >= 3].ortak > 0, "ortak komşusu olan bağ oranı: zayıf / güçlü")]), "granovetter_testleri")
    c.save(ic.nlargest(30, "kucuk")[["a", "b", "n", "pos", "neg", "neu", "kucuk", "fandom"]], "en_onemli_kopruler")
    c.save(measures([
        ("bağ", len(t)), ("köprü", len(B)), ("uç köprü", (t.tur == "uç köprü").sum()), ("iç köprü", len(ic)),
        ("10+ kişi ayıran iç köprü", (ic.kucuk >= 10).sum()), ("yerel köprü (ortak komşusuz bağ)", (t.ortak == 0).sum()),
        ("kesme düğümü (articulation point)", len(art))]), "kopru_ozet")

    d = c.read("centrality_results")
    d = d[d.graph == "Gdir"].set_index("user_id")
    bu = pd.DataFrame({"user_id": list(U)})
    bu["arasındalık"] = bu.user_id.map(d.betweenness_sayi)
    bu["kesme_düğümü"] = bu.user_id.isin(art)
    bu["komşu"] = bu.user_id.map(dict(U.degree()))
    bu["bağlandığı_topluluk"] = [len({com.get(v) for v in U[u]} - {None}) for u in U]
    bu["bağlandığı_grup"] = [len({c.group.get(v) for v in U[u]} - {None}) for u in U]
    w = c.rep.assign(neg=c.rep.sign == -1).groupby("user_id").neg.agg(yazdığı="size", negatif_oran="mean")
    bu = bu.join(w, on="user_id")
    c.save(bu.nlargest(20, "arasındalık"), "kopru_kullanicilar")

    # Bag cikarma deneyi: hangi baglar agi bir arada tutuyor?
    L = largest_cc(U)
    ix = {u: q for q, u in enumerate(L)}
    e = t[t.a.isin(ix)]
    i, j, n = e.a.map(ix).values, e.b.map(ix).values, e.n.values
    fr = np.linspace(0, .9, 19)
    rng = np.random.default_rng(SEED)
    cur = {"önce zayıf bağlar": [], "önce güçlü bağlar": [], "rastgele": []}
    for _ in range(20):
        z = rng.random(len(n))
        for name, o in zip(cur, (np.lexsort((z, n)), np.lexsort((z, -n)), np.argsort(z))):
            cur[name].append(lcc_curve(i, j, len(ix), o, fr))
    c.save(pd.DataFrame({"çıkarılan_pay": fr, **{q: np.mean(v, 0) for q, v in cur.items()},
                         "rastgele_ss": np.std(cur["rastgele"], 0)}), "bag_cikarma")

    f, ax = plt.subplots(1, 3, figsize=(15, 4), gridspec_kw=dict(wspace=.35))
    pbar(ax[0], ["uç köprü\n(tek kişi ayırır)", "iç köprü", "köprü değil"], R["bağ"].values, BLUE,
         lambda v: f"{v} (%{tr(100 * v / len(t), 0)})", pad=.4)
    ax[0].set_title("Bağ türleri")
    err(ax[1], np.arange(3), R["zayıf_bağ_oranı"], R["alt"], R["üst"], BLUE)
    ax[1].set_xticks(range(3), order)
    ax[1].set(title="Zayıf bağ (1 yanıt) oranı, %95 aralık", ylabel="%", xlim=(-.4, 2.6), ylim=(0, 100))
    for (q, v), col in zip(cur.items(), [BLUE, ORANGE, GRAY]):
        ax[2].plot(100 * fr, 100 * np.mean(v, 0), color=col, lw=2, label=q)
    ax[2].legend(frameon=False)
    ax[2].set(title="Bağlar çıkarılınca en büyük parça", xlabel="çıkarılan bağ (%)", ylabel="bağlı kalan kullanıcı (%)")
    _style(ax[2])
    c.fig(f, "kopru")

    pos = nx.spring_layout(L, seed=SEED, k=.03, iterations=40)
    f, ax = plt.subplots(figsize=(10, 8))
    nx.draw_networkx_edges(L, pos, ax=ax, edge_color="#d5d5d5", width=.5)
    nx.draw_networkx_nodes(L, pos, ax=ax, node_size=4, node_color=GRAY, linewidths=0)
    tb = ic[ic.a.isin(ix)].nlargest(25, "kucuk")
    nx.draw_networkx_edges(L, pos, ax=ax, edgelist=list(zip(tb.a, tb.b)), edge_color=ORANGE, width=2.5)
    tu = list(bu[bu.user_id.isin(ix)].nlargest(15, "arasındalık").user_id)
    nx.draw_networkx_nodes(L, pos, ax=ax, nodelist=tu, node_size=70, node_color=BLUE, edgecolors="white")
    ax.plot([], [], color=ORANGE, lw=2.5, label="en çok kullanıcı ayıran 25 iç köprü")
    ax.plot([], [], "o", color=BLUE, label="bu bileşende arasındalığı en yüksek 15 kullanıcı")
    ax.legend(frameon=False, loc="lower left")
    ax.axis("off")
    ax.set_title("Köprüler (Gdir, en büyük bileşen)")
    c.fig(f, "kopru_agi")


# ------------------------------------------------------------------ 11. Uclu kapanma
def sec_uclu(c):
    U, t = c.U, c.ties()
    sign = {frozenset((a, b)): int(np.sign(x)) for a, b, x in zip(t.a, t.b, t.net)}
    cl, deg = pd.Series(nx.clustering(U)), pd.Series(dict(U.degree()))
    tri = [(u, v, w) for u, v in U.edges for w in set(U[u]) & set(U[v]) if w > u and w > v]
    sides = lambda x: [frozenset(p) for p in combinations(x, 2)]
    c.save(measures([
        ("üçgen", len(tri)), ("üçlü (iki bağlı yol)", int((deg * (deg - 1) // 2).sum())), ("kapalı üçlü", 3 * len(tri)),
        ("global kümelenme (transitivity)", nx.transitivity(U)), ("ortalama yerel kümelenme (tüm kullanıcılar)", cl.mean()),
        ("ortalama yerel kümelenme (2+ komşulu)", cl[deg >= 2].mean()), ("yerel kümelenmesi 0 olan pay", (cl == 0).mean()),
        ("üçgende yer alan kullanıcı", len({x for a in tri for x in a}))]), "uclu_kapanma")
    bins = pd.cut(deg, [1, 2, 4, 9, 1e9], labels=["2", "3-4", "5-9", "10+"])
    bd = cl.groupby(bins, observed=False).agg(["mean", "size"]).rename_axis("komşu").reset_index()
    c.save(bd, "kumelenme_derece")

    # Zaman sirasi: yeni bag, o anda ortak komsusu olan iki kisiyi mi bagliyor?
    r = pd.DataFrame(dict(a=np.minimum(c.rep.user_id, c.rep.target_user_id), b=np.maximum(c.rep.user_id, c.rep.target_user_id),
                          ts=pd.to_datetime(c.rep.published_at, utc=True, format="mixed")))
    first = r.sort_values("ts", kind="stable").drop_duplicates(["a", "b"])
    N, both, closed = {}, 0, 0
    for a, b in zip(first.a, first.b):
        if a in N and b in N:
            both += 1
            closed += bool(N[a] & N[b])
        N.setdefault(a, set()).add(b)
        N.setdefault(b, set()).add(a)
    c.save(measures([("yeni bağ", len(first)), ("iki ucu da ağda bulunan yeni bağ", both), ("üçgen kapatan yeni bağ", closed),
                     ("kapatma oranı (iki ucu ağda olanlar)", closed / both)]), "uclu_zaman")

    # Yapisal denge: isaret = ciftin net duygu skorunun isareti
    names = ["+++", "++-", "+--", "---"]

    def census(s):
        o = dict.fromkeys(names, 0)
        for x in tri:
            q = [s[k] for k in sides(x)]
            if 0 not in q:
                o["+" * q.count(1) + "-" * q.count(-1)] += 1
        return o
    obs = census(sign)
    rng = np.random.default_rng(SEED)
    keys = list(dict.fromkeys(k for x in tri for k in sides(x)))
    val = np.array([sign[k] for k in keys])
    nul = pd.DataFrame([census(dict(zip(keys, rng.permutation(val)))) for _ in range(1000)])
    b = pd.DataFrame({"üçgen": names, "dengeli": ["evet", "hayır", "evet", "hayır"], "gözlenen": [obs[k] for k in names],
                      "beklenen": nul.mean().values, "alt": nul.quantile(.025).values, "üst": nul.quantile(.975).values})
    c.save(b, "yapisal_denge")
    bal = nul["+++"] + nul["+--"]
    o = obs["+++"] + obs["+--"]
    c.save(measures([("dengeli üçgen", o), ("işaretli üçgen", sum(obs.values())), ("beklenen dengeli", bal.mean()),
                     ("beklenen alt", bal.quantile(.025)), ("beklenen üst", bal.quantile(.975)),
                     ("tek yönlü permütasyon p", ((bal >= o).sum() + 1) / 1001)]), "yapisal_denge_test")

    f, ax = plt.subplots(1, 3, figsize=(15, 3.9), gridspec_kw=dict(wspace=.3))
    g = ax[0].bar(bd["komşu"].astype(str), bd["mean"], color=BLUE, width=.6)
    ax[0].bar_label(g, [f"{tr(m, 3)}\nn={k}" for m, k in zip(bd["mean"], bd["size"])], padding=2, color=INK)
    ax[0].margins(y=.25)
    ax[0].set(title="Yerel kümelenme katsayısı", xlabel="komşu sayısı", ylabel="ortalama")
    x = np.arange(4)
    ax[1].bar(x, b["gözlenen"], color=BLUE, width=.6, label="gözlenen")
    ax[1].errorbar(x, b["beklenen"], [b["beklenen"] - b["alt"], b["üst"] - b["beklenen"]], fmt="o", color=INK,
                   label="işaretler karıştırılınca (%95)")
    ax[1].set_xticks(x, ["+ + +\ndengeli", "+ + −\ndengesiz", "+ − −\ndengeli", "− − −\ndengesiz"])
    ax[1].legend(frameon=False, loc="upper left")
    ax[1].margins(y=.3)
    ax[1].set(title="Üçgenlerin işaretleri", ylabel="üçgen")
    _style(ax[0])
    _style(ax[1])
    core = largest_cc(nx.Graph([tuple(k) for k in keys]))
    pos = nx.kamada_kawai_layout(core)
    for s, col, lab in ((1, BLUE, "net pozitif"), (-1, RED, "net negatif")):
        nx.draw_networkx_edges(core, pos, ax=ax[2], edgelist=[q for q in core.edges if sign[frozenset(q)] == s],
                               edge_color=col, width=1, alpha=.7)
        ax[2].plot([], [], color=col, label=lab)
    nx.draw_networkx_nodes(core, pos, ax=ax[2], node_size=28, node_color=INK2, edgecolors="white")
    ax[2].axis("off")
    ax[2].set_title(f"En büyük üçgen kümesi ({len(core)} kullanıcı)")
    ax[2].legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0, -.12), ncol=2)
    c.fig(f, "uclu_kapanma")


# ------------------------------------------------------------------ 12. Louvain - Leiden
def sec_leiden(c):
    import igraph as ig
    import leidenalg as la
    import community_analysis as ca
    Uall = nc._undirected_sum(c.graphs["Gpos"])
    scopes = {"tüm Gpos": Uall, "en büyük bileşen": ca.largest_component(Uall)}
    seeds, rows, parts = [SEED, *range(19)], [], {}
    for scope, U in scopes.items():
        nodes = list(U)
        ix = {u: i for i, u in enumerate(nodes)}
        g = ig.Graph(len(nodes), [(ix[a], ix[b]) for a, b in U.edges])
        w = [x["weight"] for *_, x in U.edges(data=True)]
        for m in ("Louvain", "Leiden"):
            if m == "Louvain":
                P = [np.array(ca._labels(ca.louvain(U, seed=s), nodes)) for s in seeds]
            else:
                P = [np.array(la.find_partition(g, la.ModularityVertexPartition, weights=w, n_iterations=-1, seed=s).membership) for s in seeds]
            parts[scope, m] = P
            Q = [g.modularity(p.tolist(), weights=w) for p in P]
            disc = [sum(not g.induced_subgraph(np.flatnonzero(p == k).tolist()).is_connected() for k in np.unique(p)) for p in P]
            pr = list(combinations(P, 2))
            rows.append({"kapsam": scope, "yöntem": m, "topluluk": np.mean([len(set(p)) for p in P]),
                         "topluluk_10artı": np.mean([(np.bincount(p) >= 10).sum() for p in P]),
                         "Q_ort": np.mean(Q), "Q_min": min(Q), "Q_maks": max(Q), "kopuk_topluluk": np.mean(disc),
                         "tohumlar_arası_NMI": np.mean([normalized_mutual_info_score(a, b) for a, b in pr]),
                         "tohumlar_arası_ARI": np.mean([adjusted_rand_score(a, b) for a, b in pr])})
    R = pd.DataFrame(rows)
    c.save(R, "louvain_leiden")
    c.save(pd.DataFrame([{"kapsam": s, "NMI": np.mean([normalized_mutual_info_score(a, b) for a, b in z]),
                          "ARI": np.mean([adjusted_rand_score(a, b) for a, b in z])}
                         for s in scopes for z in [list(zip(parts[s, "Louvain"], parts[s, "Leiden"]))]]), "louvain_leiden_benzerlik")
    s = "en büyük bileşen"
    z = R[R.kapsam == s]
    f, ax = plt.subplots(1, 3, figsize=(14, 3.6), gridspec_kw=dict(wspace=.35))
    for a, col, title, nd in ((ax[0], "Q_ort", "Modülerlik Q (20 tohum ort.)", 4), (ax[1], "tohumlar_arası_ARI", "Tohumlar arası kararlılık (ARI)", 3)):
        pbar(a, z["yöntem"], z[col].values, [BLUE, ORANGE], lambda v: tr(v, nd))
        a.set_title(title)
    for m, col in (("Louvain", BLUE), ("Leiden", ORANGE)):
        sz = np.sort(np.bincount(parts[s, m][0]))[::-1]
        ax[2].plot(range(1, len(sz) + 1), sz, "o-", color=col, lw=2, ms=5, label=m)
    ax[2].legend(frameon=False)
    ax[2].set(title="Topluluk büyüklükleri (tohum 42)", xlabel="sıra", ylabel="kullanıcı")
    _style(ax[2])
    f.suptitle("Gpos, en büyük bileşen", x=.125, ha="left", y=1.03, color=INK2)
    c.fig(f, "louvain_leiden")


# ------------------------------------------------------------------ 15. Topluluk ici / arasi
def sec_kutup(c):
    out = {}
    for lab, mp in (("Fandom grubu", c.group), ("Louvain topluluğu", c.big_community())):
        a, b = c.rep.user_id.map(mp), c.rep.target_user_id.map(mp)
        k = a.notna() & b.notna()
        for nm, sel in (("içi", k & (a == b)), ("arası", k & (a != b))):
            s = c.rep.sign[sel]
            out[f"{lab} {nm}"] = {"negatif": (s == -1).sum(), "nötr": (s == 0).sum(), "pozitif": (s == 1).sum()}
    T = pd.DataFrame(out).T
    n = T.sum(axis=1)
    R = T.assign(n=n, negatif_oran=T.negatif / n, pozitif_oran=T.pozitif / n)
    R["neg_alt"], R["neg_üst"] = wilson_interval(T.negatif, n)
    c.save(R.rename_axis("ilişki").reset_index(), "ici_arasi")
    f, ax = plt.subplots(figsize=(9.5, 3.4))
    stacked(ax, T.div(n, axis=0), n)
    ax.set_title("Grup ve topluluk içi / arası yanıtların duygusu", pad=26)
    c.fig(f, "ici_arasi")


SECTIONS = {"veri": sec_veri, "bag": sec_bag, "yol": sec_yol, "merkez": sec_merkez, "benzer": sec_benzer,
            "link": sec_link, "kopru": sec_kopru, "uclu": sec_uclu, "leiden": sec_leiden, "kutup": sec_kutup}


def _job(name, data, out):
    t0 = time.time()
    SECTIONS[name](Ctx(data, out))
    return time.time() - t0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default=str(ROOT / "data" / "sentiment_results.csv"))
    p.add_argument("--out", default=str(ROOT / "outputs"))
    p.add_argument("--sections", nargs="+", choices=SECTIONS, default=list(SECTIONS))
    p.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    a = p.parse_args()
    bad = False
    with ProcessPoolExecutor(a.workers) as ex:
        futures = {s: ex.submit(_job, s, a.data, a.out) for s in a.sections}
        for s, fu in futures.items():
            try:
                print(f"tamam: {s} ({fu.result():.1f} sn)")
            except Exception as e:
                bad = True
                print(f"HATA: {s}: {type(e).__name__}: {e}")
    sys.exit(bad)
