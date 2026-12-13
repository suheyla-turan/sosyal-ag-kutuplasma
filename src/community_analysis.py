"""Louvain topluluk tespiti (Gpos) ve topluluk bazli TF-IDF fandom analizi.

Adimlar:
1. Gpos'u yonsuz agirlikli hale getir (u->v ve v->u agirliklari toplanir).
2. Louvain'i farkli resolution (gamma) degerleriyle ve farkli seed'lerle calistir,
   topluluk sayisi / modulerlik / kararlilik (NMI) tablosu cikar.
3. Secilen gamma ile uyelikleri ve her toplulugun modulerlik katkisini hesapla.
4. Her topluluk = tek dokuman (uyelerin yazdigi tum yorumlar). Sublinear TF-IDF
   (1-2 gram) ile ayirt edici kelimeleri, ornek yorumlari ve fandom anahtar
   kelime dagilimini cikar.
"""
import re
from itertools import combinations

import numpy as np
import pandas as pd
import networkx as nx
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.metrics import normalized_mutual_info_score

import network_construction as nc

# ---------------------------------------------------------------- 1. Ag
def load_gpos(data_path):
    """Duygu verisinden Gpos'u kurar; yonsuz agirlikli izdusumu de dondurur."""
    rep = nc.load_replies(data_path)
    edges = nc.build_edge_list(rep)
    G = nc.build_graphs(edges)["Gpos"]
    U = nc._undirected_sum(G)
    return G, U, edges


def largest_component(U):
    """En buyuk bilesen. Dugum ve kenar sirasi U'daki sirayla ayni tutulur;
    subgraph() sirayi Python'un hash sirasindan alir ve Louvain sonucunu
    calistirmadan calistirmaya degistirebilir."""
    comp = max(nx.connected_components(U), key=lambda c: (len(c), min(c)))
    H = nx.Graph()
    H.add_nodes_from(n for n in U if n in comp)
    H.add_edges_from((u, v, d) for u, v, d in U.edges(data=True) if u in comp)
    return H


# ---------------------------------------------------------------- 2. Louvain
def louvain(U, gamma=1.0, seed=42):
    comms = nx.community.louvain_communities(U, weight="weight", resolution=gamma, seed=seed)
    # Buyukten kucuge sirala: topluluk 0 en buyuk topluluk olsun
    return sorted(comms, key=lambda c: (-len(c), min(c)))


def _labels(comms, nodes):
    m = {u: i for i, c in enumerate(comms) for u in c}
    return [m[u] for u in nodes]


def resolution_sweep(U, gammas, seeds=(0, 1, 2, 3, 4), min_size=10, scope="Gpos"):
    """Her gamma icin: topluluk sayisi, Q(gamma), standart Q (gamma=1),
    buyuk topluluklar, seed'ler arasi ortalama NMI (kararlilik)."""
    nodes = list(U.nodes)
    rows = []
    for g in gammas:
        runs = [louvain(U, g, s) for s in seeds]
        labs = [_labels(c, nodes) for c in runs]
        nmi = [normalized_mutual_info_score(a, b) for a, b in combinations(labs, 2)]
        for s, comms in zip(seeds, runs):
            sizes = np.array([len(c) for c in comms])
            big = sizes >= min_size
            rows.append({
                "scope": scope, "gamma": g, "seed": s,
                "n_communities": len(comms),
                f"n_communities_ge{min_size}": int(big.sum()),
                f"node_share_in_ge{min_size}": sizes[big].sum() / len(nodes),
                "largest_community": int(sizes.max()),
                "modularity_gamma": nx.community.modularity(U, comms, weight="weight", resolution=g),
                "modularity_standard": nx.community.modularity(U, comms, weight="weight", resolution=1),
                "seed_stability_nmi": np.mean(nmi),
            })
    raw = pd.DataFrame(rows)
    summary = (raw.groupby(["scope", "gamma"]).agg(
        n_communities=("n_communities", "mean"),
        **{f"n_communities_ge{min_size}": (f"n_communities_ge{min_size}", "mean"),
           f"node_share_in_ge{min_size}": (f"node_share_in_ge{min_size}", "mean")},
        largest_community=("largest_community", "mean"),
        modularity_gamma=("modularity_gamma", "mean"),
        modularity_gamma_std=("modularity_gamma", "std"),
        modularity_standard=("modularity_standard", "mean"),
        seed_stability_nmi=("seed_stability_nmi", "first"),
    ).reset_index())
    return summary, raw


def adjacent_gamma_nmi(U, gammas, seed=42):
    """Ardisik gamma degerleri arasindaki NMI: bolumleme gamma'ya ne kadar duyarli?"""
    nodes = list(U.nodes)
    labs = {g: _labels(louvain(U, g, seed), nodes) for g in gammas}
    return pd.DataFrame([{"gamma_a": a, "gamma_b": b,
                          "nmi": normalized_mutual_info_score(labs[a], labs[b])}
                         for a, b in zip(gammas[:-1], gammas[1:])])


