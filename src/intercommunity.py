"""Topluluklar arasi etkilesim (6. uye).

- Topluluklar arasi YONLU pozitif / negatif etkilesim oranlari (A -> B: A'daki
  kullanicilarin B'deki kullanicilara yazdigi yanitlar).
- Kucuk orneklem kontrolu: Wilson guven araligi alt siniri. Ornegin 1 yanitin 1'i
  negatifse ham oran %100'dur ama Wilson alt siniri yalnizca ~%21'dir.
- Ittifak / catisma siniflandirmasi: alt sinir, tum agdaki genel orani asiyorsa.
- Isi haritalari ve topluluk duzeyi ag gorselleri.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

Z95 = 1.959963984540054

# Grafik renkleri (dataviz referans paleti)
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#b4b4b4"
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
TYPE_COLORS = {"fandom": "#257de0", "fandomlar arası": "#00b894", "genel": "#f2a600"}
BLUES = LinearSegmentedColormap.from_list("blues", ["#ffffff", "#cce3fd", "#84b9f3", "#257de0", "#1757ac", "#0e3d7e"])
ORANGES = LinearSegmentedColormap.from_list("oranges", ["#ffffff", "#fde0cf", "#f9b38c", "#f47230", "#c9531a", "#8f3608"])


# ---------------------------------------------------------------- Wilson
def wilson_interval(k, n, z=Z95):
    """Wilson skor araligi (alt, ust). n = 0 ise (nan, nan)."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        p = k / n
        den = 1 + z ** 2 / n
        center = (p + z ** 2 / (2 * n)) / den
        half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    lo, hi = center - half, center + half
    lo = np.where(n > 0, np.clip(lo, 0, 1), np.nan)
    hi = np.where(n > 0, np.clip(hi, 0, 1), np.nan)
    return lo, hi


# ---------------------------------------------------------------- Veri
def load_replies(data_path):
    """Kullanicilar arasi yanitlar (self-loop haric), duygu etiketiyle."""
    df = pd.read_csv(data_path, encoding="utf-8-sig")
    r = df[df.is_reply.astype(str).str.lower().eq("true") & df.target_user_id.notna()]
    r = r[r.user_id != r.target_user_id]
    lab = r.predicted_sentiment.astype(str).str.strip().str.lower()
    if not lab.isin(["positive", "negative", "neutral"]).all():
        raise ValueError(f"Beklenmeyen duygu etiketi: {lab[~lab.isin(['positive','negative','neutral'])].unique()}")
    return r.assign(sentiment=lab)[["user_id", "target_user_id", "video_id", "sentiment",
                                    "sentiment_score", "comment_text"]].reset_index(drop=True)


def baseline_rates(replies):
    """Tum kullanicilar arasi yanitlardaki genel pozitif / negatif oran."""
    s = replies.sentiment.value_counts(normalize=True)
    return {"pos": s.get("positive", 0.0), "neg": s.get("negative", 0.0), "n": len(replies)}


# ---------------------------------------------------------------- Oranlar
def interaction_rates(replies, group_of, base, keep_within=True):
    """Yonlu grup ciftleri (kaynak -> hedef) icin sayilar, oranlar, Wilson alt/ust
    sinirlari ve siniflandirma. group_of: user_id -> grup (Series). Iki ucu da
    grubu olan yanitlar kullanilir."""
    r = replies.assign(src=replies.user_id.map(group_of), dst=replies.target_user_id.map(group_of))
    r = r.dropna(subset=["src", "dst"])
    # map() eslesmeyenlere NaN verdigi icin tamsayi topluluk numaralari float'a
    # (9 -> 9.0) doner; ozgun turu geri yukle (yoksa GEXF'te "9" ve "9.0" ayri dugum olur).
    if pd.api.types.is_integer_dtype(group_of):
        r = r.astype({"src": group_of.dtype, "dst": group_of.dtype})
    if not keep_within:
        r = r[r.src != r.dst]
    t = (r.groupby(["src", "dst"]).sentiment.value_counts().unstack(fill_value=0)
         .reindex(columns=["positive", "negative", "neutral"], fill_value=0)
         .rename(columns={"positive": "n_pos", "negative": "n_neg", "neutral": "n_neu"}).reset_index())
    t["n"] = t.n_pos + t.n_neg + t.n_neu
    t["pos_rate"], t["neg_rate"] = t.n_pos / t.n, t.n_neg / t.n
    t["pos_wilson_lo"], t["pos_wilson_hi"] = wilson_interval(t.n_pos, t.n)
    t["neg_wilson_lo"], t["neg_wilson_hi"] = wilson_interval(t.n_neg, t.n)
    t["net_balance"] = (t.n_pos - t.n_neg) / t.n
    t["within"] = t.src == t.dst
    t["relation"] = classify(t, base)
    t["users_src"] = t.src.map(group_of.value_counts())
    t["users_dst"] = t.dst.map(group_of.value_counts())
    return t.sort_values("n", ascending=False).reset_index(drop=True)


