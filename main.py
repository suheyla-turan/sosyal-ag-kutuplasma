"""BLM4150 - Dijital kutuplasma SNA projesi: uctan uca boru hatti.

Calistirma (proje klasorunde):
    python main.py                              # tum asamalar
    python main.py --steps topluluk toplulukarasi
    python main.py --out outputs_test --quick   # hizli deneme (gamma testi yok, az permutasyon)

Asamalar ve sorumlular:
    ag              Ag insasi: kenar listesi, Gdir / Gpos / Gneg, ag metrikleri      (ag insasi)
    merkeziyet      Merkeziyet olcutleri                                             (merkeziyet)
    disa_aktarim    Dugum tablosu ve Gephi GEXF dosyalari                            (ag insasi / gorsel)
    topluluk        Louvain + gamma testi, TF-IDF, fandom etiketleri,
                    fandom assortativity, isaretli topluluk tespiti                  (5. uye)
    toplulukarasi   Topluluklar arasi yonlu pozitif/negatif oranlar, Wilson,
                    ittifak/catisma isi haritasi, topluluk duzeyi GEXF               (6. uye)

Grafiklerin tamami not defterlerinde uretilir; bu betik tablolari ve GEXF dosyalarini uretir
(toplulukarasi asamasi ek olarak fandom ittifak/catisma isi haritasini cizer).
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

# Tekrarlanabilirlik: networkx bazi adimlarda kume (set) sirasina bagli; Python'un
# metin hash'i her calistirmada degistigi icin sonuc kucuk olcude oynayabilir.
# Hash tohumu sabit degilse betik kendini PYTHONHASHSEED=0 ile yeniden baslatir.
if os.environ.get("PYTHONHASHSEED") != "0":
    sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}))

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")

import network_construction as nc        # noqa: E402
import centrality_analysis as cen        # noqa: E402
import graph_export as gx                # noqa: E402
import community_analysis as ca          # noqa: E402
import intercommunity as ic              # noqa: E402

STEPS = ["ag", "merkeziyet", "disa_aktarim", "topluluk", "toplulukarasi"]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default=str(ROOT / "data" / "sentiment_results.csv"))
    p.add_argument("--out", default=str(ROOT / "outputs"), help="cikti klasoru (tables/, figures/, graphs/)")
    p.add_argument("--steps", nargs="+", choices=STEPS, default=STEPS)
    p.add_argument("--betweenness-k", type=int, default=None,
                   help="betweenness icin ornek dugum sayisi (bos: tam hesap, yavas)")
    p.add_argument("--quick", action="store_true", help="gamma testi yok, 100 permutasyon")
    p.add_argument("--no-signed", action="store_true", help="isaretli topluluk tespitini atla")
    a = p.parse_args(argv)

    out = Path(a.out)
    T, F, GR = out / "tables", out / "figures", out / "graphs"
    for d in (T, F, GR):
        d.mkdir(parents=True, exist_ok=True)
    if not Path(a.data).exists():
        sys.exit(f"Veri bulunamadi: {a.data}")

    t0 = time.time()
    log = lambda m: print(f"[{time.time() - t0:6.1f} sn] {m}", flush=True)

    # Ag her asamanin girdisi oldugu icin her zaman kurulur; dosyaya yalnizca 'ag' asamasinda yazilir.
    if "ag" in a.steps:
        log("1/5 Ag insasi")
        edges, graphs, stats = nc.run(a.data, T)
    else:
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            edges = nc.build_edge_list(nc.load_replies(a.data))
            graphs = nc.build_graphs(edges)
    log("    " + ", ".join(f"{k}: {g.number_of_nodes()} dugum / {g.number_of_edges()} kenar" for k, g in graphs.items()))

    if "merkeziyet" in a.steps:
        log("2/5 Merkeziyet olcutleri")
        cen.run(graphs, T, k_sample=a.betweenness_k)

    if "disa_aktarim" in a.steps:
        log("3/5 Dugum tablosu ve GEXF")
        gx.run(a.data, edges, graphs, T, GR)

    if "topluluk" in a.steps:
        log("4/5 Topluluk tespiti ve fandom analizi")
        ca.run_pipeline(a.data, edges, T, GR, sweep=not a.quick, signed=not a.no_signed,
                        n_perm=100 if a.quick else 1000, log=log)

    if "toplulukarasi" in a.steps:
        log("5/5 Topluluklar arasi etkilesim")
        need = [T / "community_membership.csv", T / "community_fandom_labels.csv"]
        if not all(f.exists() for f in need):
            sys.exit("toplulukarasi asamasi 'topluluk' asamasinin ciktilarina ihtiyac duyar; once onu calistirin.")
        r = ic.run(a.data, T, figures_dir=F, graphs_dir=GR)
        b = r["baseline"]
        log(f"    genel oran: pozitif %{100*b['pos']:.1f}, negatif %{100*b['neg']:.1f} | "
            f"Louvain ciftleri: {int((~r['louvain'].within).sum())} | fandom ciftleri: {int((~r['fandom'].within).sum())}")

    log(f"Bitti -> {out}")


if __name__ == "__main__":
    main()
