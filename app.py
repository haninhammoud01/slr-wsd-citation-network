# =============================================================================
# app.py — Dashboard web (Streamlit) untuk hasil SLR topik WSD
#
#   pip install streamlit plotly pandas networkx
#   streamlit run app.py
#
# Membaca:  hasil_slr/hasil_gabungan.csv      (hasil crawling)
#           hasil_referensi/referensi_long.csv (hasil ekstrak_referensi.py)
# Graph dihitung ulang langsung dari data, jadi ambang (threshold) bisa diubah via slider.
# =============================================================================
import itertools
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="SLR WSD — Peta Sitasi", layout="wide")

PALET = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2",
         "#B279A2", "#EECA3B", "#9D755D", "#BAB0AC", "#FF9DA6"]


# ------------------------------------------------------------------ data -----
@st.cache_data(show_spinner=False)
def baca_csv(path_or_file):
    return pd.read_csv(path_or_file, encoding="utf-8-sig", dtype=str).fillna("")


def potong(t, n=60):
    t = str(t)
    return t if len(t) <= n else t[: n - 1] + "…"


@st.cache_data(show_spinner="Menghitung graph…")
def bangun(ref_df: pd.DataFrame, min_dikutip: int, min_ko: int):
    refs_of = defaultdict(set)
    meta_ref, meta_paper = {}, {}
    for r in ref_df.itertuples(index=False):
        refs_of[r.paper_id].add(r.ref_id)
        meta_paper[r.paper_id] = (r.paper_title, r.paper_year)
        m = meta_ref.setdefault(r.ref_id, {"title": "", "year": "", "doi": ""})
        if not m["title"] and r.ref_title:
            m["title"] = r.ref_title
        if not m["year"] and r.ref_year:
            m["year"] = r.ref_year
        if not m["doi"] and r.ref_doi:
            m["doi"] = r.ref_doi
    cited = Counter()
    for s in refs_of.values():
        cited.update(s)

    co = Counter()
    for rs in refs_of.values():
        pool = sorted(x for x in rs if cited[x] >= min_dikutip)
        for a, b in itertools.combinations(pool, 2):
            co[(a, b)] += 1
    G = nx.Graph()
    for (a, b), w in co.items():
        if w >= min_ko:
            for n in (a, b):
                if n not in G:
                    G.add_node(n, **meta_ref[n], cited=cited[n])
            G.add_edge(a, b, weight=w)

    # kopling bibliografi antar jurnal
    K = nx.Graph()
    for p, (t, y) in meta_paper.items():
        K.add_node(p, title=t, year=y, n_ref=len(refs_of[p]))
    pl = sorted(refs_of)
    for a, b in itertools.combinations(pl, 2):
        sh = len(refs_of[a] & refs_of[b])
        if sh:
            K.add_edge(a, b, weight=sh)
    return G, K, cited, meta_ref, meta_paper


def klaster(G):
    if G.number_of_nodes() == 0:
        return {}
    comms = nx.community.louvain_communities(G, weight="weight", seed=7)
    comms = sorted(comms, key=len, reverse=True)
    return {n: i for i, c in enumerate(comms) for n in c}


def gambar(G, top, ukuran, hover, warna_map, judul_label=True):
    deg = dict(G.degree(weight="weight"))
    keep = sorted(deg, key=deg.get, reverse=True)[:top]
    H = G.subgraph(keep)
    if H.number_of_nodes() == 0:
        return None
    pos = nx.spring_layout(H, seed=7, weight="weight", k=2.2 / max(1, len(H)) ** 0.5)
    ex, ey = [], []
    for u, v in H.edges:
        ex += [pos[u][0], pos[v][0], None]
        ey += [pos[u][1], pos[v][1], None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", hoverinfo="skip",
                             line=dict(width=0.6, color="rgba(150,150,150,0.35)")))
    nodes = list(H.nodes)
    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes],
        mode="markers+text" if judul_label else "markers",
        text=[potong(H.nodes[n].get("title", n), 28) for n in nodes],
        textposition="top center", textfont=dict(size=9),
        hovertext=[hover(n, H.nodes[n]) for n in nodes], hoverinfo="text",
        marker=dict(size=[ukuran(H.nodes[n]) for n in nodes],
                    color=[warna_map(n) for n in nodes],
                    line=dict(width=1, color="white"), opacity=0.92)))
    fig.update_layout(showlegend=False, height=720, margin=dict(l=0, r=0, t=10, b=0),
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      plot_bgcolor="rgba(0,0,0,0)")
    return fig