# ---------------------------------------------------------------- 3. Uyelik ve katki
def membership_table(G, U, comms):
    comp = {u: i for i, c in enumerate(sorted(nx.connected_components(U), key=len, reverse=True))
            for u in c}
    rows = []
    for cid, c in enumerate(comms):
        for u in c:
            rows.append({"user_id": u, "community": cid, "community_size": len(c),
                         "component": comp[u], "in_largest_component": comp[u] == 0,
                         "pos_in_degree": G.in_degree(u), "pos_out_degree": G.out_degree(u),
                         "pos_in_strength": G.in_degree(u, weight="weight"),
                         "pos_out_strength": G.out_degree(u, weight="weight")})
    return pd.DataFrame(rows).sort_values(["community", "pos_in_strength"],
                                          ascending=[True, False]).reset_index(drop=True)


def modularity_contributions(U, comms, gamma=1.0):
    """Q = sum_c [ L_c/m - gamma * (d_c / 2m)^2 ]
    L_c: topluluk ici kenar agirligi, d_c: topluluk toplam (agirlikli) derecesi,
    m: agin toplam kenar agirligi."""
    m = U.size(weight="weight")
    deg = dict(U.degree(weight="weight"))
    rows = []
    for cid, c in enumerate(comms):
        L_c = U.subgraph(c).size(weight="weight")
        d_c = sum(deg[u] for u in c)
        cut = d_c - 2 * L_c                      # disari giden agirlik
        rows.append({"community": cid, "size": len(c),
                     "internal_edges": U.subgraph(c).number_of_edges(),
                     "internal_weight_Lc": L_c, "total_degree_dc": d_c,
                     "cut_weight": cut,
                     "conductance": cut / d_c if d_c else np.nan,
                     "Q_contribution": L_c / m - gamma * (d_c / (2 * m)) ** 2})
    t = pd.DataFrame(rows)
    t["Q_share"] = t.Q_contribution / t.Q_contribution.sum()
    return t


# ---------------------------------------------------------------- 4. TF-IDF
TR_STOP = set("""
a acaba ama ancak artık aslında az bana bazen bazı bazıları belki ben bende benden beni benim
beri bi bile bir biraz biri birisi birkaç birçok birşey bişey biz bize bizi bizim böyle bu buna
bunda bundan bunlar bunları bunların bunu bunun burada bütün çok çünkü da daha dahi de değil
diye dolayı en eğer evet falan fakat filan gibi göre hala hâlâ hangi hani hem hep hepsi her
herkes hiç için ile ise işte kadar kendi kendine ki kim kimse mi mı mu mü miydi mıydı nasıl
ne neden nerde nerede niye o olan olarak oldu olduğu olsun olur on ona ondan onlar onları
onların onu onun öyle sadece sana sen senden seni senin siz size sizi sizin sonra şey şimdi
şu şuna şunu tabi tabii tamam tüm ve veya ya yani yok var zaten zaman olmuş olması aynen
bence galiba mesela yine sanki diğer çoğu öbür neyse nası naber valla vallahi abi abla ya da
lan yaa yaaa mi̇ mı̇ ki̇ hmm hı he ha ah oh vay ay
the and is to of you i a in it my so that this for are be on with me your just not all
""".split())

_URL = re.compile(r"https?://\S+|www\.\S+")


def clean_text(s):
    """Turkce kucuk harf (I->ı, İ->i), URL ve @etiket temizligi."""
    s = str(s).replace("I", "ı").replace("İ", "i").lower()
    s = _URL.sub(" ", s)
    s = re.sub(r"@\S+", " ", s)
    return s


TOKEN_PATTERN = r"(?u)\b[^\W\d_]{2,}\b"   # en az 2 harf, rakam yok


def community_documents(comments, members, min_size=10):
    """Her topluluk icin uyelerinin yazdigi tum yorumlari birlestirir."""
    big = members[members.community_size >= min_size][["user_id", "community"]]
    c = comments.merge(big, on="user_id")
    c = c.assign(clean=c.comment_text.map(clean_text))
    docs = c.groupby("community").clean.apply(" ".join)
    return docs, c


# Gizlilik: yanitlarin basinda hitap edilen kullanicilarin gorunen adlari.
# Elle kontrol edilerek eklendi; rapora gercek kullanici adi girmemeli.
PRIVATE_TERMS = {"burak", "gt", "ipek", "akgur", "akgür", "arslan", "emre", "yücelen", "revoxe",
                 "kullanici", "avukatlarıyım", "blossom", "toqi", "meşe", "yapraklı", "kılıçlar",
                 "elmaslar", "şövalye", "haçı", "turco", "hamsi", "stawbery"}


