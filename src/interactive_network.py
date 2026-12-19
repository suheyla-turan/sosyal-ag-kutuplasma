"""Gdir icin etkilesimli ag sayfasi (HTML): iki agirlik birden.

Ag tektir; her kenar iki agirlik tasir:
- W_abs: tum yanitlarin |duygu skoru| toplami
- W:     yanit sayisi
Sayfadaki dugme kenar kalinligini, dugum buyuklugunu ve etiketlenen ust kullanicilari
iki agirlik arasinda degistirir. Kenar ve dugum bilgi kutularinda iki deger de yazar.

Yerlesim, renkler ve bilgi kutulari ag insasi not defterindeki "12. Etkilesimli ag (HTML)"
hucresinin aynisidir (topluluk duzeni, Louvain renkleri, baskin duyguya gore kenar rengi).
pyvis yerine vis-network dogrudan kullanilir: pyvis tek agirlik yazar ve gecis dugmesi
sunmaz. Cizim kutuphanesi internetten (cdnjs) yuklenir.
"""
import json
from pathlib import Path

import numpy as np
import networkx as nx

import centrality_analysis as cen

RENK = {"neg": "#d62728", "pos": "#2ca02c", "neu": "#8c8c8c"}
PALET = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2",
         "#bcbd22", "#17becf", "#aec7e8", "#ffbb78", "#98df8a", "#ff9896", "#c5b0d5",
         "#c49c94", "#f7b6d2", "#dbdb8d", "#9edae5", "#393b79"]
OL = 38            # yerlesim birimini piksele cevirir
MAX_NODE = 45.0    # en guclu dugumun boyutu (iki agirlikta ayni olcek)
MAX_EDGE = 6.5


def topluluk_duzeni(G, comms, seed=42):
    """Once topluluklar arasi ag, sonra her toplulugun ici yerlestirilir."""
    n2c = {n: i for i, c in enumerate(comms) for n in c}
    S = nx.Graph()
    S.add_nodes_from(range(len(comms)))
    for u, v in G.edges():
        a, b = n2c[u], n2c[v]
        if a != b:
            if S.has_edge(a, b):
                S[a][b]["weight"] += 1
            else:
                S.add_edge(a, b, weight=1)
    N = G.number_of_nodes()
    spos = nx.spring_layout(S, weight="weight", seed=seed, iterations=300,
                            scale=2.5 * np.sqrt(N), k=3.0 / np.sqrt(max(len(comms), 1)))
    pos = {}
    for i, c in enumerate(comms):
        sub = G.subgraph(c).to_undirected()
        lpos = nx.spring_layout(sub, seed=seed, iterations=100, scale=0.9 * np.sqrt(len(c)))
        for n in c:
            pos[n] = spos[i] + lpos[n]
    return pos


def _louvain(G, attr, seed=42):
    U = cen._undirected_sum(cen._with_weight(G, attr))
    comms = sorted(nx.community.louvain_communities(U, weight="weight", seed=seed),
                   key=lambda c: (-len(c), min(c)))
    return comms, {n: i for i, c in enumerate(comms) for n in c}


def _tr(x, nd=2):
    """Ondalik virgullu yazim: -0.72 -> '-0,72'."""
    return f"{x:.{nd}f}".replace(".", ",")


