# =============================================================================
# buat_graph.py — Graph dari referensi yang sudah diekstrak
#
#   python buat_graph.py --ref hasil_referensi/referensi_long.csv
#
# Tiga graph (semua juga disimpan sebagai .graphml untuk Gephi / VOSviewer):
#   1. graph_sitasi        : jurnal koleksi -> referensi yang dikutip (graph berarah)
#   2. graph_kosisasi      : CO-CITATION. Dua referensi A dan B terhubung jika
#                            dikutip BERSAMA oleh jurnal koleksi yang sama.
#                            bobot = berapa jurnal koleksi yang mengutip keduanya.
#   3. graph_kopling       : BIBLIOGRAPHIC COUPLING. Dua jurnal koleksi terhubung
#                            jika mengutip referensi yang sama. bobot = jumlah referensi sama.
# Plus tabel: referensi_terbanyak_dikutip.csv, edges_*.csv, ringkasan_graph.txt
# =============================================================================
import argparse
import csv
import itertools
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx


def label(t, n=38):
    t = (t or "").strip()
    return t if len(t) <= n else t[: n - 1] + "…"


def gambar(G, path, judul, top, size_attr="size", node_color=None, seed=7):
    """Gambar hanya `top` node dengan derajat (berbobot) tertinggi supaya terbaca."""
    if G.number_of_nodes() == 0:
        return
    deg = dict(G.degree(weight="weight"))
    keep = sorted(deg, key=deg.get, reverse=True)[:top]
    H = G.subgraph(keep).copy()
    pos = nx.spring_layout(H, seed=seed, k=1.6 / max(1, len(H)) ** 0.5, weight="weight")
    fig, ax = plt.subplots(figsize=(14, 10))
    sizes = [120 + 60 * H.nodes[n].get(size_attr, 1) for n in H]
    colors = [node_color(H.nodes[n]) if node_color else "#4C78A8" for n in H]
    ws = [H[u][v].get("weight", 1) for u, v in H.edges]
    wmax = max(ws) if ws else 1
    nx.draw_networkx_edges(H, pos, ax=ax, width=[0.4 + 3.0 * w / wmax for w in ws],
                           alpha=0.35, edge_color="#888888",
                           **({"arrows": True, "arrowsize": 8} if H.is_directed() else {"arrows": False}))
    nx.draw_networkx_nodes(H, pos, ax=ax, node_size=sizes, node_color=colors,
                           edgecolors="white", linewidths=0.8)
    nx.draw_networkx_labels(H, pos, ax=ax, labels={n: H.nodes[n].get("label", n) for n in H},
                            font_size=6.5)
    ax.set_title(f"{judul}  (menampilkan {len(H)} dari {G.number_of_nodes()} node)", fontsize=12)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="hasil_referensi/referensi_long.csv")
    ap.add_argument("--out", default="hasil_graph")
    ap.add_argument("--min-kosisasi", type=int, default=2,
                    help="co-citation minimal dikutip bersama oleh N jurnal (bawaan 2)")
    ap.add_argument("--min-dikutip", type=int, default=2,
                    help="referensi baru masuk graph co-citation jika dikutip >= N jurnal (bawaan 2)")
    ap.add_argument("--top", type=int, default=60, help="jumlah node yang digambar di PNG")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(exist_ok=True)

    with open(a.ref, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("referensi_long.csv kosong — jalankan ekstrak_referensi.py dulu.")

    refs_of = defaultdict(set)      # jurnal -> himpunan id referensi
    meta_paper, meta_ref = {}, {}
    for r in rows:
        refs_of[r["paper_id"]].add(r["ref_id"])
        meta_paper[r["paper_id"]] = (r["paper_title"], r["paper_year"])
        m = meta_ref.setdefault(r["ref_id"], {"title": "", "year": "", "doi": ""})
        for k, src in (("title", "ref_title"), ("year", "ref_year"), ("doi", "ref_doi")):
            if not m[k] and r[src]:
                m[k] = r[src]
    cited_by = Counter()
    for ps in refs_of.values():
        cited_by.update(ps)

    # --- 1. graph sitasi (berarah) ------------------------------------------
    G1 = nx.DiGraph()
    for p, (t, y) in meta_paper.items():
        G1.add_node(p, kind="jurnal", label=label(t), title=t, year=y, size=3)
    for p, rs in refs_of.items():
        for rid in rs:
            if rid not in G1:
                m = meta_ref[rid]
                G1.add_node(rid, kind="referensi", label=label(m["title"] or rid),
                            title=m["title"], year=m["year"], size=cited_by[rid])
            G1.add_edge(p, rid, weight=1)
    # hanya referensi yang dikutip >= min-dikutip yang digambar (graph lengkap tetap di graphml)
    G1v = G1.copy()
    G1v.remove_nodes_from([n for n, d in G1.nodes(data=True)
                           if d["kind"] == "referensi" and cited_by[n] < a.min_dikutip])
    nx.write_graphml(G1, out / "graph_sitasi.graphml")
    gambar(G1v, out / "graph_sitasi.png", "Graph sitasi: jurnal (oranye) → referensi (biru)",
           a.top, node_color=lambda d: "#F58518" if d["kind"] == "jurnal" else "#4C78A8")

    # --- 2. co-citation -------------------------------------------------------
    co = Counter()
    for p, rs in refs_of.items():
        pool = sorted(r for r in rs if cited_by[r] >= a.min_dikutip)
        for x, y in itertools.combinations(pool, 2):
            co[(x, y)] += 1
    G2 = nx.Graph()
    for (x, y), w in co.items():
        if w >= a.min_kosisasi:
            for n in (x, y):
                if n not in G2:
                    m = meta_ref[n]
                    G2.add_node(n, label=label(m["title"] or n), title=m["title"],
                                year=m["year"], size=cited_by[n])
            G2.add_edge(x, y, weight=w)
    nx.write_graphml(G2, out / "graph_kosisasi.graphml")
    with open(out / "edges_kosisasi.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ref_A", "judul_A", "ref_B", "judul_B", "dikutip_bersama_oleh_n_jurnal"])
        for (x, y), c in co.most_common():
            if c >= a.min_kosisasi:
                w.writerow([x, meta_ref[x]["title"], y, meta_ref[y]["title"], c])
    gambar(G2, out / "graph_kosisasi.png", "Graph co-citation (ko-sitasi) antar referensi", a.top)

    # --- 3. bibliographic coupling -------------------------------------------
    G3 = nx.Graph()
    for p, (t, y) in meta_paper.items():
        G3.add_node(p, label=label(t), title=t, year=y, size=len(refs_of[p]) / 10)
    for p, q in itertools.combinations(sorted(refs_of), 2):
        sh = len(refs_of[p] & refs_of[q])
        if sh:
            G3.add_edge(p, q, weight=sh)
    nx.write_graphml(G3, out / "graph_kopling.graphml")
    with open(out / "edges_kopling.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["jurnal_A", "jurnal_B", "jumlah_referensi_sama"])
        for u, v, d in sorted(G3.edges(data=True), key=lambda e: -e[2]["weight"]):
            w.writerow([u, v, d["weight"]])
    gambar(G3, out / "graph_kopling.png", "Graph bibliographic coupling antar jurnal koleksi",
           a.top, node_color=lambda d: "#F58518")

    # --- tabel referensi paling banyak dikutip ---------------------------------
    with open(out / "referensi_terbanyak_dikutip.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ref_id", "judul", "tahun", "dikutip_oleh_n_jurnal"])
        for rid, c in cited_by.most_common(200):
            w.writerow([rid, meta_ref[rid]["title"], meta_ref[rid]["year"], c])

    ring = [
        f"Jurnal koleksi dengan referensi : {len(refs_of)}",
        f"Referensi unik                  : {len(cited_by)}",
        f"Referensi dikutip >= {a.min_dikutip} jurnal    : {sum(1 for c in cited_by.values() if c >= a.min_dikutip)}",
        f"Graph sitasi   : {G1.number_of_nodes()} node, {G1.number_of_edges()} edge",
        f"Graph co-citation (bobot>={a.min_kosisasi}): {G2.number_of_nodes()} node, {G2.number_of_edges()} edge",
        f"Graph coupling : {G3.number_of_nodes()} node, {G3.number_of_edges()} edge",
    ]
    (out / "ringkasan_graph.txt").write_text("\n".join(ring), encoding="utf-8")
    print("\n".join(ring))
    print(f"\nHasil di folder: {out}/")


if __name__ == "__main__":
    main()