# --------------------------------------------------------------- sidebar -----
st.sidebar.title("SLR WSD")
st.sidebar.caption("Word Sense Disambiguation — Simplified Lesk + KBBI")
p_paper = st.sidebar.text_input("CSV hasil crawling", "hasil_slr/hasil_gabungan.csv")
p_ref = st.sidebar.text_input("CSV referensi", "hasil_referensi/referensi_long.csv")
up_ref = st.sidebar.file_uploader("…atau unggah referensi_long.csv", type="csv")

if up_ref is not None:
    ref_df = baca_csv(up_ref)
elif Path(p_ref).exists():
    ref_df = baca_csv(p_ref)
else:
    st.error(f"File tidak ditemukan: {p_ref}. Jalankan ekstrak_referensi.py dulu, atau unggah filenya.")
    st.stop()
paper_df = baca_csv(p_paper) if Path(p_paper).exists() else pd.DataFrame()

st.sidebar.markdown("---")
st.sidebar.subheader("Pengaturan graph")
min_dikutip = st.sidebar.slider("Referensi dikutip minimal oleh … jurnal", 1, 50, 5)
min_ko = st.sidebar.slider("Ko-sitasi minimal (dikutip bersama oleh … jurnal)", 1, 50, 5)
min_k = st.sidebar.slider("Kopling: referensi sama minimal", 1, 60, 10)
top_n = st.sidebar.slider("Jumlah node ditampilkan", 10, 200, 60, step=5)
tampil_label = st.sidebar.checkbox("Tampilkan judul di node", True)

G, K, cited, meta_ref, meta_paper = bangun(ref_df, min_dikutip, min_ko)

st.title("Peta Sitasi Literatur WSD")
with st.expander("Apa itu ko-sitasi dan kopling bibliografis?"):
    st.markdown("""
**Ko-sitasi (co-citation):** referensi A dan B *dikutip bersama* oleh paper C. Makin banyak paper yang
mengutip keduanya, makin kuat hubungannya, dan ini menunjukkan **fondasi / klaster pengetahuan** bidang.

**Kopling bibliografis:** dua jurnal terhubung karena *mengutip referensi yang sama*, dan ini menunjukkan
**kelompok penelitian yang topiknya mirip**.

**Jaringan sitasi:** jurnal koleksi (oranye) menunjuk ke referensi yang dikutipnya (biru).
Node besar = sering dikutip.
""")

tabs = st.tabs(["Ringkasan", "Peta Ko-sitasi", "Jaringan Sitasi", "Kopling Bibliografis", "Tabel"])

# -------------------------------------------------------------- ringkasan ----
with tabs[0]:
    c = st.columns(5)
    c[0].metric("Jurnal hasil crawling", len(paper_df) if len(paper_df) else "—")
    c[1].metric("Jurnal dgn referensi", len(meta_paper))
    c[2].metric("Referensi unik", f"{len(cited):,}")
    c[3].metric("Pasangan sitasi", f"{len(ref_df):,}")
    c[4].metric("Pasangan ko-sitasi (ambang)", f"{G.number_of_edges():,}")
    a, b = st.columns(2)
    if len(paper_df) and "year" in paper_df:
        per_th = paper_df[paper_df["year"] != ""].groupby("year").size().reset_index(name="jumlah")
        f = go.Figure(go.Bar(x=per_th["year"], y=per_th["jumlah"], marker_color=PALET[0]))
        f.update_layout(title="Jurnal per tahun terbit", height=330, margin=dict(t=40, b=10))
        a.plotly_chart(f, width="stretch")
    jml = ref_df.groupby("paper_id").size()
    f2 = go.Figure(go.Histogram(x=jml, nbinsx=40, marker_color=PALET[1]))
    f2.update_layout(title="Sebaran jumlah referensi per jurnal", height=330, margin=dict(t=40, b=10))
    b.plotly_chart(f2, width="stretch")
    st.subheader("Referensi paling sering dikutip")
    n = st.slider("Tampilkan top …", 10, 50, 20, key="topref")
    tt = pd.DataFrame([{"judul": meta_ref[r]["title"] or r, "tahun": meta_ref[r]["year"], "n": c_}
                       for r, c_ in cited.most_common(n)])
    f3 = go.Figure(go.Bar(x=tt["n"][::-1], y=[potong(x, 80) for x in tt["judul"][::-1]],
                          orientation="h", marker_color=PALET[2],
                          hovertext=[f"{j} ({t})" for j, t in zip(tt["judul"][::-1], tt["tahun"][::-1])]))
    f3.update_layout(height=max(380, 22 * n), margin=dict(l=0, r=10, t=10, b=10),
                     xaxis_title="dikutip oleh … jurnal")
    st.plotly_chart(f3, width="stretch")