def name_like_terms(comments, fandom_vocab, min_count=3, start_share=0.5):
    """Yorumlarin basinda (hitap yeri) cogunlukla gecen kelimeler = olasi kullanici adi.
    Fandom anahtar kelimeleri (BTS, JENNIE ...) haric tutulur."""
    toks = comments.comment_text.astype(str).map(clean_text).str.findall(TOKEN_PATTERN)
    first = toks.map(lambda t: t[0] if t else None)
    anywhere = toks.map(set).explode().value_counts()
    starts = first.value_counts()
    s = pd.DataFrame({"total": anywhere, "at_start": starts}).fillna(0)
    s = s[(s.total >= min_count) & (s.at_start / s.total >= start_share)]
    s = s[~s.index.isin(fandom_vocab) & ~s.index.isin(TR_STOP)]
    return s.sort_values("total", ascending=False)


def community_tfidf(docs, max_df=0.8, extra_stop=()):
    vec = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), token_pattern=TOKEN_PATTERN,
                          stop_words=sorted(TR_STOP | PRIVATE_TERMS | set(extra_stop)),
                          max_df=max_df, min_df=1)
    X = vec.fit_transform(docs.values)
    return vec, X


def user_support(vec, comm_comments):
    """Her (topluluk, terim) icin terimi kullanan farkli uye sayisi.
    Tek bir kisinin tekrar tekrar yazdigi kelimeleri ayiklamak icin kullanilir."""
    per_user = comm_comments.groupby(["community", "user_id"]).clean.apply(" ".join).reset_index()
    cv = CountVectorizer(vocabulary=vec.vocabulary_, ngram_range=(1, 2),
                         token_pattern=TOKEN_PATTERN, binary=True)
    B = cv.transform(per_user.clean)
    comm_ids = sorted(per_user.community.unique())
    idx = {c: i for i, c in enumerate(comm_ids)}
    M = sparse.csr_matrix((np.ones(len(per_user)), (per_user.community.map(idx), np.arange(len(per_user)))),
                          shape=(len(comm_ids), len(per_user)))
    return comm_ids, (M @ B).toarray()


def top_terms(vec, X, docs, comm_comments, k=15, min_users=2):
    """Toplulugu en iyi ayirt eden k terim (en az min_users farkli uyede gecen)."""
    terms = np.array(vec.get_feature_names_out())
    comm_ids, support = user_support(vec, comm_comments)
    assert list(comm_ids) == list(docs.index)
    rows = []
    for i, cid in enumerate(docs.index):
        w = X[i].toarray().ravel()
        w = np.where(support[i] >= min_users, w, 0)
        for rank, j in enumerate([j for j in np.argsort(-w)[:k] if w[j] > 0], 1):
            rows.append({"community": cid, "rank": rank, "term": terms[j],
                         "tfidf": w[j], "n_users_using": int(support[i, j])})
    return pd.DataFrame(rows)


def keyword_profile(comm_comments, top=5):
    """Topluluk yorumlarindaki fandom anahtar kelimelerinin (matched_keywords) dagilimi."""
    k = comm_comments[["community", "user_id", "matched_keywords"]].dropna()
    k = k.assign(kw=k.matched_keywords.str.split("|")).explode("kw")
    k["kw"] = k.kw.str.strip().str.upper()
    k = k[k.kw != ""]
    n_comments = comm_comments.groupby("community").size()
    g = (k.groupby(["community", "kw"]).agg(mentions=("kw", "size"), users=("user_id", "nunique"))
         .reset_index().sort_values(["community", "mentions"], ascending=[True, False]))
    g["mention_per_comment"] = g.mentions / g.community.map(n_comments)
    total = g.groupby("community").mentions.transform("sum")
    g["share_of_keyword_mentions"] = g.mentions / total
    return g.groupby("community").head(top).reset_index(drop=True)


def sample_comments(comm_comments, terms, n=3, k_terms=10, min_len=25):
    """Toplulugun en ayirt edici terimlerini en cok iceren yorumlar (esitlikte begeni)."""
    out = []
    for cid, grp in comm_comments.groupby("community"):
        t = terms[(terms.community == cid) & (terms["rank"] <= k_terms)].term.tolist()
        g = grp[grp.comment_text.astype(str).str.len() >= min_len].copy()
        g["hits"] = g.clean.map(lambda s: sum(term in s for term in t))
        g = g.sort_values(["hits", "like_count"], ascending=False).drop_duplicates("comment_text")
        for _, r in g.head(n).iterrows():
            out.append({"community": cid, "hits": r.hits, "like_count": r.like_count,
                        "predicted_sentiment": r.predicted_sentiment,
                        "comment_text": str(r.comment_text)[:300]})
    return pd.DataFrame(out)