def page_data(G, n_labels=30, seed=42):
    """Dugum ve kenar listeleri (iki agirligin degerleriyle)."""
    comms, c_skor = _louvain(G, "W_abs", seed)
    _, c_sayi = _louvain(G, "W", seed)
    pos = topluluk_duzeni(G, comms, seed)
    s_in = {k: dict(G.in_degree(weight=a)) for k, a in (("skor", "W_abs"), ("sayi", "W"))}
    s_out = {k: dict(G.out_degree(weight=a)) for k, a in (("skor", "W_abs"), ("sayi", "W"))}
    top = {k: set(sorted(v, key=lambda n: (-v[n], n))[:n_labels]) for k, v in s_in.items()}
    mx = {k: max(max(v.values()), 1e-9) for k, v in s_in.items()}

    nodes = []
    for n in G.nodes:
        i = c_skor[n]
        nodes.append({
            "id": n, "x": round(float(pos[n][0] * OL), 1), "y": round(float(pos[n][1] * OL), 1),
            "color": PALET[i] if i < len(PALET) else "#c8c8c8", "short": n[2:8],
            "s_skor": round(4 + (MAX_NODE - 4) * np.sqrt(s_in["skor"][n] / mx["skor"]), 2),
            "s_sayi": round(4 + (MAX_NODE - 4) * np.sqrt(s_in["sayi"][n] / mx["sayi"]), 2),
            "l_skor": n in top["skor"], "l_sayi": n in top["sayi"],
            "title": (f"Kullanıcı: {n}\n"
                      f"Topluluk (Louvain): duygu skoru ağırlığıyla {i} | yanıt sayısı ağırlığıyla {c_sayi[n]}\n"
                      f"Aldığı yanıtlar: {s_in['sayi'][n]:.0f} yanıt | duygu skoru toplamı Σ|skor| = {s_in['skor'][n]:.2f}\n"
                      f"Yazdığı yanıtlar: {s_out['sayi'][n]:.0f} yanıt | duygu skoru toplamı Σ|skor| = {s_out['skor'][n]:.2f}"),
        })
    em = {"skor": max(d["W_abs"] for *_, d in G.edges(data=True)),
          "sayi": max(d["W"] for *_, d in G.edges(data=True))}
    edges = []
    for k, (u, v, d) in enumerate(G.edges(data=True)):
        cnt = {"neg": d["n_neg"], "pos": d["n_pos"], "neu": d["n_neu"]}
        edges.append({
            "id": k, "from": u, "to": v, "color": RENK[max(cnt, key=cnt.get)],
            "w_skor": round(0.5 + MAX_EDGE * d["W_abs"] / em["skor"], 3),
            "w_sayi": round(0.5 + MAX_EDGE * d["W"] / em["sayi"], 3),
            # Kenar uzerindeki etiket: yanit sayisi ve ortalama (isaretli) duygu skoru
            "label": f"Yanıt: {d['W']} | Duygu: {_tr(d['mean_score'])}",
            # yan panel icin ham degerler
            "n": int(d["W"]), "m": _tr(d["mean_score"]), "a": _tr(d["W_abs"]),
            "mv": round(float(d["mean_score"]), 4),
            "title": (f"{u[2:8]} → {v[2:8]}\n"
                      f"Yanıt sayısı (W): {d['W']}\n"
                      f"Ortalama duygu skoru: {_tr(d['mean_score'])} (−1 çok negatif, +1 çok pozitif)\n"
                      f"Duygu skoru toplamı (W_abs = Σ|skor|): {d['W_abs']:.2f}\n"
                      f"pozitif: {d['n_pos']} | negatif: {d['n_neg']} | nötr: {d['n_neu']}\n"
                      f"W+: {d['W_pos']:.2f} | W-: {d['W_neg']:.2f}"),
        })
    return nodes, edges