# ---------------------------------------------------------- peta ko-sitasi ----
with tabs[1]:
    st.caption("Dua referensi terhubung bila dikutip BERSAMA oleh jurnal yang sama. "
               "Ukuran node = jumlah jurnal pengutip. Warna = klaster (Louvain). Hover untuk detail.")
    if G.number_of_nodes() == 0:
        st.warning("Tidak ada pasangan yang lolos ambang. Turunkan slider di sidebar.")
    else:
        kl = klaster(G)
        fig = gambar(
            G, top_n, lambda d: 10 + 2.2 * d["cited"] ** 0.7,
            lambda n, d: (f"<b>{d['title'] or n}</b><br>{d['year']} · dikutip {d['cited']} jurnal"
                          f"<br>klaster {kl.get(n, 0) + 1}<br>{d['doi']}"),
            lambda n: PALET[kl.get(n, 0) % len(PALET)], tampil_label)
        st.plotly_chart(fig, width="stretch")
        st.write(f"**{G.number_of_nodes()} node, {G.number_of_edges()} garis**, "
                 f"{len(set(kl.values()))} klaster.")
        st.subheader("Isi tiap klaster")
        for i in sorted(set(kl.values()))[:8]:
            anggota = sorted([n for n in G if kl[n] == i], key=lambda n: -G.nodes[n]["cited"])
            with st.expander(f"Klaster {i + 1} — {len(anggota)} referensi"):
                for n in anggota[:6]:
                    st.write(f"• {G.nodes[n]['title'] or n} ({G.nodes[n]['year']}), dikutip {G.nodes[n]['cited']}×")

# --------------------------------------------------------- jaringan sitasi ----
with tabs[2]:
    st.caption("Jurnal koleksi (oranye) → referensi yang dikutipnya (biru/hijau). "
               "Node biru besar = referensi yang banyak dikutip.")
    judul_paper = {p: potong(meta_paper[p][0], 90) for p in meta_paper}
    pilih = st.selectbox("Fokus pada", ["Seluruh koleksi (referensi teratas)"] +
                         [f"{judul_paper[p]}  [{p}]" for p in sorted(meta_paper, key=lambda x: meta_paper[x][0])])
    refs_of = ref_df.groupby("paper_id")["ref_id"].apply(set).to_dict()
    S = nx.Graph()
    if pilih.startswith("Seluruh"):
        top_refs = [r for r, c_ in cited.most_common() if c_ >= min_dikutip][:top_n]
        tr = set(top_refs)
        pap = sorted(refs_of, key=lambda p: -len(refs_of[p] & tr))[:150]
        for r in top_refs:
            S.add_node(r, kind="ref", title=meta_ref[r]["title"] or r, year=meta_ref[r]["year"],
                       cited=cited[r], doi=meta_ref[r]["doi"])
        for p in pap:
            S.add_node(p, kind="paper", title=meta_paper[p][0], year=meta_paper[p][1], cited=0, doi=p)
            for r in refs_of[p] & tr:
                S.add_edge(p, r, weight=1)
    else:
        p = pilih.rsplit("[", 1)[1].rstrip("]")
        S.add_node(p, kind="paper", title=meta_paper[p][0], year=meta_paper[p][1], cited=0, doi=p)
        for r in refs_of.get(p, []):
            S.add_node(r, kind="ref", title=meta_ref[r]["title"] or r, year=meta_ref[r]["year"],
                       cited=cited[r], doi=meta_ref[r]["doi"])
            S.add_edge(p, r, weight=1)
    if S.number_of_nodes() == 0:
        st.warning("Tidak ada node. Turunkan 'dikutip minimal' di sidebar.")
    else:
        fig = gambar(
            S, max(top_n * 3, 120) if not pilih.startswith("Seluruh") else 400,
            lambda d: 16 if d["kind"] == "paper" else 8 + 2.0 * d["cited"] ** 0.6,
            lambda n, d: (f"<b>{d['title']}</b><br>{'JURNAL KOLEKSI' if d['kind'] == 'paper' else 'REFERENSI'}"
                          f" · {d['year']}" + (f" · dikutip {d['cited']} jurnal" if d["kind"] == "ref" else "")
                          + f"<br>{d['doi']}"),
            lambda n: "#F58518" if S.nodes[n]["kind"] == "paper" else "#4C78A8",
            tampil_label and not pilih.startswith("Seluruh") or tampil_label and S.number_of_nodes() < 80)
        st.plotly_chart(fig, width="stretch")
        np_ = sum(1 for n in S if S.nodes[n]["kind"] == "paper")
        st.write(f"**{np_} jurnal, {S.number_of_nodes() - np_} referensi, {S.number_of_edges()} garis sitasi.**")