def community_summary(members, contrib, comm_comments, terms, kw):
    big = sorted(comm_comments.community.unique())
    s = contrib[contrib.community.isin(big)].set_index("community")[
        ["size", "internal_weight_Lc", "conductance", "Q_contribution", "Q_share"]]
    cc = comm_comments.groupby("community")
    s["n_comments"] = cc.size()
    s["neg_share"] = cc.predicted_sentiment.apply(lambda x: (x == "negative").mean())
    s["pos_share"] = cc.predicted_sentiment.apply(lambda x: (x == "positive").mean())
    s["n_videos"] = cc.video_id.nunique()
    s["in_largest_component"] = members.groupby("community").in_largest_component.first()
    s["top_terms"] = terms[terms["rank"] <= 8].groupby("community").term.apply(", ".join)
    s["top_keywords"] = kw.groupby("community").apply(
        lambda d: ", ".join(f"{a} ({b:.0%})" for a, b in zip(d.kw, d.share_of_keyword_mentions)))
    return s.reset_index()


# ---------------------------------------------------------------- 5. Fandom assortativity
# Anahtar kelime -> grup. Grup adi gecmeyen genel kelimeler (KPOP, HYBE) ve
# iki grubu birden iceren ship adlari (BANGTANPINK, LIZKOOK, TAENNIE, JENKAI) kullanilmaz.
GROUP_KEYWORDS = {
    "BTS": "BTS ARMY JUNGKOOK JIMIN YOONGI SEOKJIN JHOPE TAEHYUNG NAMJOON TAEKOOK",
    "BLACKPINK": "BLACKPINK BLINK JENNIE LISA ROSE JISOO JIROSE",
    "STRAY_KIDS": "STRAY_KIDS STAY FELIX BANGCHAN SEUNGMIN HYUNJIN CHANGBIN JEONGIN LEE_KNOW HAN_JISUNG",
    "TWICE": "TWICE ONCE TZUYU NAYEON",
    "NEWJEANS": "NEWJEANS BUNNIES MHJ MIN_HEE_JIN ADOR HANNI MINJI HAERIN",
    "KATSEYE": "KATSEYE MANON YOONCHAE DANIELA",
    "EXO": "EXO EXOL", "BIGBANG": "BIGBANG TAEYANG", "ILLIT": "ILLIT", "TXT": "TXT MOA YEONJUN",
    "ENHYPEN": "ENHYPEN ENGENE", "LE_SSERAFIM": "LE_SSERAFIM SAKURA KAZUHA", "BABYMONSTER": "BABYMONSTER",
}
KEYWORD_TO_GROUP = {k: g for g, ks in GROUP_KEYWORDS.items() for k in ks.split()}


def user_group_labels(comments):
    """Kullanicinin kendi yorumlarinda en cok andigi grup. Beraberlik ya da hic grup
    anmamissa etiket yok (NaN). Bu 'konustugu grup'tur, kesin fan aidiyeti degildir."""
    k = comments[["user_id", "matched_keywords"]].dropna()
    k = k.assign(kw=k.matched_keywords.str.split("|")).explode("kw")
    k["group"] = k.kw.str.strip().str.upper().map(KEYWORD_TO_GROUP)
    cnt = k.dropna(subset=["group"]).groupby(["user_id", "group"]).size().unstack(fill_value=0)
    top = cnt.max(axis=1)
    tie = cnt.eq(top, axis=0).sum(axis=1) > 1
    out = pd.DataFrame({"group": cnt.idxmax(axis=1).where(~tie),
                        "group_mentions": top, "group_share": top / cnt.sum(axis=1), "tie": tie})
    return out


def _assort_r(src, dst, w=None):
    """Kategorik assortativity (Newman 2003): r = (sum e_ii - sum a_i b_i) / (1 - sum a_i b_i)."""
    cats, inv = np.unique(np.r_[src, dst], return_inverse=True)
    s, d = inv[:len(src)], inv[len(src):]
    M = np.zeros((len(cats), len(cats)))
    np.add.at(M, (s, d), 1.0 if w is None else w)
    M /= M.sum()
    ab = (M.sum(1) * M.sum(0)).sum()
    return (np.trace(M) - ab) / (1 - ab)