def classify(t, base):
    """Ittifak: pozitif oranin Wilson alt siniri genel pozitif orani asiyor.
    Catisma: negatif oranin Wilson alt siniri genel negatif orani asiyor.
    Ikisi de degilse: veri ya yetersiz ya da oranlar genel ortalamadan ayirt edilemiyor."""
    ally = t.pos_wilson_lo > base["pos"]
    conf = t.neg_wilson_lo > base["neg"]
    return np.select([ally & conf, ally, conf], ["ittifak+çatışma", "ittifak", "çatışma"], "belirsiz")


def min_n_for_signal(base_rate, z=Z95, max_n=200):
    """Tum yanitlar ayni yondeyken (k = n) Wilson alt sinirinin genel orani asmasi icin
    gereken en kucuk n. Kucuk orneklem esigini somutlastirir."""
    for n in range(1, max_n + 1):
        if wilson_interval(n, n, z)[0] > base_rate:
            return n
    return np.nan


def asymmetry_table(t, min_n=5):
    """Ayni grup ciftinin iki yonunu yan yana koyar (her iki yonde en az min_n yanit)."""
    f = t[~t.within].set_index(["src", "dst"])
    rows = []
    for (a, b), r in f.iterrows():
        if str(a) < str(b) and (b, a) in f.index:
            s = f.loc[(b, a)]
            if min(r.n, s.n) >= min_n:
                rows.append({"A": a, "B": b, "A→B n": r.n, "A→B negatif": r.neg_rate, "A→B pozitif": r.pos_rate,
                             "A→B ilişki": r.relation, "B→A n": s.n, "B→A negatif": s.neg_rate,
                             "B→A pozitif": s.pos_rate, "B→A ilişki": s.relation})
    return pd.DataFrame(rows).sort_values("A→B n", ascending=False).reset_index(drop=True)


def matrix(t, value, groups, min_n=1):
    """Yonlu oran tablosu -> kare matris (satir: yanit yazan, sutun: yanit alan)."""
    m = t[t.n >= min_n].pivot(index="src", columns="dst", values=value)
    return m.reindex(index=groups, columns=groups)


# ---------------------------------------------------------------- Gorseller
def _style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#c2c2c2"); ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(colors=INK2)


