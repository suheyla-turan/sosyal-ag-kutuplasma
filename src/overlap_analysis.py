"""Ortusen (kesisen) topluluklar.

Louvain her kullaniciyi tek bir topluluga koyar. Bu modul ortusmeyi uc yoldan inceler:

1. CPM (Clique Percolation, k-klik suzulmesi): dersteki klasik ortusen topluluk
   yontemi. Komsu k-klikleri (k-1 dugum paylasan) birlestirir; bir dugum birden
   fazla toplulukta olabilir.
2. Louvain'den turetilen ortusme: kullanicinin butun yanit baglarinin (Gdir)
   buyuk topluluklara dagilimi. Bag agirliginin en az esik kadari (varsayilan %25)
   bir topluluga gidiyorsa kullanici o toplulugun da uyesi sayilir. Katilim
   katsayisi P = 1 - sum(pay^2) ayni dagilimin tek sayilik ozetidir.
3. Icerik ortusmesi: kullanicinin kendi yorumlarinda birden fazla fandom grubunu
   anmasi. Ag ortusmesiyle (2) ayni kisiler mi diye test edilir.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.stats import fisher_exact, mannwhitneyu

import network_construction as nc
import community_analysis as ca
from intercommunity import wilson_interval

INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
BLUE, ORANGE, GREEN, GRAY = "#257de0", "#f47230", "#00b894", "#b4b4b4"
TYPE_COLORS = {"fandom": "#257de0", "fandomlar arası": "#00b894", "genel": "#f2a600"}
REL_COLORS = {"çatışma": ORANGE, "ittifak": BLUE, "ittifak+çatışma": "#6a4ce2", "belirsiz": GRAY}


def _style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#c2c2c2"); ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(colors=INK2)


# ---------------------------------------------------------------- 1. CPM
def cpm(U, k=3):
    """k-klik topluluklari, deterministik sirada (buyukten kucuge)."""
    cs = [frozenset(c) for c in nx.community.k_clique_communities(U, k)]
    return sorted(cs, key=lambda c: (-len(c), min(c)))


def cpm_summary(graphs, ks=(3, 4)):
    """Her ag ve k icin: ucgen sayisi, CPM topluluk sayisi, kapsanan ve ortusen dugum."""
    rows, covers = [], {}
    for name, G in graphs.items():
        U = nc._undirected_sum(G)
        tri = sum(nx.triangles(U).values()) // 3
        for k in ks:
            cs = cpm(U, k)
            cnt = pd.Series([n for c in cs for n in c]).value_counts() if cs else pd.Series(dtype=int)
            sizes = sorted((len(c) for c in cs), reverse=True)
            rows.append({"ag": name, "k": k, "dugum": U.number_of_nodes(), "ucgen": tri,
                         "ortalama_kumelenme": nx.average_clustering(U),
                         "cpm_topluluk": len(cs), "kapsanan_dugum": len(cnt),
                         "kapsama_orani": len(cnt) / U.number_of_nodes(),
                         "ortusen_dugum": int((cnt > 1).sum()),
                         "en_buyuk_topluluk": sizes[0] if sizes else 0,
                         "medyan_boyut": float(np.median(sizes)) if sizes else 0})
            covers[(name, k)] = cs
    return pd.DataFrame(rows), covers


def cpm_vs_louvain(cs, membership):
    """CPM topluluklarinin Louvain'e gore safligi: her CPM toplulugunun Louvain
    uyesi olan dugumlerinin en kalabalik Louvain toplulugundaki payi."""
    rows = []
    for i, c in enumerate(cs):
        lv = membership.reindex(list(c)).dropna()
        rows.append({"cpm_id": i, "boyut": len(c), "louvain_uyesi": len(lv),
                     "louvain_topluluk_sayisi": lv.nunique(),
                     "saflik": lv.value_counts(normalize=True).iloc[0] if len(lv) else np.nan})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. Louvain'den ortusme
def tie_shares(G, membership):
    """Her kullanici icin: yanit bag agirliginin (yonsuz, Gdir agirligi = |skor| toplami) buyuk
    topluluklara dagilimi. Uzun tablo: user_id, community, w, share, n_nbrs
    (o topluluktaki farkli komsu sayisi)."""
    U = nc._undirected_sum(G)
    rows = []
    for n in U:
        w, k = {}, {}
        for v, d in U[n].items():
            c = membership.get(v)
            if c is not None:
                w[c] = w.get(c, 0) + d["weight"]
                k[c] = k.get(c, 0) + 1
        s = sum(w.values())
        for c, x in w.items():
            rows.append((n, int(c), x, x / s, k[c]))
    sh = pd.DataFrame(rows, columns=["user_id", "community", "w", "share", "n_nbrs"])
    return sh.sort_values(["user_id", "share", "community"], ascending=[True, False, True]).reset_index(drop=True)


def user_overlap_table(sh, membership, threshold=0.25):
    """Kullanici basina ozet: kendi Louvain toplulugu, temas ettigi buyuk topluluk
    sayisi, katilim katsayisi P, esigi gecen topluluklar ve ortusen mi."""
    g = sh.groupby("user_id")
    t = pd.DataFrame({
        "own_community": g.size().index.map(membership),
        "n_touch": g.community.nunique(),
        "w_big": g.w.sum(),
        "n_nbrs": g.n_nbrs.sum(),
        "participation": g.share.apply(lambda s: 1 - (s ** 2).sum()),
        "top_share": g.share.max(),
    })
    sel = sh[sh.share >= threshold]
    t["communities"] = sel.groupby("user_id").community.apply(lambda c: "|".join(map(str, sorted(c))))
    t["n_communities"] = sel.groupby("user_id").community.nunique()
    t["n_communities"] = t.n_communities.fillna(0).astype(int)
    t["overlapping"] = t.n_communities >= 2
    # Karsilastirmalar icin: ortusebilmek icin buyuk topluluklarda en az 2 farkli
    # komsu gerekir. Tek komsulu kullanicilar karsilastirma grubuna alinirsa fark
    # kismen tanim geregi cikar. (Agirliga degil komsu sayisina bakilir; agirlik |skor|.)
    t["eligible"] = t.n_nbrs >= 2
    t["role"] = np.select([t.overlapping & t.own_community.notna(), t.overlapping],
                          ["örtüşen üye", "dış köprü"], "tek topluluk")
    t.index.name = "user_id"
    return t.reset_index()


def threshold_sensitivity(sh, membership, thresholds=(0.2, 0.25, 1 / 3, 0.4)):
    rows = []
    for th in thresholds:
        t = user_overlap_table(sh, membership, th)
        o = t[t.overlapping]
        rows.append({"esik": round(th, 3), "ortusen_kullanici": len(o),
                     "ortusen_uye": int((o.role == "örtüşen üye").sum()),
                     "dis_kopru": int((o.role == "dış köprü").sum())})
    return pd.DataFrame(rows)


def overlapping_cover(users, membership):
    """Ortusen topluluk ortusu: her topluluk = Louvain cekirdek uyeleri + esigi gecen
    ortusen kullanicilar. Uzun tablo: user_id, community, role (cekirdek / ortusen)."""
    core = pd.DataFrame({"user_id": membership.index, "community": membership.values.astype(int), "role": "çekirdek"})
    o = users[users.overlapping][["user_id", "communities"]].copy()
    o = o.assign(community=o.communities.str.split("|")).explode("community")
    o["community"] = o.community.astype(int)
    o = o[["user_id", "community"]].merge(core[["user_id", "community"]], how="left", indicator=True)
    o = o[o._merge == "left_only"].drop(columns="_merge").assign(role="örtüşen")
    return pd.concat([core, o], ignore_index=True)


def cover_summary(cover, labels):
    s = cover.groupby(["community", "role"]).size().unstack(fill_value=0)
    s = s.reindex(columns=["çekirdek", "örtüşen"], fill_value=0)
    s["toplam"] = s.sum(axis=1)
    s["ortusen_payi"] = s["örtüşen"] / s.toplam
    s = s.join(labels.set_index("community")[["fandom", "type"]])
    return s.sort_values("örtüşen", ascending=False).reset_index()


def overlap_pairs(users, labels, louv_rates=None):
    """Ortusen kullanicilarin baglandigi topluluk ciftleri ve kac kullanicinin
    paylasildigi. louv_rates verilirse iki yondeki iliski (6. uye) eklenir."""
    pairs = {}
    for cs in users[users.overlapping].communities:
        c = sorted(map(int, cs.split("|")))
        for i in range(len(c)):
            for j in range(i + 1, len(c)):
                pairs[(c[i], c[j])] = pairs.get((c[i], c[j]), 0) + 1
    p = pd.DataFrame([(a, b, n) for (a, b), n in pairs.items()], columns=["A", "B", "ortak_kullanici"])
    fl = labels.set_index("community").fandom
    p["A_fandom"], p["B_fandom"] = p.A.map(fl), p.B.map(fl)
    p["ayni_fandom_etiketi"] = p.A_fandom == p.B_fandom
    if louv_rates is not None:
        rel = louv_rates.set_index(["src", "dst"])
        for col, (x, y) in {"A→B": ("A", "B"), "B→A": ("B", "A")}.items():
            p[f"{col} n"] = [rel.n.get((a, b), 0) for a, b in zip(p[x], p[y])]
            p[f"{col} ilişki"] = [rel.relation.get((a, b), "yanıt yok") for a, b in zip(p[x], p[y])]
    return p.sort_values(["ortak_kullanici", "A"], ascending=[False, True]).reset_index(drop=True)


# ---------------------------------------------------------------- Kopru kullanicilarin ozellikleri
def reply_sentiment_by_side(replies, users, membership):
    """Ortusen UYELERIN yazdigi yanitlar: kendi topluluguna mi, diger ortusen
    topluluguna mi? Iki taraf icin havuzlanmis negatif / pozitif oran + Wilson."""
    o = users[users.role == "örtüşen üye"].set_index("user_id")
    r = replies[replies.user_id.isin(o.index)].copy()
    r["dst_comm"] = r.target_user_id.map(membership)
    r = r.dropna(subset=["dst_comm"])
    own = r.user_id.map(o.own_community)
    others = r.user_id.map(o.communities).str.split("|")
    is_other = [str(int(d)) in cs and d != w for d, cs, w in zip(r.dst_comm, others, own)]
    r["taraf"] = np.select([r.dst_comm == own, is_other], ["kendi topluluğu", "diğer örtüşen topluluk"], "başka")
    rows = []
    for side, g in r.groupby("taraf"):
        n, k_neg, k_pos = len(g), int((g.sentiment == "negative").sum()), int((g.sentiment == "positive").sum())
        (nlo,), (nhi,) = wilson_interval([k_neg], [n])
        (plo,), (phi,) = wilson_interval([k_pos], [n])
        rows.append({"taraf": side, "yanit": n, "kullanici": g.user_id.nunique(),
                     "negatif_oran": k_neg / n, "neg_wilson_lo": nlo, "neg_wilson_hi": nhi,
                     "pozitif_oran": k_pos / n, "pos_wilson_lo": plo, "pos_wilson_hi": phi})
    order = {"kendi topluluğu": 0, "diğer örtüşen topluluk": 1, "başka": 2}
    return pd.DataFrame(rows).sort_values("taraf", key=lambda s: s.map(order)).reset_index(drop=True)


def interaction_sentiment(replies, users):
    """Ortusen ve tek-topluluk kullanicilarinin TUM yanit etkilesimleri (yazdigi +
    aldigi): negatif / pozitif oran ve Wilson araligi. Yalnizca en az 2 buyuk-topluluk
    bagi olan kullanicilar (eligible)."""
    users = users[users.eligible]
    rows = []
    for grp, ids in [("örtüşen", set(users.user_id[users.overlapping])),
                     ("tek topluluk", set(users.user_id[~users.overlapping]))]:
        g = replies[replies.user_id.isin(ids) | replies.target_user_id.isin(ids)]
        n, kn, kp = len(g), int((g.sentiment == "negative").sum()), int((g.sentiment == "positive").sum())
        (nlo,), (nhi,) = wilson_interval([kn], [n])
        (plo,), (phi,) = wilson_interval([kp], [n])
        rows.append({"grup": grp, "kullanici": len(ids), "yanit": n, "negatif_oran": kn / n,
                     "neg_wilson_lo": nlo, "neg_wilson_hi": nhi, "pozitif_oran": kp / n,
                     "pos_wilson_lo": plo, "pos_wilson_hi": phi})
    return pd.DataFrame(rows)


def centrality_comparison(users, centrality, graph="Gdir",
                          cols=("betweenness", "pagerank", "in_degree", "out_degree")):
    """Ortusen ve tek-topluluk kullanicilarinin merkeziyet degerleri: medyanlar,
    ortusenlerin ust %10'luk dilimde olma orani ve Mann-Whitney U testi.
    Not: medyan betweenness cogu kullanicida 0 oldugu icin 'ust %10' daha bilgilendiricidir."""
    c = centrality[centrality.graph == graph].set_index("user_id")
    d = users[users.eligible].set_index("user_id").join(c[list(cols)], how="inner")
    rows = []
    for col in cols:
        a, b = d.loc[d.overlapping, col], d.loc[~d.overlapping, col]
        q90 = c[col].quantile(0.9)
        rows.append({"olcu": col, "ortusen_medyan": a.median(), "tek_medyan": b.median(),
                     "ortusen_ortalama": a.mean(), "tek_ortalama": b.mean(),
                     "ortusen_ust10": (a > q90).mean(), "tek_ust10": (b > q90).mean(),
                     "mannwhitney_p": mannwhitneyu(a, b, alternative="greater").pvalue})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 3. Icerik ortusmesi
def user_fandom_counts(comments):
    """Kullanicinin kendi yorumlarinda andigi farkli fandom grubu sayisi."""
    k = comments[["user_id", "matched_keywords"]].dropna()
    k = k.assign(kw=k.matched_keywords.str.split("|")).explode("kw")
    k["group"] = k.kw.str.strip().str.upper().map(ca.KEYWORD_TO_GROUP)
    return k.dropna(subset=["group"]).groupby("user_id").group.nunique().rename("n_fandom")


def content_vs_network(users, fandom_counts):
    """Ag ortusmesi ile icerik ortusmesi (2+ fandom anma) ayni kullanicilar mi?
    Yalnizca en az bir grup anan kullanicilar uzerinden 2x2 tablo + Fisher testi."""
    d = users[users.eligible].set_index("user_id").join(fandom_counts, how="inner")
    d["cok_fandom"] = d.n_fandom >= 2
    tab = pd.crosstab(d.overlapping, d.cok_fandom).reindex(index=[True, False], columns=[True, False], fill_value=0)
    odds, p = fisher_exact(tab.values)  # iki yonlu
    rows = []
    for grp, flag in [("örtüşen", True), ("tek topluluk", False)]:
        g = d[d.overlapping == flag]
        k, n = int(g.cok_fandom.sum()), len(g)
        (lo,), (hi,) = wilson_interval([k], [n])
        rows.append({"grup": grp, "kullanici": n, "cok_fandomlu": k, "oran": k / n, "wilson_lo": lo, "wilson_hi": hi})
    res = pd.DataFrame(rows)
    res["odds_ratio"], res["fisher_p"] = odds, p
    tab.index = ["örtüşen", "tek topluluk"]; tab.columns = ["2+ fandom anıyor", "tek fandom anıyor"]
    return res, tab


# ---------------------------------------------------------------- Gorseller
def plot_coverage(cpm_tab, n_louvain_users, path=None):
    """Louvain ve CPM'in kullanicilarin ne kadarini bir topluluga koyabildigi."""
    d = cpm_tab.copy()
    lbl = [f"CPM k={k}, {a}" for a, k in zip(d.ag, d.k)]
    vals = list(d.kapsama_orani)
    ov = list(d.ortusen_dugum)
    lbl = ["Louvain, Gpos"] + lbl
    vals = [1.0] + vals
    ov = [0] + ov
    fig, ax = plt.subplots(figsize=(8.6, 0.48 * len(lbl) + 1.4))
    y = np.arange(len(lbl))[::-1]
    ax.barh(y, vals, color=[GRAY] + [BLUE] * (len(lbl) - 1), height=0.55)
    for yi, v, o in zip(y, vals, ov):
        txt = f"%{100*v:.1f}" + (f"  ({o} örtüşen)" if o else "")
        ax.text(v + 0.01, yi, txt, va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(lbl, fontsize=9)
    ax.set_xlim(0, 1.18); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["%0", "%25", "%50", "%75", "%100"])
    ax.grid(axis="x", color=GRID); ax.set_axisbelow(True); _style(ax)
    ax.set_xlabel("Bir topluluğa atanan düğümlerin oranı", color=INK2)
    ax.set_title("CPM kullanıcıların çoğunu hiçbir topluluğa koyamıyor: ağda üçgen neredeyse yok",
                 loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig


def _component_layout(H, gap=1.1):
    """Her bilesen ayri Kamada-Kawai ile yerlestirilir (bilesen buyudukce genisler),
    sonra bilesenler buyukten kucuge satirlara dizilir. Tek spring layout bagli
    olmayan parcalari ust uste yigar."""
    comps = sorted(nx.connected_components(H), key=lambda c: (-len(c), min(c)))
    pos, x0, y0, row_h, row_w = {}, 0.0, 0.0, 0.0, 6.0
    for c in comps:
        sub = H.subgraph(sorted(c))
        p = nx.kamada_kawai_layout(sub, weight=None) if len(c) > 2 else {n: np.array([i, 0.0]) for i, n in enumerate(sorted(c))}
        xy = np.array([p[n] for n in sub])
        xy = xy - xy.min(0)
        size = 0.9 * np.sqrt(len(c))
        xy = xy / max(np.ptp(xy, axis=0).max(), 1e-9) * size
        w, h = np.ptp(xy[:, 0]), np.ptp(xy[:, 1])
        if x0 > 0 and x0 + w > row_w:
            x0, y0, row_h = 0.0, y0 - row_h - gap, 0.0
        for n, v in zip(sub, xy):
            pos[n] = np.array([x0 + v[0], y0 - v[1]])
        x0 += w + gap
        row_h = max(row_h, h)
    return pos


def plot_overlap_network(pairs, labels, min_shared=3, path=None, seed=7):
    """Dugum: buyuk Louvain toplulugu (renk: tur, boyut: uye sayisi). Kenar: iki
    toplulugu paylasan ortusen kullanici sayisi (kalinlik) ve 6. uyenin iliski
    turu (renk; iki yonden biri catisma ise catisma)."""
    p = pairs[pairs.ortak_kullanici >= min_shared].copy()
    lab = labels.set_index("community")
    H = nx.Graph()
    for _, r in p.iterrows():
        rels = f"{r.get('A→B ilişki', '')} {r.get('B→A ilişki', '')}"
        rel = "çatışma" if "çatışma" in rels else ("ittifak" if "ittifak" in rels else "belirsiz")
        H.add_edge(r.A, r.B, w=r.ortak_kullanici, rel=rel)
    pos = _component_layout(H)
    xy = np.array(list(pos.values()))
    span = np.ptp(xy, axis=0) + 1e-9
    fig, ax = plt.subplots(figsize=(13, max(5.5, 13 * span[1] / span[0] + 1.5)))
    wmax = p.ortak_kullanici.max()
    for rel in ["belirsiz", "ittifak", "çatışma"]:
        es = [(u, v) for u, v, a in H.edges(data=True) if a["rel"] == rel]
        if es:
            nx.draw_networkx_edges(H, pos, edgelist=es, width=[1 + 7 * H[u][v]["w"] / wmax for u, v in es],
                                   edge_color=REL_COLORS[rel], alpha=0.85, ax=ax)
    for u, v, a in H.edges(data=True):
        if a["w"] >= 5:
            x, y = (pos[u] + pos[v]) / 2
            ax.text(x, y, str(a["w"]), fontsize=8, color=INK, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    sizes = [150 + 1600 * (lab["size"][n] / lab["size"].max()) for n in H.nodes]
    nx.draw_networkx_nodes(H, pos, node_size=sizes, node_color=[TYPE_COLORS.get(lab.type[n], GRAY) for n in H.nodes],
                           edgecolors="white", linewidths=2, ax=ax)
    for n, (x, y) in pos.items():
        ax.text(x, y - 0.13 - 0.12 * np.sqrt(lab["size"][n] / lab["size"].max()), f"{n}: {lab.fandom[n]}",
                fontsize=8, color=INK, ha="center", va="top",
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    present = {a["rel"] for _, _, a in H.edges(data=True)}
    handles = [Line2D([0], [0], color=REL_COLORS[k], lw=3, label=f"kenar: {k} (6. üye sınıflandırması)")
               for k in ["çatışma", "ittifak", "belirsiz"] if k in present]
    handles += [Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=10, label=f"topluluk: {k}")
                for k, c in TYPE_COLORS.items()]
    ax.legend(handles=handles, loc="lower right", fontsize=8, frameon=False)
    ax.margins(0.08)
    ax.set_title(f"Örtüşen kullanıcıların bağladığı topluluklar (kenar kalınlığı: ortak kullanıcı, ≥{min_shared})",
                 loc="left", color=INK, fontsize=11)
    ax.axis("off")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig


def plot_bridge_profile(inter, side, content, cent, path=None):
    """Dort panel: etkilesim duygusu, ortusen uyelerin iki tarafa yazdiklari,
    cok fandom anma orani, betweenness ust %10 orani."""
    fig, axes = plt.subplots(1, 4, figsize=(16, 3.6))

    def dots(ax, names, v, lo, hi, color, ttl, ns, base=None, xlim=(0, 1)):
        y = np.arange(len(names))[::-1]
        ax.hlines(y, lo, hi, color=GRAY, lw=2)
        ax.scatter(v, y, s=60, color=color, zorder=3, edgecolor="white", linewidth=1.5)
        for yi, vi, n in zip(y, v, ns):
            ax.text(vi, yi + 0.22, f"%{100*vi:.0f}  (n={n})", fontsize=8, color=INK, ha="center")
        if base is not None:
            ax.axvline(base, color=INK2, ls="--", lw=1)
        ax.set_yticks(y); ax.set_yticklabels(names, fontsize=8.5); ax.set_ylim(-0.6, len(names) - 0.3)
        ax.set_xlim(*xlim); ax.grid(axis="x", color=GRID); ax.set_axisbelow(True); _style(ax)
        ax.set_title(ttl, loc="left", color=INK, fontsize=9.5)

    dots(axes[0], list(inter.grup), inter.negatif_oran, inter.neg_wilson_lo, inter.neg_wilson_hi, ORANGE,
         "Etkileşimlerinin negatif oranı", inter.yanit)
    s = side[side.taraf != "başka"]
    dots(axes[1], list(s.taraf), s.negatif_oran, s.neg_wilson_lo, s.neg_wilson_hi, ORANGE,
         "Örtüşen üyelerin yazdığı yanıtlar:\nnegatif oran", s.yanit)
    dots(axes[2], list(content.grup), content.oran, content.wilson_lo, content.wilson_hi, GREEN,
         "Yorumlarında 2+ fandom anma oranı", content.kullanici, xlim=(0, 0.6))
    b = cent[cent.olcu == "betweenness"].iloc[0]
    axes[3].barh([1, 0], [b.ortusen_ust10, b.tek_ust10], color=[BLUE, GRAY], height=0.5)
    for yi, v in zip([1, 0], [b.ortusen_ust10, b.tek_ust10]):
        axes[3].text(v + 0.01, yi, f"%{100*v:.0f}", va="center", fontsize=8.5, color=INK)
    axes[3].set_yticks([1, 0]); axes[3].set_yticklabels(["örtüşen", "tek topluluk"], fontsize=8.5)
    axes[3].set_xlim(0, 1); axes[3].grid(axis="x", color=GRID); axes[3].set_axisbelow(True); _style(axes[3])
    axes[3].set_title("Betweenness'ta ağın en üst %10'unda\nolanların oranı", loc="left", color=INK, fontsize=9.5)
    for ax in axes[:3]:
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"%{100*v:.0f}"))
    axes[3].xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"%{100*v:.0f}"))
    fig.suptitle("Örtüşen (köprü) kullanıcılar kimler? (gri çizgi: %95 Wilson aralığı)", x=0.01, ha="left",
                 color=INK, fontsize=11)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig


# ---------------------------------------------------------------- Boru hatti
def run(data_path, tables_dir, figures_dir=None, threshold=0.25, log=print):
    """main.py icin. 'ag', 'merkeziyet', 'topluluk' ve 'toplulukarasi' ciktilarina ihtiyac duyar."""
    import intercommunity as ic
    T = Path(tables_dir)
    replies = ic.load_replies(data_path)
    edges = nc.build_edge_list(nc.load_replies(data_path))
    graphs = nc.build_graphs(edges)
    df = pd.read_csv(data_path, encoding="utf-8-sig")
    m = pd.read_csv(T / "community_membership.csv", encoding="utf-8-sig")
    labels = pd.read_csv(T / "community_fandom_labels.csv", encoding="utf-8-sig")
    louv = pd.read_csv(T / "intercommunity_louvain_rates.csv", encoding="utf-8-sig")
    cent = pd.read_csv(T / "centrality_results.csv", encoding="utf-8-sig")
    allm = m.set_index("user_id").community
    big = allm[allm.isin(labels.community)]

    tab, covers = cpm_summary({k: graphs[k] for k in ("Gdir", "Gpos", "Gneg")})
    tab.to_csv(T / "overlap_cpm_summary.csv", index=False, encoding="utf-8-sig")
    cvl = cpm_vs_louvain(covers[("Gdir", 3)], allm)
    cvl.to_csv(T / "overlap_cpm_vs_louvain.csv", index=False, encoding="utf-8-sig")

    sh = tie_shares(graphs["Gdir"], big)
    users = user_overlap_table(sh, big, threshold)
    users.to_csv(T / "overlap_users.csv", index=False, encoding="utf-8-sig")
    threshold_sensitivity(sh, big).to_csv(T / "overlap_threshold_sensitivity.csv", index=False, encoding="utf-8-sig")
    cover = overlapping_cover(users, big)
    cover.to_csv(T / "overlap_cover_membership.csv", index=False, encoding="utf-8-sig")
    cover_summary(cover, labels).to_csv(T / "overlap_cover_summary.csv", index=False, encoding="utf-8-sig")
    pairs = overlap_pairs(users, labels, louv)
    pairs.to_csv(T / "overlap_pairs.csv", index=False, encoding="utf-8-sig")

    inter = interaction_sentiment(replies, users)
    side = reply_sentiment_by_side(replies, users, big)
    cc = centrality_comparison(users, cent)
    content, ctab = content_vs_network(users, user_fandom_counts(df))
    inter.to_csv(T / "overlap_interaction_sentiment.csv", index=False, encoding="utf-8-sig")
    side.to_csv(T / "overlap_reply_side_sentiment.csv", index=False, encoding="utf-8-sig")
    cc.to_csv(T / "overlap_centrality_comparison.csv", index=False, encoding="utf-8-sig")
    content.to_csv(T / "overlap_content_vs_network.csv", index=False, encoding="utf-8-sig")

    if figures_dir:
        F = Path(figures_dir)
        plot_coverage(tab[tab.k == 3], len(big), F / "ortusme_cpm_kapsama.png")
        plot_overlap_network(pairs, labels, path=F / "ortusme_topluluk_ag.png")
        plot_bridge_profile(inter, side, content, cc, F / "ortusme_kopru_profili.png")
        plt.close("all")
    o = users[users.overlapping]
    log(f"    CPM k=3 Gdir kapsama %{100*tab.query('ag==\"Gdir\" and k==3').kapsama_orani.iloc[0]:.1f} | "
        f"ortusen kullanici: {len(o)} ({int((o.role == 'örtüşen üye').sum())} uye, {int((o.role == 'dış köprü').sum())} dis kopru)")
    return {"cpm": tab, "users": users, "pairs": pairs, "inter": inter, "side": side, "centrality": cc, "content": content}