def fandom_assortativity(G, labels, main_video, n_perm=1000, seed=42):
    """Iki ucu da etiketli kenarlarda fandom assortativity ve iki karsilastirma:
    - serbest permutasyon: etiketler rastgele dagitilsaydi beklenen r (~0)
    - video ici permutasyon: etiketler yalnizca ayni videodaki kullanicilar arasinda
      karistirilsaydi beklenen r. Videonun konusundan gelen benzerligi ayiklar."""
    rng = np.random.default_rng(seed)
    nodes = np.array([n for n in G if n in labels.index and pd.notna(labels[n])])
    pos = {n: i for i, n in enumerate(nodes)}
    E = [(pos[u], pos[v], d["weight"]) for u, v, d in G.edges(data=True) if u in pos and v in pos]
    s, t, w = (np.array(x) for x in zip(*E))
    L = labels[nodes].to_numpy()
    obs, obs_w = _assort_r(L[s], L[t]), _assort_r(L[s], L[t], w)

    strata = [np.flatnonzero(main_video[nodes].to_numpy() == v) for v in np.unique(main_video[nodes])]
    free, vid = [], []
    for _ in range(n_perm):
        p = rng.permutation(L); free.append(_assort_r(p[s], p[t]))
        q = L.copy()
        for ix in strata:
            q[ix] = L[rng.permutation(ix)]
        vid.append(_assort_r(q[s], q[t]))
    free, vid = np.array(free), np.array(vid)
    return {"labeled_nodes": len(nodes), "edges_both_labeled": len(E),
            "edges_total": G.number_of_edges(),
            "same_group_edge_share": float(np.mean(L[s] == L[t])),
            "r": obs, "r_weighted": obs_w,
            "r_null_free_mean": free.mean(), "p_free": (np.sum(free >= obs) + 1) / (n_perm + 1),
            "r_null_video_mean": vid.mean(), "r_null_video_sd": vid.std(),
            "r_excess_over_video": obs - vid.mean(),
            "z_video": (obs - vid.mean()) / vid.std(),
            "p_video": (np.sum(vid >= obs) + 1) / (n_perm + 1)}


def mixing_table(G, labels, top_groups):
    """Kaynak grup -> hedef grup kenar sayilari (iki ucu etiketli kenarlar).
    top_groups disindaki gruplar 'DIGER' olarak birlestirilir."""
    f = lambda g: g if g in top_groups else "DIGER"
    rows = [(f(labels[u]), f(labels[v])) for u, v in G.edges
            if u in labels.index and v in labels.index and pd.notna(labels[u]) and pd.notna(labels[v])]
    order = list(top_groups) + ["DIGER"]
    return (pd.DataFrame(rows, columns=["source_group", "target_group"])
            .value_counts().unstack(fill_value=0).reindex(index=order, columns=order, fill_value=0))


# ---------------------------------------------------------------- 6. Isaretli topluluk tespiti
def signed_pair_table(edges):
    """Yonlu kenarlar -> yonsuz kullanici ciftleri. Her cift icin pozitif (W+), negatif (W-)
    ve toplam (W) agirlik. Yalnizca notr yanitlari olan ciftler cikarilir."""
    e = edges[~edges.is_self_loop]
    a = np.where(e.Source < e.Target, e.Source, e.Target)
    b = np.where(e.Source < e.Target, e.Target, e.Source)
    p = e.assign(u=a, v=b).groupby(["u", "v"], as_index=False)[["W_pos", "W_neg", "W"]].sum()
    return p[(p.W_pos > 0) | (p.W_neg > 0)].reset_index(drop=True)


class SignedGraph:
    """Ayni dugum kumesi uzerinde iki katman: pozitif (W+) ve negatif (W-)."""
    def __init__(self, pairs):
        import igraph as ig
        self.pairs = pairs
        self.nodes = sorted(set(pairs.u) | set(pairs.v))
        self.index = {n: i for i, n in enumerate(self.nodes)}
        self.U = pairs.u.map(self.index).to_numpy()
        self.V = pairs.v.map(self.index).to_numpy()
        self.pos = pairs.W_pos.to_numpy(float)
        self.neg = pairs.W_neg.to_numpy(float)

        def layer(w):
            k = w > 0
            g = ig.Graph(n=len(self.nodes), edges=list(zip(self.U[k], self.V[k])))
            g.es["weight"] = w[k].tolist()
            return g
        self.Gp, self.Gn = layer(self.pos), layer(self.neg)
        self.pos_degree = np.bincount(self.U, self.pos, len(self.nodes)) + np.bincount(self.V, self.pos, len(self.nodes))
        self.neg_degree = np.bincount(self.U, self.neg, len(self.nodes)) + np.bincount(self.V, self.neg, len(self.nodes))


def signed_partition(S, gamma=1.0, seed=42):
    """Isaretli modulerlik (Traag & Bruggeman 2009), Leiden ile:
    Q = [sum (w+_ij - g * k+_i k+_j / 2m+)  -  sum (w-_ij - g * k-_i k-_j / 2m-)] * delta(c_i, c_j)
    Pozitif bag toplulugun icinde, negatif bag topluluklar arasinda olmaya zorlanir."""
    import leidenalg as la
    pp = la.RBConfigurationVertexPartition(S.Gp, weights="weight", resolution_parameter=gamma)
    pn = la.RBConfigurationVertexPartition(S.Gn, weights="weight", resolution_parameter=gamma)
    opt = la.Optimiser()
    opt.set_rng_seed(seed)
    opt.optimise_partition_multiplex([pp, pn], layer_weights=[1, -1], n_iterations=-1)
    return np.array(pp.membership)