def alliance_conflict_heatmaps(t, groups, base, title, path=None, display_names=None, vmax=1.0):
    """Iki panel: ittifak (pozitif Wilson alt siniri) ve catisma (negatif Wilson alt siniri).
    Hucre metni: alt sinir yuzdesi ve n. Veri olmayan hucre bos; siniflandirmayi
    gecen hucreler kalin cerceveli."""
    names = [display_names.get(g, g) for g in groups] if display_names else groups
    nmat = matrix(t, "n", groups)
    fig, axes = plt.subplots(1, 2, figsize=(7.2 * 2, 0.55 * len(groups) + 2.4))
    panels = [("pos_wilson_lo", "İttifak: pozitif yanıt oranının Wilson alt sınırı", BLUES, "pos", "ittifak"),
              ("neg_wilson_lo", "Çatışma: negatif yanıt oranının Wilson alt sınırı", ORANGES, "neg", "çatışma")]
    for ax, (col, ttl, cmap, bk, rel) in zip(axes, panels):
        M = matrix(t, col, groups)
        ax.imshow(M.values.astype(float), cmap=cmap, vmin=0, vmax=vmax)
        for i in range(len(groups)):
            for j in range(len(groups)):
                n = nmat.values[i, j]
                if np.isnan(n):
                    continue
                v = M.values[i, j]
                ax.text(j, i - 0.12, f"{100*v:.0f}", ha="center", va="center", fontsize=8,
                        color="white" if v > 0.55 * vmax else INK)
                ax.text(j, i + 0.27, f"n={int(n)}", ha="center", va="center", fontsize=5.5,
                        color="white" if v > 0.55 * vmax else INK2)
                hit = t[(t.src == groups[i]) & (t.dst == groups[j])].relation.iloc[0]
                if rel in hit:
                    ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, ec=INK, lw=1.6))
        ax.set_xticks(range(len(groups))); ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(groups))); ax.set_yticklabels(names, fontsize=8)
        ax.set_xticks(np.arange(-.5, len(groups)), minor=True); ax.set_yticks(np.arange(-.5, len(groups)), minor=True)
        ax.grid(which="minor", color="white", linewidth=2); ax.tick_params(which="minor", length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xlabel("Yanıt alan", color=INK2); ax.set_ylabel("Yanıt yazan", color=INK2)
        ax.set_title(f"{ttl}\n(kalın çerçeve: alt sınır > genel oran %{100*base[bk]:.0f})",
                     loc="left", color=INK, fontsize=10)
    fig.suptitle(title, x=0.01, y=1.0, ha="left", va="bottom", color=INK, fontsize=12)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig


def wilson_effect_plot(t, base, top=15, title="", path=None, display_names=None):
    """En yuksek ham negatif oranli ciftler: ham oran ve Wilson araligi yan yana.
    Kucuk orneklemli ciftlerin siralamada neden geriledigini gosterir."""
    d = t[~t.within].copy()
    nm = (lambda g: display_names.get(g, g)) if display_names else (lambda g: g)
    d["pair"] = [f"{nm(a)} → {nm(b)}" for a, b in zip(d.src, d.dst)]
    raw = d.sort_values(["neg_rate", "n"], ascending=False).head(top)
    wil = d.sort_values("neg_wilson_lo", ascending=False).head(top)
    fig, axes = plt.subplots(1, 2, figsize=(15, 0.36 * top + 1.8), sharex=True)
    for ax, dd, ttl in [(axes[0], raw, "Ham negatif orana göre sıralama"),
                        (axes[1], wil, "Wilson alt sınırına göre sıralama")]:
        dd = dd.iloc[::-1]
        y = np.arange(len(dd))
        ax.hlines(y, dd.neg_wilson_lo, dd.neg_wilson_hi, color=GRAY, lw=2)
        ax.scatter(dd.neg_rate, y, s=46, color=ORANGE, zorder=3, edgecolor="white", linewidth=1.5, label="ham oran")
        ax.scatter(dd.neg_wilson_lo, y, s=46, color=INK, marker="|", zorder=3, label="Wilson alt sınırı")
        ax.axvline(base["neg"], color=INK2, ls="--", lw=1)
        ax.set_yticks(y); ax.set_yticklabels([f"{p}  (n={n})" for p, n in zip(dd.pair, dd.n)], fontsize=7.5)
        ax.set_xlim(0, 1.02); ax.set_title(ttl, loc="left", color=INK, fontsize=10)
        ax.grid(axis="x", color=GRID); _style(ax)
        ax.set_xlabel("Negatif yanıt oranı (gri çizgi: %95 Wilson aralığı)", color=INK2)
    axes[0].legend(loc="lower left", fontsize=8, frameon=False)
    axes[1].text(base["neg"], -0.9, f" genel oran %{100*base['neg']:.0f}", fontsize=7.5, color=INK2)
    fig.suptitle(title, x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig


def meta_network(t, node_size, node_color=None, node_label=None, min_n=3, seed=7, title="",
                 path=None, legend_nodes=None, figsize=(13, 10), layout="spring", drop_isolated=False,
                 max_node_size=2600):
    """Topluluk duzeyi yonlu ag: dugum = grup (boyut: kullanici sayisi),
    ok = gruplar arasi yanitlar (kalinlik: yanit sayisi, renk: iliski turu)."""
    d = t[(~t.within) & (t.n >= min_n)]
    H = nx.DiGraph()
    if not drop_isolated:
        H.add_nodes_from(node_size.index)
    for r in d.itertuples():
        H.add_edge(r.src, r.dst, n=r.n, rel=r.relation)
    U = nx.Graph(H)
    if layout == "circular":
        pos = nx.circular_layout(H)
    elif layout == "kk":
        # bilesenleri ayri yerlestirip yan yana diz
        pos, x0 = {}, 0.0
        for comp in sorted(nx.connected_components(U), key=len, reverse=True):
            sub = U.subgraph(comp)
            p = nx.kamada_kawai_layout(sub) if len(comp) > 2 else {n: np.array([i * 0.6, 0.0]) for i, n in enumerate(sorted(comp))}
            xy = np.array(list(p.values())); w = np.ptp(xy[:, 0]) if len(xy) > 1 else 0
            scale = 2.4 * np.sqrt(len(comp) / max(len(U), 1)) / max(w, 1e-9) if len(comp) > 2 else 1
            for n, v in p.items():
                pos[n] = np.array([x0, 0]) + (v - xy.min(0)) * scale
            x0 += (w * scale if len(comp) > 2 else 0.6 * (len(comp) - 1)) + 0.5
    else:
        pos = nx.spring_layout(U, seed=seed, k=1.6 / np.sqrt(max(len(U), 1)), iterations=200)
    fig, ax = plt.subplots(figsize=figsize)
    ecol = {"ittifak": BLUE, "çatışma": ORANGE, "ittifak+çatışma": "#6a4ce2", "belirsiz": GRAY}
    sizes = 120 + max_node_size * (node_size / node_size.max()) ** 0.8
    for rel in ["belirsiz", "ittifak", "çatışma", "ittifak+çatışma"]:
        es = [(u, v) for u, v, a in H.edges(data=True) if a["rel"] == rel]
        if not es:
            continue
        w = [0.6 + 3.2 * np.sqrt(H[u][v]["n"] / d.n.max()) for u, v in es]
        nx.draw_networkx_edges(H, pos, edgelist=es, width=w, edge_color=ecol[rel], alpha=0.85 if rel != "belirsiz" else 0.6,
                               arrows=True, arrowstyle="-|>", arrowsize=12, connectionstyle="arc3,rad=0.12",
                               node_size=[sizes[n] for n in H.nodes], ax=ax)
    cols = [node_color.get(n, "#d0d0d0") for n in H.nodes] if node_color is not None else "#d0d0d0"
    nx.draw_networkx_nodes(H, pos, node_size=[sizes[n] for n in H.nodes], node_color=cols,
                           edgecolors="white", linewidths=2, ax=ax)
    labels = {n: (node_label.get(n, str(n)) if node_label is not None else str(n)) for n in H.nodes}
    nx.draw_networkx_labels(H, pos, labels, font_size=7.5, font_color=INK, ax=ax)
    handles = [Line2D([0], [0], color=ecol[k], lw=3, label=k) for k in ["ittifak", "çatışma", "belirsiz"]]
    if legend_nodes:
        handles += [Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=10, label=k)
                    for k, c in legend_nodes.items()]
    ax.legend(handles=handles, loc="lower left", fontsize=8, frameon=False)
    ax.set_title(title, loc="left", color=INK, fontsize=12)
    ax.axis("off")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig


def meta_gexf(t, node_attrs, path, min_n=1):
    """Topluluk duzeyi agi Gephi icin yazar."""
    H = nx.DiGraph()
    for n, a in node_attrs.iterrows():
        H.add_node(str(n), **{k: (v.item() if hasattr(v, "item") else v) for k, v in a.items()})
    for r in t[(~t.within) & (t.n >= min_n)].itertuples():
        missing = {str(r.src), str(r.dst)} - set(H.nodes)
        if missing:
            raise ValueError(f"Kenar ucu dugum listesinde yok (tur uyusmazligi?): {missing}")
        H.add_edge(str(r.src), str(r.dst), weight=int(r.n), n_pos=int(r.n_pos), n_neg=int(r.n_neg),
                   neg_rate=float(r.neg_rate), neg_wilson_lo=float(r.neg_wilson_lo),
                   pos_wilson_lo=float(r.pos_wilson_lo), relation=r.relation)
    nx.write_gexf(H, path)
    return H


# ---------------------------------------------------------------- Boru hatti
def run(data_path, tables_dir, figures_dir=None, graphs_dir=None, top_groups=8, min_n_network=3):
    """main.py icin: tablolari (ve istenirse gorselleri) uretir. 5. uyenin
    ciktilarina (community_membership.csv, community_fandom_labels.csv) ihtiyac duyar."""
    import community_analysis as ca
    tables_dir = Path(tables_dir)
    replies = load_replies(data_path)
    base = baseline_rates(replies)

    members = pd.read_csv(tables_dir / "community_membership.csv", encoding="utf-8-sig")
    labels = pd.read_csv(tables_dir / "community_fandom_labels.csv", encoding="utf-8-sig")
    big = members[members.community.isin(labels.community)]
    louv = interaction_rates(replies, big.set_index("user_id").community, base)
    fl = labels.set_index("community").fandom
    louv["src_label"], louv["dst_label"] = louv.src.map(fl), louv.dst.map(fl)
    louv.to_csv(tables_dir / "intercommunity_louvain_rates.csv", index=False, encoding="utf-8-sig")

    df = pd.read_csv(data_path, encoding="utf-8-sig")
    ug = ca.user_group_labels(df).group.dropna()
    top = ug.value_counts().index[:top_groups]
    ug = ug.where(ug.isin(top), "DİĞER")
    fan = interaction_rates(replies, ug, base)
    fan.to_csv(tables_dir / "intercommunity_fandom_rates.csv", index=False, encoding="utf-8-sig")
    asymmetry_table(fan).to_csv(tables_dir / "intercommunity_fandom_asymmetry.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame([base]).to_csv(tables_dir / "intercommunity_baseline.csv", index=False, encoding="utf-8-sig")

    if figures_dir:
        figures_dir = Path(figures_dir)
        groups = list(top) + ["DİĞER"]
        alliance_conflict_heatmaps(fan, groups, base, "Fandom grupları arası ittifak ve çatışma",
                                   figures_dir / "fandom_ittifak_catisma_isi_haritasi.png")
        plt.close("all")
    if graphs_dir:
        lab = labels.set_index("community")
        meta_gexf(louv, lab[["fandom", "type", "size"]], Path(graphs_dir) / "topluluklar_arasi.gexf")
    return {"baseline": base, "louvain": louv, "fandom": fan}