# ---------------------------------------------------- kopling bibliografis ----
with tabs[3]:
    st.caption("Dua jurnal terhubung bila mengutip referensi yang sama (bobot = jumlah referensi sama). "
               "Warna = klaster penelitian.")
    K2 = nx.Graph((u, v, d) for u, v, d in K.edges(data=True) if d["weight"] >= min_k)
    for n in K2:
        K2.nodes[n].update(K.nodes[n])
    if K2.number_of_nodes() == 0:
        st.warning("Tidak ada pasangan lolos ambang. Turunkan 'Kopling: referensi sama minimal'.")
    else:
        kk = klaster(K2)
        fig = gambar(
            K2, top_n, lambda d: 8 + 0.35 * d.get("n_ref", 10),
            lambda n, d: f"<b>{d.get('title', n)}</b><br>{d.get('year', '')} · {d.get('n_ref', 0)} referensi"
                         f"<br>klaster {kk.get(n, 0) + 1}<br>{n}",
            lambda n: PALET[kk.get(n, 0) % len(PALET)], tampil_label)
        st.plotly_chart(fig, width="stretch")
        st.write(f"**{K2.number_of_nodes()} jurnal, {K2.number_of_edges()} garis**, "
                 f"{len(set(kk.values()))} klaster.")

# ------------------------------------------------------------------ tabel ----
with tabs[4]:
    sub = st.tabs(["Jurnal", "Referensi", "Pasangan ko-sitasi", "Pasangan kopling", "Semua sitasi"])

    def tampil(df, nama, cari=True):
        q = st.text_input("Cari", key="q_" + nama) if cari else ""
        if q:
            m = df.astype(str).apply(lambda col: col.str.contains(q, case=False, regex=False)).any(axis=1)
            df = df[m]
        st.caption(f"{len(df):,} baris")
        st.dataframe(df, width="stretch", height=520)
        st.download_button("Unduh CSV", df.to_csv(index=False).encode("utf-8-sig"), nama + ".csv",
                           key="dl_" + nama)

    with sub[0]:
        if paper_df.empty:
            st.info("hasil_gabungan.csv tidak ditemukan di path sidebar.")
        else:
            cols = [c for c in ["year", "title", "authors", "journal", "doi", "doc_type", "abstract"] if c in paper_df]
            jr = paper_df[cols].copy()
            jr["jumlah_referensi"] = jr["doi"].str.lower().map(ref_df.groupby("paper_id").size()).fillna(0).astype(int)
            tampil(jr, "daftar_jurnal")
    with sub[1]:
        tampil(pd.DataFrame([{"judul": meta_ref[r]["title"], "tahun": meta_ref[r]["year"],
                              "doi": meta_ref[r]["doi"], "dikutip_oleh_n_jurnal": c_}
                             for r, c_ in cited.most_common()]), "referensi_terbanyak")
    with sub[2]:
        pas = sorted(G.edges(data=True), key=lambda e: -e[2]["weight"])
        tampil(pd.DataFrame([{"referensi_A": meta_ref[a_]["title"] or a_, "referensi_B": meta_ref[b_]["title"] or b_,
                              "dikutip_bersama_oleh_n_jurnal": d["weight"]} for a_, b_, d in pas]), "pasangan_kosisasi")
    with sub[3]:
        pas = sorted(K.edges(data=True), key=lambda e: -e[2]["weight"])[:20000]
        tampil(pd.DataFrame([{"jurnal_A": K.nodes[a_]["title"], "jurnal_B": K.nodes[b_]["title"],
                              "referensi_sama": d["weight"]} for a_, b_, d in pas]), "pasangan_kopling")
    with sub[4]:
        tampil(ref_df.drop(columns=["ref_raw"], errors="ignore"), "semua_sitasi")