def split_by_positive_connectivity(S, membership):
    """Her toplulugu pozitif katmandaki bagli parcalarina ayirir. Boylece bir 'kamp'
    yalnizca destek baglariyla birbirine ulasabilen kullanicilardan olusur.
    (Isaretli modulerligin null modeli, cok negatif yanit yazan ama aralarinda bag
    olmayan kullanicilari tek toplulukta toplayabiliyor; bu adim bunu duzeltir.)"""
    out = np.empty(len(membership), dtype=object)
    for c in np.unique(membership):
        idx = np.flatnonzero(membership == c)
        sub = S.Gp.induced_subgraph(idx)
        for j, comp in enumerate(sub.connected_components()):
            out[idx[comp]] = f"{c}_{j}"
    # buyukten kucuge yeniden numarala
    sizes = pd.Series(out).value_counts()
    order = {k: i for i, k in enumerate(sorted(sizes.index, key=lambda k: (-sizes[k], k)))}
    return np.array([order[x] for x in out])


def partition_balance(S, membership, name):
    """Bolumlemenin isaretli agla ne kadar uyumlu oldugu.
    frustration: toplulugun icine dusen negatif + topluluklar arasina dusen pozitif agirlik payi."""
    same = membership[S.U] == membership[S.V]
    sizes = pd.Series(membership).value_counts()
    return {"partition": name, "communities": len(sizes), "communities_ge10": int((sizes >= 10).sum()),
            "users_in_ge10": int(sizes[sizes >= 10].sum()),
            "pos_weight_inside": S.pos[same].sum() / S.pos.sum(),
            "neg_weight_between": S.neg[~same].sum() / S.neg.sum(),
            "frustration": (S.neg[same].sum() + S.pos[~same].sum()) / (S.pos.sum() + S.neg.sum())}


def node_role(S, membership, min_size=10):
    """kamp: 10+ uyeli topluluk, kucuk grup: 2-9, yalniz: tek kisilik."""
    sizes = pd.Series(membership).value_counts()
    s = sizes.reindex(membership).to_numpy()
    return np.where(s >= min_size, "kamp", np.where(s > 1, "küçük grup", "yalnız"))


def negative_flow(S, membership, min_size=10):
    """Negatif ve pozitif agirligin hangi tur ciftler arasinda aktigi."""
    role = node_role(S, membership, min_size)
    same = membership[S.U] == membership[S.V]
    a, b = role[S.U], role[S.V]
    kind = np.where(same, "aynı topluluk içi",
                    ["–".join(sorted(x)) for x in zip(a, b)])
    t = pd.DataFrame({"pair_type": kind, "neg": S.neg, "pos": S.pos})
    g = t.groupby("pair_type")[["neg", "pos"]].sum()
    return (g / g.sum()).rename(columns={"neg": "negatif_ağırlık_payı", "pos": "pozitif_ağırlık_payı"})


def camp_pairs(S, membership, min_size=10):
    """Iki kamp (10+ uye) arasindaki negatif ve pozitif agirlik."""
    sizes = pd.Series(membership).value_counts()
    camps = set(sizes[sizes >= min_size].index)
    cu, cv = membership[S.U], membership[S.V]
    k = np.array([x in camps and y in camps and x != y for x, y in zip(cu, cv)])
    t = pd.DataFrame({"camp_a": np.minimum(cu, cv)[k], "camp_b": np.maximum(cu, cv)[k],
                      "neg": S.neg[k], "pos": S.pos[k]})
    return (t.groupby(["camp_a", "camp_b"]).agg(neg_weight=("neg", "sum"), pos_weight=("pos", "sum"),
                                                 pairs=("neg", "size"))
            .reset_index().sort_values("neg_weight", ascending=False))