TEMPLATE = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Gdir: etkileşimli yanıt ağı (iki ağırlık)</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js"></script>
<style>
  body { margin: 0; font-family: "Segoe UI", system-ui, sans-serif; color: #191919; }
  #bar { position: fixed; top: 0; left: 0; right: 0; z-index: 10; background: #fff;
         border-bottom: 1px solid #e7e7e7; padding: 8px 14px; display: flex; gap: 10px;
         align-items: center; flex-wrap: wrap; font-size: 13px; }
  #bar b { font-size: 14px; margin-right: 6px; }
  .muted { color: #666; }
  button { font: inherit; padding: 4px 12px; border: 1px solid #c2c2c2; background: #fff;
           color: #191919; border-radius: 4px; cursor: pointer; }
  button.on { background: #191919; border-color: #191919; color: #fff; }
  .sw { display: inline-block; width: 18px; height: 3px; vertical-align: middle; margin: 0 3px 0 8px; }
  #net { position: absolute; top: 58px; bottom: 0; left: 0; right: 0; }
  div.vis-tooltip { white-space: pre-line; font-size: 12px; line-height: 1.45; max-width: 520px; }
  #err { display: none; padding: 80px 20px; text-align: center; color: #666; }
  #side { display: none; position: fixed; right: 12px; z-index: 9; width: 400px;
          max-height: calc(100vh - 140px); overflow: auto; background: #fff;
          border: 1px solid #e0e0e0; border-radius: 6px; box-shadow: 0 2px 10px rgba(0,0,0,.08);
          font-size: 12.5px; }
  #side h3 { margin: 0; padding: 10px 12px 4px; font-size: 13px; }
  #side .sub { padding: 0 12px 8px; color: #666; }
  #side table { border-collapse: collapse; width: 100%; }
  #side th, #side td { padding: 4px 8px; border-top: 1px solid #f0f0f0; text-align: left; white-space: nowrap; }
  #side th { color: #666; font-weight: 600; position: sticky; top: 0; background: #fafafa; }
  #side td.num { text-align: right; font-variant-numeric: tabular-nums; }
  #side .pill { display: inline-block; padding: 1px 8px; border-radius: 10px; background: #f2f7fd;
                color: #0b4f8a; font-weight: 600; }
</style>
</head>
<body>
<div id="bar">
  <b>Gdir: yanıt ağı</b>
  <span class="muted">Kenar kalınlığı ve düğüm büyüklüğü:</span>
  <button id="b_skor" class="on" onclick="setMode('skor')">Duygu skoru (Σ|skor|)</button>
  <button id="b_sayi" onclick="setMode('sayi')">Yanıt sayısı</button>
  <span class="muted">| Kenar etiketi:</span>
  <button id="b_lab" class="on" onclick="toggleLabels()">Açık</button>
  <span class="muted">(Yanıt = yanıt sayısı, Duygu = ortalama duygu skoru) — bir düğüme tıklayınca o kullanıcının bağlantıları ağda etiketlenir ve sağda listelenir; tüm etiketler iyice yakınlaştırınca görünür</span>
  <span class="muted">| Kenar rengi = baskın duygu:
    <span class="sw" style="background:#d62728"></span>negatif
    <span class="sw" style="background:#2ca02c"></span>pozitif
    <span class="sw" style="background:#8c8c8c"></span>nötr
    | Düğüm rengi = Louvain topluluğu | Üzerine gelince iki ağırlık da yazar</span>
</div>
<div id="net"></div>
<div id="side"></div>
<div id="err">Çizim kütüphanesi yüklenemedi. Sayfa vis-network'ü internetten (cdnjs) yüklüyor; bağlantıyı kontrol edip sayfayı yenileyin.</div>
<script>
const NODES = __NODES__;
const EDGES = __EDGES__;
let mode = "skor";
function nodeView(n) { return { id: n.id, size: n["s_" + mode], label: n["l_" + mode] ? n.short : " " }; }
function edgeView(e) { return { id: e.id, width: e["w_" + mode] }; }
// ag alani arac cubugunun altindan baslasin (cubuk ekran genisligine gore birkac satir olabilir)
function layoutTop() {
  const h = document.getElementById("bar").offsetHeight;
  document.getElementById("net").style.top = h + "px";
  document.getElementById("side").style.top = (h + 10) + "px";
}
layoutTop(); window.addEventListener("resize", layoutTop);
const NODE_BY_ID = Object.fromEntries(NODES.map(n => [n.id, n]));
const short = id => (NODE_BY_ID[id] ? NODE_BY_ID[id].short : id);
function showSide(id) {
  const rows = EDGES.filter(e => e.from === id || e.to === id)
                    .sort((a, b) => b.n - a.n || a.mv - b.mv);
  const sIn = rows.filter(e => e.to === id), sOut = rows.filter(e => e.from === id);
  const sum = a => a.reduce((t, e) => t + e.n, 0);
  let h = `<h3>Seçilen kullanıcı: ${short(id)}</h3>
    <div class="sub">${rows.length} bağlantı · aldığı ${sum(sIn)} yanıt · yazdığı ${sum(sOut)} yanıt<br>
    Duygu = o kenardaki yanıtların ortalama duygu skoru (−1 çok negatif, +1 çok pozitif)</div>
    <table><tr><th>Kenar</th><th>Etiket</th><th class="num">Σ|skor|</th></tr>`;
  for (const e of rows) {
    h += `<tr><td>${short(e.from)} → ${short(e.to)}</td>
          <td><span class="pill">Yanıt: ${e.n} | Duygu: ${e.m}</span></td>
          <td class="num">${e.a}</td></tr>`;
  }
  const side = document.getElementById("side");
  side.innerHTML = h + "</table>"; side.style.display = "block"; side.scrollTop = 0;
}
if (typeof vis === "undefined") {
  document.getElementById("err").style.display = "block";
} else {
  var nodes = new vis.DataSet(NODES.map(n => Object.assign(
      { x: n.x, y: n.y, color: n.color, title: n.title, shape: "dot", physics: false }, nodeView(n))));
  var edges = new vis.DataSet(EDGES.map(e => Object.assign(
      { from: e.from, to: e.to, color: e.color, title: e.title, arrows: "to", label: e.label }, edgeView(e))));
  var network = new vis.Network(document.getElementById("net"), { nodes: nodes, edges: edges }, {
    physics: false,
    interaction: { hover: true, tooltipDelay: 80, navigationButtons: true },
    edges: { arrows: { to: { enabled: true, scaleFactor: 0.4 } }, smooth: false, selectionWidth: 3,
             font: { size: 5, color: "#0b4f8a", face: "Segoe UI", background: "#f2f7fd",
                     strokeWidth: 0, align: "horizontal" },
             // etiketler ekranda 12 pikselden kucuk kalacaksa cizilmez: ancak yeterince
             // yakinlasinca gorunur, uzaktan bakinca ag okunur kalir
             scaling: { label: { enabled: false, drawThreshold: 12, maxVisible: 40 } } },
    nodes: { font: { size: 22, strokeWidth: 4, strokeColor: "#ffffff" }, borderWidth: 0.5 }
  });
  network.once("afterDrawing", () => network.fit());
  // Bir dugume tiklaninca: yalniz o kullanicinin kenar etiketleri, buyuk ve okunur
  network.on("selectNode", p => focusOn(p.nodes[0]));
  network.on("deselectNode", () => {
    focusNode = null; edges.update(labelState());
    document.getElementById("side").style.display = "none";
    nodes.update(NODES.map(n => Object.assign({ color: n.color }, nodeView(n))));   // geri yukle
  });
}
if (location.hash === "#sayi") setMode("sayi");   // adres sonuna #sayi: yanit sayisi gorunumuyle ac
let labelsOn = true, focusNode = null, focusSet = new Set();
const DIM_NODE = "rgba(200,200,200,0.12)", DIM_EDGE = "rgba(200,200,200,0.10)";
// Bos etiket ("") vis-network'te etiketi silmiyor; gizlenecek etiket cok kucuk yazilir
// ve ekranda 12 pikselin altinda kaldigi icin cizilmez.
const HIDE = 0.01;
function alpha(hex, a) {
  const v = parseInt(hex.slice(1), 16);
  return `rgba(${(v >> 16) & 255},${(v >> 8) & 255},${v & 255},${a})`;
}
function labelState() {
  return EDGES.map(e => {
    if (focusNode !== null) {
      const on = focusSet.has(e.id);
      return { id: e.id, label: e.label, font: { size: on ? 6 : HIDE },
               color: on ? e.color : DIM_EDGE };
    }
    return { id: e.id, label: e.label, font: { size: labelsOn ? 5 : HIDE }, color: e.color };
  });
}
function focusOn(id) {
  focusNode = id;
  focusSet = new Set(network.getConnectedEdges(id));
  const near = new Set(network.getConnectedNodes(id)); near.add(id);
  // ilgisiz dugum ve kenarlari soluklastir: etiketler ve komsular okunur kalsin
  // komsular yari saydam (etiketler alttan gorunsun), digerleri soluk ve etiketsiz
  nodes.update(NODES.map(n => near.has(n.id)
      ? { id: n.id, color: alpha(n.color, 0.45) }
      : { id: n.id, color: DIM_NODE, label: " " }));
  edges.update(labelState());
  showSide(id);
  network.focus(id, { scale: Math.max(network.getScale(), 3.2), animation: { duration: 400 } });
}
function toggleLabels() {
  labelsOn = !labelsOn;
  const b = document.getElementById("b_lab");
  b.className = labelsOn ? "on" : ""; b.textContent = labelsOn ? "Açık" : "Kapalı";
  if (typeof vis === "undefined") return;
  edges.update(labelState());
}
function setMode(m) {
  mode = m;
  document.getElementById("b_skor").className = m === "skor" ? "on" : "";
  document.getElementById("b_sayi").className = m === "sayi" ? "on" : "";
  if (typeof vis === "undefined") return;
  nodes.update(NODES.map(nodeView));
  edges.update(EDGES.map(edgeView));
}
</script>
</body>
</html>
"""


def write_gdir_html(G, path, n_labels=30, seed=42):
    nodes, edges = page_data(G, n_labels, seed)
    html = (TEMPLATE.replace("__NODES__", json.dumps(nodes, ensure_ascii=False))
                    .replace("__EDGES__", json.dumps(edges, ensure_ascii=False)))
    Path(path).write_text(html, encoding="utf-8")
    return path