# ---------------------------------------------------------------- 7. Boru hatti (main.py)
def run_pipeline(data_path, edges, tables_dir, graphs_dir, gamma=1.0, seed=42, min_size=10,
                 sweep=True, assortativity=True, signed=True, n_perm=1000, log=print):
    """Louvain_TFIDF_Fandom_Analizi.ipynb not defterinin tablo ve GEXF ciktilarini
    (gorseller haric) ayni ayarlarla uretir."""
    from pathlib import Path
    from fandom_labels import LABELS
    T, GR = Path(tables_dir), Path(graphs_dir)
    G = nc.build_graphs(edges)["Gpos"]
    U = nc._undirected_sum(G)
    L = largest_component(U)

    if sweep:
        gam = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]
        s_all, raw_all = resolution_sweep(U, gam, (0, 1, 2, 3, 4), scope="Gpos (tümü)")
        s_lcc, raw_lcc = resolution_sweep(L, gam, (0, 1, 2, 3, 4), scope="Gpos (en büyük bileşen)")
        pd.concat([s_all, s_lcc], ignore_index=True).to_csv(T / "louvain_resolution_sweep.csv", index=False, encoding="utf-8-sig")
        pd.concat([raw_all, raw_lcc]).to_csv(T / "louvain_resolution_sweep_runs.csv", index=False, encoding="utf-8-sig")
        pd.concat([adjacent_gamma_nmi(U, gam).assign(scope="Gpos (tümü)"),
                   adjacent_gamma_nmi(L, gam).assign(scope="Gpos (en büyük bileşen)")]
                  ).to_csv(T / "louvain_resolution_adjacent_nmi.csv", index=False, encoding="utf-8-sig")
        log("  gamma testi yazildi")

    comms = louvain(U, gamma, seed)
    members = membership_table(G, U, comms)
    contrib = modularity_contributions(U, comms, gamma)
    members.to_csv(T / "community_membership.csv", index=False, encoding="utf-8-sig")
    contrib.to_csv(T / "community_modularity_contributions.csv", index=False, encoding="utf-8-sig")
    log(f"  Louvain: {len(comms)} topluluk, Q = {contrib.Q_contribution.sum():.4f}")

    df = pd.read_csv(data_path, encoding="utf-8-sig")
    docs, cc = community_documents(df, members, min_size)
    vec, X = community_tfidf(docs)
    terms = top_terms(vec, X, docs, cc, k=15, min_users=2)
    kw_all = keyword_profile(cc, top=1000)
    kw = kw_all.groupby("community").head(5)
    samples = sample_comments(cc, terms, n=3)
    summary = community_summary(members, contrib, cc, terms, kw)
    terms.to_csv(T / "community_tfidf_top_terms.csv", index=False, encoding="utf-8-sig")
    kw_all.to_csv(T / "community_fandom_keywords.csv", index=False, encoding="utf-8-sig")
    samples.to_csv(T / "community_sample_comments.csv", index=False, encoding="utf-8-sig")

    missing = set(summary.community) - set(LABELS)
    if missing:
        raise ValueError(f"fandom_labels.py'de etiketi olmayan topluluk: {sorted(missing)}. "
                         "Seed/gamma degistiyse etiketleri yeniden yazin.")
    lab = pd.DataFrame.from_dict(LABELS, orient="index", columns=["fandom", "topic", "type", "confidence"])
    labels = summary.merge(lab, left_on="community", right_index=True)
    cols = ["community", "fandom", "topic", "type", "confidence", "size", "n_comments", "n_videos",
            "pos_share", "neg_share", "Q_contribution", "Q_share", "conductance", "in_largest_component",
            "top_terms", "top_keywords"]
    labels = labels[cols]
    labels.to_csv(T / "community_fandom_labels.csv", index=False, encoding="utf-8-sig")
    log(f"  TF-IDF ve etiketler: {len(labels)} topluluk")

    H = nx.DiGraph()
    mem = members.set_index("user_id"); lm = labels.set_index("community")
    for n in G.nodes:
        c = int(mem.at[n, "community"]); big = c in lm.index
        H.add_node(n, community=c, community_size=int(mem.at[n, "community_size"]),
                   fandom_label=lm.at[c, "fandom"] if big else "kucuk_topluluk",
                   community_type=lm.at[c, "type"] if big else "kucuk_topluluk")
    for u, v, d in G.edges(data=True):
        H.add_edge(u, v, weight=float(d["weight"]), n_pos=int(d["n_pos"]))
    GR.mkdir(parents=True, exist_ok=True)
    nx.write_gexf(H, GR / "Gpos_louvain.gexf")

    out = {"members": members, "labels": labels}
    if assortativity:
        graphs = nc.build_graphs(edges)
        ulab = user_group_labels(df)
        ulab.to_csv(T / "user_fandom_group_labels.csv", encoding="utf-8-sig")
        main_video = df.groupby("user_id").video_id.agg(lambda s: s.value_counts().index[0])
        assort = pd.DataFrame({k: fandom_assortativity(g, ulab.group, main_video, n_perm=n_perm)
                               for k, g in graphs.items()}).T
        assort.index.name = "graph"
        assort.to_csv(T / "fandom_assortativity.csv", encoding="utf-8-sig")
        TOP = ["BTS", "BLACKPINK", "STRAY_KIDS", "TWICE", "KATSEYE", "NEWJEANS"]
        mix = {k: mixing_table(graphs[k], ulab.group, TOP) for k in ["Gpos", "Gneg"]}
        pd.concat(mix, names=["graph"]).to_csv(T / "fandom_mixing_matrix.csv", encoding="utf-8-sig")
        log("  fandom assortativity: r = " + ", ".join(f"{k} {v:.3f}" for k, v in assort.r.items()))
        out["assortativity"] = assort

    if signed:
        out["signed"] = run_signed(edges, members, labels, df, T, log=log)
    return out


def run_signed(edges, members, labels, df, tables_dir, gamma=1.0, seed=42, log=print):
    """Isaretli topluluk tespiti bolumunun tablolari (not defteri Bolum 8 ile ayni)."""
    from pathlib import Path
    from sklearn.metrics import normalized_mutual_info_score as NMI
    T = Path(tables_dir)
    S = SignedGraph(signed_pair_table(edges))
    signed = split_by_positive_connectivity(S, signed_partition(S, gamma, seed))
    rows = []
    for g in [0.5, 1.0, 2.0]:
        runs = [split_by_positive_connectivity(S, signed_partition(S, g, s)) for s in range(5)]
        r = partition_balance(S, runs[0], f"γ = {g}")
        r["seed_stability_nmi"] = np.mean([NMI(runs[i], runs[j]) for i in range(5) for j in range(i + 1, 5)])
        rows.append(r)
    pd.DataFrame(rows).to_csv(T / "signed_resolution_sensitivity.csv", index=False, encoding="utf-8-sig")

    pw = nx.Graph(); pw.add_nodes_from(S.nodes)
    pw.add_weighted_edges_from(zip(S.pairs.u, S.pairs.v, S.pairs.W))
    cd = nx.community.louvain_communities(pw, weight="weight", seed=42)
    m_dir = pd.Series({u: i for i, c in enumerate(cd) for u in c}).reindex(S.nodes).to_numpy()
    gmap = members.set_index("user_id").community
    m_pos = pd.factorize(np.array([gmap.get(u, f"tek_{u}") for u in S.nodes], dtype=object))[0]
    pd.DataFrame([partition_balance(S, m_dir, "Louvain, tüm etkileşim (işaretsiz, W)"),
                  partition_balance(S, m_pos, "Louvain, Gpos (bu bölüm, γ = 1)"),
                  partition_balance(S, signed, "İşaretli (Leiden + pozitif bağlılık)")]
                 ).set_index("partition").to_csv(T / "signed_partition_comparison.csv", encoding="utf-8-sig")

    negative_flow(S, signed).to_csv(T / "signed_weight_flow.csv", encoding="utf-8-sig")
    role = pd.Series(node_role(S, signed), index=S.nodes)
    ns = edges[~edges.is_self_loop & (edges.W_neg > 0)]
    d = ns.assign(src=ns.Source.map(role), dst=ns.Target.map(role))
    dir_flow = d.pivot_table(index="src", columns="dst", values="W_neg", aggfunc="sum", fill_value=0)
    dir_flow = dir_flow / dir_flow.values.sum()
    dir_flow.index.name = "yanıt yazan"; dir_flow.columns.name = "yanıt alan"
    dir_flow.to_csv(T / "signed_negative_direction.csv", encoding="utf-8-sig")

    sz = pd.Series(signed).value_counts()
    camp_of = pd.Series(signed, index=S.nodes)
    lab = labels.set_index("community")
    camps = []
    for c in sz[sz >= 10].index:
        us = camp_of[camp_of == c].index
        ov = members[members.user_id.isin(us)].community.value_counts()
        gc, share = ov.index[0], ov.iloc[0] / len(us)
        inside = (signed[S.U] == c) & (signed[S.V] == c)
        camps.append({"camp": c, "size": len(us), "gpos_community": gc, "overlap": share,
                      "label": lab.fandom.get(gc, "-") if share >= 0.5 else "karma",
                      "topic": lab.topic.get(gc, "-") if share >= 0.5 else "-",
                      "inside_pos_weight": S.pos[inside].sum(), "inside_neg_weight": S.neg[inside].sum(),
                      "neg_received_from_outside": ns[ns.Target.isin(us) & ~ns.Source.isin(us)].W_neg.sum(),
                      "neg_sent_to_outside": ns[ns.Source.isin(us) & ~ns.Target.isin(us)].W_neg.sum()})
    camps = pd.DataFrame(camps)
    camps.to_csv(T / "signed_camps.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame({"user_id": S.nodes, "signed_community": signed, "role": node_role(S, signed)}
                 ).to_csv(T / "signed_membership.csv", index=False, encoding="utf-8-sig")
    cp = camp_pairs(S, signed)
    lc = camps.set_index("camp").label
    cp["label_a"], cp["label_b"] = cp.camp_a.map(lc), cp.camp_b.map(lc)
    cp.to_csv(T / "signed_camp_conflicts.csv", index=False, encoding="utf-8-sig")
    log(f"  isaretli: {len(camps)} kamp, kamp-kamp negatif pay %{100*cp.neg_weight.sum()/S.neg.sum():.1f}")
    return camps
