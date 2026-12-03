# =============================================================================
# app.py - Dashboard analisis bibliometrik (Streamlit) untuk SLR topik WSD
#
#   pip install streamlit plotly pandas networkx
#   streamlit run app.py
#
# Membaca:  hasil_slr/hasil_gabungan.csv       (hasil crawling Scopus)
#           hasil_referensi/referensi_long.csv  (hasil ekstrak_referensi.py)
# Semua graph dihitung langsung dari data, sehingga ambang dapat diubah lewat slider.
# =============================================================================
import itertools
import math
from datetime import date
import re
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Analisis Bibliometrik WSD", layout="wide",
                   initial_sidebar_state="expanded")

# ----------------------------------------------------------------- tampilan --
NAVY, INK, MUTED, RULE, PANEL = "#14233C", "#1B2430", "#5B6B82", "#DDE3EC", "#F6F8FB"
PALET = ["#2F5D8A", "#D1603D", "#3C8D6E", "#8E5EA2", "#C9A227", "#4AA3B5", "#8C6A4F", "#6B7B8C"]
FONT = "Inter, Segoe UI, Helvetica, Arial, sans-serif"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"] {{ font-family: 'Inter', 'Segoe UI', sans-serif; }}
h1, h2, h3, h4 {{ font-family: 'Source Serif 4', Georgia, serif !important; color: {NAVY}; letter-spacing: -0.01em; }}
.block-container {{ padding-top: 2.2rem; max-width: 1320px; }}
.hero {{ border-bottom: 2px solid {NAVY}; padding-bottom: 16px; margin-bottom: 20px; }}
.hero .kicker {{ font-size: 12px; letter-spacing: .16em; text-transform: uppercase; color: {MUTED}; font-weight: 600; }}
.hero .judul {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 2.15rem; font-weight: 700;
               color: {NAVY}; line-height: 1.2; margin: 6px 0 8px; }}
.hero .sub {{ color: #44546A; max-width: 920px; font-size: 15px; line-height: 1.55; margin: 0; }}
[data-testid="stMetric"] {{ background: {PANEL}; border: 1px solid {RULE}; border-radius: 10px; padding: 14px 18px; }}
[data-testid="stMetricLabel"] p {{ font-size: 11.5px; text-transform: uppercase; letter-spacing: .07em; color: {MUTED}; font-weight: 600; }}
[data-testid="stMetricValue"] {{ font-family: 'Source Serif 4', Georgia, serif; color: {NAVY}; font-weight: 600; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {RULE}; }}
.stTabs [data-baseweb="tab"] {{ height: 46px; padding: 0 18px; font-weight: 600; color: #44546A; }}
.stTabs [aria-selected="true"] {{ color: {NAVY}; }}
.catatan {{ background: {PANEL}; border-left: 3px solid {NAVY}; padding: 12px 16px; border-radius: 0 8px 8px 0;
           color: #2B394F; font-size: 14px; line-height: 1.6; margin: 6px 0 16px; }}
.catatan b {{ color: {NAVY}; }}
.sumber {{ color: {MUTED}; font-size: 12px; margin-top: 28px; border-top: 1px solid {RULE}; padding-top: 12px; line-height: 1.6; }}
section[data-testid="stSidebar"] {{ background: {PANEL}; border-right: 1px solid {RULE}; }}
section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {{ font-size: 1.05rem; }}
#MainMenu, footer {{ visibility: hidden; }}
</style>
""", unsafe_allow_html=True)

PLOT_CFG = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 3, "filename": "graph_sitasi"},
            "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

STOP = set("""a an the of for and in on with using to based from by is as at via toward towards approach approaches
model models system systems task tasks study analysis new novel method methods improved improving
word words sense senses disambiguation wsd semantic language languages text natural processing
into its their our we are be can how what when more than between over under use used large
""".split())


def potong(t, n=60):
    t = str(t)
    return t if len(t) <= n else t[: n - 3] + "..."


def tata(fig, tinggi=330, judul=None):
    fig.update_layout(height=tinggi, title=dict(text=judul, font=dict(size=15, color=NAVY)) if judul else None,
                      margin=dict(l=10, r=10, t=44 if judul else 10, b=10), font=dict(family=FONT, color=INK),
                      plot_bgcolor="white", paper_bgcolor="white")
    fig.update_xaxes(showgrid=False, linecolor=RULE, ticks="outside", tickcolor=RULE)
    fig.update_yaxes(gridcolor="#EDF0F5", zeroline=False)
    return fig


# --------------------------------------------------------------------- data ---
@st.cache_data(show_spinner=False)
def baca_csv(path_or_file):
    return pd.read_csv(path_or_file, encoding="utf-8-sig", dtype=str).fillna("")


@st.cache_data(show_spinner="Menghitung jaringan...")
def dasar(ref_df: pd.DataFrame):
    refs_of = defaultdict(set)
    meta_ref, meta_paper = {}, {}
    for r in ref_df.itertuples(index=False):
        refs_of[r.paper_id].add(r.ref_id)
        meta_paper[r.paper_id] = (r.paper_title, r.paper_year)
        m = meta_ref.setdefault(r.ref_id, {"title": "", "year": "", "doi": ""})
        for k, v in (("title", r.ref_title), ("year", r.ref_year), ("doi", r.ref_doi)):
            if not m[k] and v:
                m[k] = v
    cited = Counter()
    for s_ in refs_of.values():
        cited.update(s_)
    K = nx.Graph()
    for p, (t, y) in meta_paper.items():
        K.add_node(p, title=t, year=y, n_ref=len(refs_of[p]))
    for a_, b_ in itertools.combinations(sorted(refs_of), 2):
        sh = len(refs_of[a_] & refs_of[b_])
        if sh:
            K.add_edge(a_, b_, weight=sh)
    return K, cited, meta_ref, meta_paper, dict(refs_of)


@st.cache_data(show_spinner=False)
def kosit(ref_df: pd.DataFrame, min_dikutip: int, min_ko: int):
    _, cited, meta_ref, _, refs_of = dasar(ref_df)
    co = Counter()
    for rs in refs_of.values():
        pool = sorted(x for x in rs if cited[x] >= min_dikutip)
        for a_, b_ in itertools.combinations(pool, 2):
            co[(a_, b_)] += 1
    G = nx.Graph()
    for (a_, b_), w in co.items():
        if w >= min_ko:
            for n in (a_, b_):
                if n not in G:
                    G.add_node(n, **meta_ref[n], cited=cited[n])
            G.add_edge(a_, b_, weight=w)
    return G


def bangun(ref_df, min_dikutip, min_ko):
    K, cited, meta_ref, meta_paper, refs_of = dasar(ref_df)
    return kosit(ref_df, min_dikutip, min_ko), K, cited, meta_ref, meta_paper, refs_of


def klaster(G):
    if G.number_of_nodes() == 0:
        return {}
    comms = sorted(nx.community.louvain_communities(G, weight="weight", seed=7), key=len, reverse=True)
    return {n: i for i, c in enumerate(comms) for n in c}


def metrik(G, kl):
    """Degree, weighted degree, betweenness (node) serta modularity dan density (graf)."""
    if G.number_of_nodes() == 0:
        return {}, {}
    n = G.number_of_nodes()
    bt = nx.betweenness_centrality(G, k=min(150, n), seed=7) if n > 150 else nx.betweenness_centrality(G)
    node = {"bt": bt, "wd": dict(G.degree(weight="weight")), "dg": dict(G.degree())}
    comms = [{x for x, c in kl.items() if c == i} for i in sorted(set(kl.values()))]
    graf = {"modularity": nx.community.modularity(G, comms, weight="weight"),
            "density": nx.density(G), "klaster": len(comms)}
    return node, graf


def peringkat(G, m, kl, nm, judul_kol, kunci_n, n=20):
    rows = []
    for i, x in enumerate(sorted(G, key=lambda v: -m["wd"][v])[:n], 1):
        d = G.nodes[x]
        rows.append({"Peringkat": i, judul_kol: d.get("title") or x, "Tahun": d.get("year", ""),
                     kunci_n[0]: d.get(kunci_n[1], ""), "Total bobot": m["wd"][x], "Jumlah mitra": m["dg"][x],
                     "Betweenness": round(m["bt"][x], 4), "Klaster": nm.get(kl.get(x), "")})
    return pd.DataFrame(rows)


def token(t):
    return [w for w in re.findall(r"[a-z]{3,}", (t or "").lower()) if w not in STOP]


def kata_kunci(kl, judul_of, n=3):
    """Kata kunci tiap klaster (TF-IDF antar klaster) sebagai penanda tema."""
    per = defaultdict(Counter)
    for node, c in kl.items():
        per[c].update(set(token(judul_of(node))))
    df = Counter()
    for c in per:
        df.update(per[c].keys())
    total = max(1, len(per))
    out = {}
    for c, cnt in per.items():
        skor = {w: f * (math.log((1 + total) / (1 + df[w])) + 1) for w, f in cnt.items() if f >= 2}
        out[c] = [w for w, _ in sorted(skor.items(), key=lambda x: -x[1])[:n]]
    return out


def nama_klaster(kl, kw, kunci, awalan):
    ids = sorted(set(kl.values()))
    names = {}
    with st.expander("Ubah nama klaster (opsional)"):
        st.caption("Beri nama tema sesuai pembacaan Anda. Nama dipakai pada legenda graph dan tabel.")
        cols = st.columns(2)
        for k, i in enumerate(ids[:8]):
            default = f"{awalan} {i + 1}" + (": " + ", ".join(kw.get(i, [])) if kw.get(i) else "")
            names[i] = cols[k % 2].text_input(f"Klaster {i + 1}", default, key=f"{kunci}_{i}")
    for i in ids:
        names.setdefault(i, f"{awalan} {i + 1}")
    return names


def gambar(G, top, ukuran, hover, grup, nama, warna, label_top=12, judul_sumbu=None):
    deg = dict(G.degree(weight="weight"))
    keep = sorted(deg, key=deg.get, reverse=True)[:top]
    H = G.subgraph(keep)
    if H.number_of_nodes() == 0:
        return None
    if not nx.is_connected(H):
        H = H.subgraph(max(nx.connected_components(H), key=len))
    pos = nx.spring_layout(H, seed=7, weight="weight", iterations=200, k=3.0 / max(1, len(H)) ** 0.5)
    fig = go.Figure()
    ws = sorted(d.get("weight", 1) for _, _, d in H.edges(data=True))
    if ws:
        q1, q2 = ws[len(ws) // 3], ws[2 * len(ws) // 3]
        tier = [("rgba(120,134,155,0.16)", 0.6, lambda w: w <= q1),
                ("rgba(120,134,155,0.30)", 1.0, lambda w: q1 < w <= q2),
                ("rgba(70,86,112,0.50)", 1.8, lambda w: w > q2)]
        for warna_e, lebar, cond in tier:
            ex, ey = [], []
            for u, v, d in H.edges(data=True):
                if cond(d.get("weight", 1)):
                    ex += [pos[u][0], pos[v][0], None]
                    ey += [pos[u][1], pos[v][1], None]
            fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", hoverinfo="skip", showlegend=False,
                                     line=dict(width=lebar, color=warna_e)))
    besar = set(sorted(H.nodes, key=lambda n: -ukuran(H.nodes[n]))[:label_top])
    grups = sorted({grup(n) for n in H})
    for g in grups:
        ns = [n for n in H if grup(n) == g]
        fig.add_trace(go.Scatter(
            x=[pos[n][0] for n in ns], y=[pos[n][1] for n in ns], mode="markers+text", name=nama.get(g, str(g)),
            text=[potong(H.nodes[n].get("title", n), 34) if n in besar else "" for n in ns],
            textposition="top center", textfont=dict(size=10, color=INK, family=FONT),
            hovertext=[hover(n, H.nodes[n]) for n in ns], hoverinfo="text",
            marker=dict(size=[ukuran(H.nodes[n]) for n in ns], color=warna(g),
                        line=dict(width=1.2, color="white"), opacity=0.93)))
    fig.update_layout(height=720, margin=dict(l=0, r=0, t=6, b=0), plot_bgcolor="white", paper_bgcolor="white",
                      xaxis=dict(visible=False), yaxis=dict(visible=False), font=dict(family=FONT, color=INK),
                      legend=dict(orientation="h", y=-0.02, x=0, font=dict(size=12), itemsizing="constant"),
                      hoverlabel=dict(bgcolor="white", font_size=12, font_family=FONT, align="left"))
    return fig


def rata_tahun(ids, tahun_of):
    ys = [int(y) for y in (tahun_of(i) for i in ids) if str(y).isdigit()]
    return round(sum(ys) / len(ys)) if ys else ""


# ------------------------------------------------------------------ sidebar ---
st.sidebar.markdown("### Sumber data")
p_paper = st.sidebar.text_input("CSV hasil crawling", "hasil_slr/hasil_gabungan.csv")
p_ref = st.sidebar.text_input("CSV referensi", "hasil_referensi/referensi_long.csv")
up_ref = st.sidebar.file_uploader("Atau unggah referensi_long.csv", type="csv")

if up_ref is not None:
    ref_df = baca_csv(up_ref)
elif Path(p_ref).exists():
    ref_df = baca_csv(p_ref)
else:
    st.error(f"File tidak ditemukan: {p_ref}. Jalankan ekstrak_referensi.py terlebih dahulu, atau unggah filenya.")
    st.stop()
paper_df = baca_csv(p_paper) if Path(p_paper).exists() else pd.DataFrame()

st.sidebar.markdown("### Ambang graph")
min_dikutip = st.sidebar.slider("Referensi dikutip minimal oleh (jurnal)", 1, 50, 5,
                                help="Referensi yang dikutip kurang dari ini tidak diikutkan pada analisis ko-sitasi.")
min_ko = st.sidebar.slider("Ko-sitasi minimal (jurnal)", 1, 50, 5,
                           help="Dua referensi terhubung bila dikutip bersama oleh minimal sekian jurnal.")
min_k = st.sidebar.slider("Kopling minimal (referensi sama)", 1, 60, 10,
                          help="Dua jurnal terhubung bila mengutip minimal sekian referensi yang sama.")
st.sidebar.markdown("### Tampilan")
top_n = st.sidebar.slider("Jumlah node maksimum", 10, 200, 60, step=5)
n_label = st.sidebar.slider("Jumlah label judul pada graph", 0, 40, 8,
                            help="Hanya node terbesar yang diberi label agar graph tetap terbaca. Arahkan kursor untuk judul lainnya.")

G, K, cited, meta_ref, meta_paper, refs_of = bangun(ref_df, min_dikutip, min_ko)
tahun_ref = lambda n: meta_ref[n]["year"]

# --------------------------------------------------------------------- hero ---
st.markdown("""
<div class="hero">
  <div class="kicker">Systematic Literature Review</div>
  <div class="judul">Peta Bibliometrik Literatur Word Sense Disambiguation</div>
  <p class="sub">Analisis ko-sitasi, kopling bibliografis, dan jaringan sitasi untuk mengidentifikasi fondasi teori
  dan tema penelitian yang relevan dengan skripsi WSD Bahasa Indonesia berbasis Simplified Lesk dan KBBI.</p>
</div>
""", unsafe_allow_html=True)

with st.expander("Konsep dan cara membaca"):
    st.markdown("""
**Ko-sitasi (co-citation).** Dua dokumen disebut ko-sitasi bila keduanya dikutip bersama oleh dokumen ketiga.
Semakin sering dikutip bersama, semakin dekat hubungan konseptualnya. Tujuannya memetakan **fondasi intelektual**
suatu bidang, yaitu karya mana yang menjadi rujukan inti dan bagaimana klaster pengetahuannya terbentuk.

**Kopling bibliografis (bibliographic coupling).** Dua dokumen terhubung bila keduanya mengutip referensi yang sama.
Semakin banyak referensi yang sama, semakin mirip topik atau pendekatannya. Tujuannya mengelompokkan penelitian
dalam koleksi menjadi **tema** dan melihat tema yang paling dominan.

**Jaringan sitasi.** Hubungan langsung antara jurnal dalam koleksi dan referensi yang dikutipnya.

**Membaca graph.** Ukuran node menunjukkan seberapa sering dikutip. Satu warna berarti satu klaster tema (algoritma Louvain).
Garis yang lebih tebal menunjukkan hubungan yang lebih kuat.
""")

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
_h = date.today()
TANGGAL = f"{_h.day} {BULAN[_h.month - 1]} {_h.year}"

tabs = st.tabs(["Ringkasan", "Peta Ko-sitasi", "Jaringan Sitasi", "Kopling Bibliografis", "Tabel"])

# ----------------------------------------------------------------- ringkasan ---
with tabs[0]:
    c = st.columns(5)
    c[0].metric("Jurnal hasil crawling", f"{len(paper_df):,}" if len(paper_df) else "n/a")
    c[1].metric("Jurnal bereferensi", f"{len(meta_paper):,}")
    c[2].metric("Referensi unik", f"{len(cited):,}")
    c[3].metric("Total relasi sitasi", f"{len(ref_df):,}")
    c[4].metric("Pasangan ko-sitasi", f"{G.number_of_edges():,}")

    top1, n1 = cited.most_common(1)[0]
    teratas = cited.most_common(50)
    tahun_top = sorted(int(meta_ref[r]["year"]) for r, _ in teratas if meta_ref[r]["year"].isdigit())
    klasik = sum(1 for y in tahun_top if y < 2015)
    baris = [f"Dari <b>{len(meta_paper):,}</b> jurnal dengan daftar pustaka terbaca, terdapat <b>{len(cited):,}</b> referensi unik. "
             f"Sebanyak <b>{sum(1 for v in cited.values() if v >= min_dikutip):,}</b> di antaranya dikutip oleh sedikitnya {min_dikutip} jurnal.",
             f"Referensi paling berpengaruh adalah <i>{potong(meta_ref[top1]['title'] or top1, 110)}</i> "
             f"({meta_ref[top1]['year']}), dikutip oleh {n1} jurnal ({100 * n1 / len(meta_paper):.0f}% koleksi)."]
    if G.number_of_edges():
        a_, b_, d_ = max(G.edges(data=True), key=lambda e: e[2]["weight"])
        baris.append(f"Pasangan ko-sitasi terkuat: <i>{potong(meta_ref[a_]['title'] or a_, 70)}</i> dan "
                     f"<i>{potong(meta_ref[b_]['title'] or b_, 70)}</i>, dikutip bersama oleh {d_['weight']} jurnal.")
    if tahun_top:
        baris.append(f"Dari 50 referensi paling sering dikutip, {klasik} terbit sebelum 2015 (median tahun {tahun_top[len(tahun_top) // 2]}), "
                     "yang menandakan bahwa fondasi bidang ini bertumpu pada karya klasik.")
    st.markdown('<div class="catatan"><b>Temuan utama</b><br>' + "<br>".join("&bull; " + b for b in baris) + "</div>",
                unsafe_allow_html=True)

    a, b = st.columns(2)
    if len(paper_df) and "year" in paper_df:
        per_th = paper_df[paper_df["year"] != ""].groupby("year").size().reset_index(name="jumlah")
        f = go.Figure(go.Bar(x=per_th["year"], y=per_th["jumlah"], marker_color=PALET[0]))
        a.plotly_chart(tata(f, 330, "Jumlah jurnal per tahun terbit"), width="stretch", config=PLOT_CFG)
    f2 = go.Figure(go.Histogram(x=ref_df.groupby("paper_id").size(), nbinsx=40, marker_color=PALET[1]))
    f2.update_xaxes(title="Jumlah referensi per jurnal")
    b.plotly_chart(tata(f2, 330, "Sebaran jumlah referensi per jurnal"), width="stretch", config=PLOT_CFG)

    a2, b2 = st.columns(2)
    if len(paper_df) and "journal" in paper_df:
        sj = paper_df[paper_df["journal"] != ""]["journal"].value_counts().head(10)
        fj = go.Figure(go.Bar(x=sj.values[::-1], y=[potong(x, 48) for x in sj.index[::-1]], orientation="h",
                              marker_color=PALET[2], hovertext=list(sj.index[::-1]), hoverinfo="text"))
        fj.update_xaxes(title="Jumlah jurnal", showgrid=True, gridcolor="#EDF0F5")
        fj.update_yaxes(showgrid=False)
        a2.plotly_chart(tata(fj, 360, "Sumber terbit utama"), width="stretch", config=PLOT_CFG)
    thr = [int(m_["year"]) for m_ in meta_ref.values() if m_["year"].isdigit() and 1950 <= int(m_["year"]) <= 2026]
    fy = go.Figure(go.Histogram(x=thr, xbins=dict(size=2), marker_color=PALET[3]))
    fy.update_xaxes(title="Tahun terbit referensi")
    b2.plotly_chart(tata(fy, 360, "Sebaran tahun terbit referensi"), width="stretch", config=PLOT_CFG)
    b2.caption("Penurunan pada tahun-tahun terakhir adalah efek waktu (karya baru belum sempat banyak dikutip), bukan tanda topik meredup.")

    with st.expander("Draf paragraf Metode (otomatis sesuai ambang yang dipilih)"):
        st.code(
            f"Metadata artikel dikumpulkan dari Scopus dan daftar referensi setiap artikel diambil dari OpenAlex "
            f"dengan cadangan Crossref berdasarkan DOI pada {TANGGAL}. Duplikat dihapus berdasarkan DOI dan judul. "
            f"Dari {len(paper_df) if len(paper_df) else 'n/a'} artikel hasil pencarian, {len(meta_paper)} artikel memiliki daftar referensi "
            f"yang dapat diekstrak ({len(cited):,} referensi unik). Analisis mencakup statistik deskriptif, ko-sitasi "
            f"(referensi dikutip oleh minimal {min_dikutip} artikel dan dikutip bersama minimal {min_ko} kali) serta kopling "
            f"bibliografis (berbagi minimal {min_k} referensi). Jaringan dibangun dengan NetworkX; klaster diidentifikasi "
            f"dengan algoritma Louvain (Blondel dkk., 2008) dan diberi nama berdasarkan anggota yang paling berpengaruh.",
            language=None, wrap_lines=True)

    st.markdown("#### Referensi paling sering dikutip")
    n = st.slider("Tampilkan sebanyak", 10, 50, 20, key="topref")
    tt = pd.DataFrame([{"judul": meta_ref[r]["title"] or r, "tahun": meta_ref[r]["year"], "n": c_}
                       for r, c_ in cited.most_common(n)])
    f3 = go.Figure(go.Bar(x=tt["n"][::-1], y=[potong(x, 85) for x in tt["judul"][::-1]], orientation="h",
                          marker_color=PALET[0], hovertext=[f"{j} ({t})" for j, t in zip(tt["judul"][::-1], tt["tahun"][::-1])],
                          hoverinfo="text"))
    f3.update_xaxes(title="Dikutip oleh (jurnal)", showgrid=True, gridcolor="#EDF0F5")
    f3.update_yaxes(showgrid=False)
    st.plotly_chart(tata(f3, max(380, 24 * n)), width="stretch", config=PLOT_CFG)

# ------------------------------------------------------------- peta ko-sitasi ---
with tabs[1]:
    st.markdown('<div class="catatan"><b>Tujuan.</b> Menemukan fondasi teori: referensi yang dikutip bersama '
                'berada pada klaster pengetahuan yang sama. Node besar adalah rujukan inti bidang.</div>', unsafe_allow_html=True)
    if G.number_of_nodes() == 0:
        st.warning("Tidak ada pasangan yang lolos ambang. Turunkan ambang pada panel samping.")
    else:
        kl = klaster(G)
        kw = kata_kunci(kl, lambda n: G.nodes[n]["title"])
        nm = nama_klaster(kl, kw, f"co_{min_dikutip}_{min_ko}", "Klaster")
        fig = gambar(
            G, top_n, lambda d: 11 + 2.3 * d["cited"] ** 0.7,
            lambda n, d: (f"<b>{d['title'] or n}</b><br>Tahun {d['year']}<br>Dikutip oleh {d['cited']} jurnal"
                          f"<br>{nm.get(kl.get(n, 0), '')}<br>{d['doi']}"),
            lambda n: kl.get(n, 0), nm, lambda g: PALET[g % len(PALET)], n_label)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
        st.caption(f"{G.number_of_nodes():,} referensi, {G.number_of_edges():,} hubungan ko-sitasi, "
                   f"{len(set(kl.values()))} klaster. Ambang: dikutip minimal {min_dikutip} jurnal, ko-sitasi minimal {min_ko}.")
        mn, mg = metrik(G, kl)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Modularity", f"{mg['modularity']:.2f}", help="Di atas sekitar 0,3 berarti struktur klaster jelas.")
        c2.metric("Density", f"{mg['density']:.3f}")
        c3.metric("Jumlah klaster", mg["klaster"])
        c4.metric("Jumlah referensi", f"{G.number_of_nodes():,}")

        st.markdown("#### Peringkat ko-sitasi tertinggi")
        st.caption("Diurutkan menurut total bobot ko-sitasi (jumlah bobot semua garis yang melekat pada referensi). "
                   "Betweenness tinggi menandai karya jembatan antar klaster.")
        pr = peringkat(G, mn, kl, nm, "Referensi", ("Dikutip oleh (jurnal)", "cited"), 20)
        fp = go.Figure(go.Bar(x=pr["Total bobot"][:15][::-1], y=[potong(x, 70) for x in pr["Referensi"][:15][::-1]],
                              orientation="h", marker_color=PALET[0],
                              hovertext=list(pr["Referensi"][:15][::-1]), hoverinfo="text"))
        fp.update_xaxes(title="Total bobot ko-sitasi", showgrid=True, gridcolor="#EDF0F5")
        fp.update_yaxes(showgrid=False)
        st.plotly_chart(tata(fp, 460), width="stretch", config=PLOT_CFG)
        st.dataframe(pr, width="stretch", hide_index=True)

        st.markdown("#### Pasangan ko-sitasi terkuat")
        pas = sorted(G.edges(data=True), key=lambda e: -e[2]["weight"])[:15]
        st.dataframe(pd.DataFrame([{"Referensi A": G.nodes[a_]["title"] or a_, "Referensi B": G.nodes[b_]["title"] or b_,
                                    "Dikutip bersama oleh (jurnal)": d["weight"]} for a_, b_, d in pas]),
                     width="stretch", hide_index=True)

        st.markdown("#### Tema per klaster")
        rows = []
        for i in sorted(set(kl.values())):
            ang = sorted([n for n in G if kl[n] == i], key=lambda n: -G.nodes[n]["cited"])
            jembatan = max(ang, key=lambda n: mn["bt"][n])
            rows.append({"Klaster": nm[i], "Jumlah referensi": len(ang), "Kata kunci": ", ".join(kw.get(i, [])),
                         "Rerata tahun": rata_tahun(ang, tahun_ref),
                         "Referensi inti": " | ".join(potong(G.nodes[n]["title"] or n, 55) for n in ang[:3]),
                         "Penghubung (betweenness tertinggi)": potong(G.nodes[jembatan]["title"] or jembatan, 60)})
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

        st.markdown("#### Uji ketahanan ambang")
        st.caption("Klaster utama yang tetap muncul pada beberapa nilai ambang menunjukkan hasil yang robust. "
                   "Laporkan ambang yang dipakai di bagian Metode.")
        if st.button("Jalankan uji ketahanan"):
            hasil = []
            with st.spinner("Menghitung beberapa kombinasi ambang..."):
                for k_, w_ in [(3, 2), (3, 3), (5, 3), (5, 5), (10, 5), (10, 10), (20, 10)]:
                    Gt = kosit(ref_df, k_, w_)
                    if Gt.number_of_nodes() < 3:
                        hasil.append({"Min. dikutip (k)": k_, "Min. ko-sitasi (w)": w_, "Referensi": Gt.number_of_nodes(),
                                      "Garis": Gt.number_of_edges(), "Klaster (minimal 5 anggota)": 0,
                                      "Modularity": "", "Density": ""})
                        continue
                    klt = klaster(Gt)
                    cm = [{x for x, c in klt.items() if c == i} for i in sorted(set(klt.values()))]
                    hasil.append({"Min. dikutip (k)": k_, "Min. ko-sitasi (w)": w_, "Referensi": Gt.number_of_nodes(),
                                  "Garis": Gt.number_of_edges(),
                                  "Klaster (minimal 5 anggota)": sum(1 for c in Counter(klt.values()).values() if c >= 5),
                                  "Modularity": round(nx.community.modularity(Gt, cm, weight="weight"), 3),
                                  "Density": round(nx.density(Gt), 4)})
            st.dataframe(pd.DataFrame(hasil), width="stretch", hide_index=True)

# ------------------------------------------------------------ jaringan sitasi ---
with tabs[2]:
    st.markdown('<div class="catatan"><b>Tujuan.</b> Melihat siapa mengutip siapa. Jurnal koleksi (oranye) '
                'menunjuk ke referensi yang dikutipnya (biru). Referensi yang menjadi pusat banyak garis adalah rujukan bersama.</div>',
                unsafe_allow_html=True)
    judul_paper = {p: potong(meta_paper[p][0], 90) for p in meta_paper}
    pilih = st.selectbox("Fokus pada", ["Seluruh koleksi (referensi teratas)"] +
                         [f"{judul_paper[p]}  [{p}]" for p in sorted(meta_paper, key=lambda x: meta_paper[x][0])])
    S = nx.Graph()
    semua = pilih.startswith("Seluruh")
    if semua:
        top_refs = [r for r, c_ in cited.most_common() if c_ >= min_dikutip][:top_n]
        tr = set(top_refs)
        for r in top_refs:
            S.add_node(r, kind="ref", title=meta_ref[r]["title"] or r, year=meta_ref[r]["year"],
                       cited=cited[r], doi=meta_ref[r]["doi"])
        for p in sorted(refs_of, key=lambda p: -len(refs_of[p] & tr))[:150]:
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
        st.warning("Tidak ada node. Turunkan ambang dikutip minimal pada panel samping.")
    else:
        fig = gambar(
            S, 500, lambda d: 18 if d["kind"] == "paper" else 8 + 2.0 * d["cited"] ** 0.6,
            lambda n, d: (f"<b>{d['title']}</b><br>{'Jurnal koleksi' if d['kind'] == 'paper' else 'Referensi'}, tahun {d['year']}"
                          + (f"<br>Dikutip oleh {d['cited']} jurnal" if d["kind"] == "ref" else "") + f"<br>{d['doi']}"),
            lambda n: S.nodes[n]["kind"], {"paper": "Jurnal koleksi", "ref": "Referensi yang dikutip"},
            lambda g: "#D1603D" if g == "paper" else "#2F5D8A", n_label if semua else 8)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
        np_ = sum(1 for n in S if S.nodes[n]["kind"] == "paper")
        st.caption(f"{np_:,} jurnal, {S.number_of_nodes() - np_:,} referensi, {S.number_of_edges():,} relasi sitasi.")

# ------------------------------------------------------- kopling bibliografis ---
with tabs[3]:
    st.markdown('<div class="catatan"><b>Tujuan.</b> Mengelompokkan jurnal dalam koleksi menjadi tema berdasarkan '
                'kesamaan daftar pustaka. Klaster terbesar menunjukkan tema yang paling dominan, dan referensi pengikatnya '
                'menunjukkan rujukan yang mendasari tema tersebut.</div>', unsafe_allow_html=True)
    K2 = nx.Graph((u, v, d) for u, v, d in K.edges(data=True) if d["weight"] >= min_k)
    for n in K2:
        K2.nodes[n].update(K.nodes[n])
    if K2.number_of_nodes() == 0:
        st.warning("Tidak ada pasangan yang lolos ambang. Turunkan ambang kopling pada panel samping.")
    else:
        kk = klaster(K2)
        kwk = kata_kunci(kk, lambda n: K2.nodes[n].get("title", ""))
        nmk = nama_klaster(kk, kwk, f"kp_{min_k}", "Tema")
        fig = gambar(
            K2, top_n, lambda d: 9 + 0.32 * d.get("n_ref", 10),
            lambda n, d: (f"<b>{d.get('title', n)}</b><br>Tahun {d.get('year', '')}<br>{d.get('n_ref', 0)} referensi"
                          f"<br>{nmk.get(kk.get(n, 0), '')}<br>{n}"),
            lambda n: kk.get(n, 0), nmk, lambda g: PALET[g % len(PALET)], n_label)
        st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
        st.caption(f"{K2.number_of_nodes():,} jurnal, {K2.number_of_edges():,} hubungan kopling, "
                   f"{len(set(kk.values()))} klaster. Ambang: minimal {min_k} referensi yang sama.")
        mnk, mgk = metrik(K2, kk)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Modularity", f"{mgk['modularity']:.2f}", help="Di atas sekitar 0,3 berarti struktur klaster jelas.")
        c2.metric("Density", f"{mgk['density']:.3f}")
        c3.metric("Jumlah tema", mgk["klaster"])
        c4.metric("Jumlah jurnal", f"{K2.number_of_nodes():,}")
        st.markdown("#### Tema dominan (diurutkan menurut jumlah jurnal)")
        rows = []
        for i in sorted(set(kk.values())):
            ang = [n for n in K2 if kk[n] == i]
            cnt = Counter()
            for p in ang:
                cnt.update(refs_of.get(p, ()))
            pengikat = [potong(meta_ref[r]["title"] or r, 55) + f" ({c_})" for r, c_ in cnt.most_common(3)]
            rows.append({"Tema": nmk[i], "Jumlah jurnal": len(ang), "Kata kunci": ", ".join(kwk.get(i, [])),
                         "Rerata tahun": rata_tahun(ang, lambda p: K2.nodes[p].get("year", "")),
                         "Referensi pengikat (jumlah jurnal pengutip)": " | ".join(pengikat)})
        tema = pd.DataFrame(rows).sort_values("Jumlah jurnal", ascending=False)
        fb = go.Figure(go.Bar(x=tema["Jumlah jurnal"][::-1], y=[potong(x, 60) for x in tema["Tema"][::-1]],
                              orientation="h", marker_color=PALET[0]))
        fb.update_xaxes(title="Jumlah jurnal", showgrid=True, gridcolor="#EDF0F5")
        fb.update_yaxes(showgrid=False)
        st.plotly_chart(tata(fb, max(220, 42 * len(tema))), width="stretch", config=PLOT_CFG)
        st.dataframe(tema, width="stretch", hide_index=True)
        st.markdown("#### Jurnal dengan kopling bibliografis terkuat")
        st.caption("Total bobot adalah jumlah referensi yang dibagi dengan semua jurnal lain di graf. "
                   "Jurnal berperingkat tinggi adalah yang paling 'sentral' pada tema masing-masing.")
        st.dataframe(peringkat(K2, mnk, kk, nmk, "Jurnal", ("Jumlah referensi", "n_ref"), 20),
                     width="stretch", hide_index=True)

# --------------------------------------------------------------------- tabel ---
with tabs[4]:
    sub = st.tabs(["Jurnal", "Referensi", "Pasangan ko-sitasi", "Pasangan kopling", "Seluruh relasi sitasi"])

    def tampil(df, nama):
        q = st.text_input("Cari", key="q_" + nama, placeholder="Ketik kata kunci untuk menyaring baris")
        if q:
            m = df.astype(str).apply(lambda col: col.str.contains(q, case=False, regex=False)).any(axis=1)
            df = df[m]
        st.caption(f"{len(df):,} baris")
        st.dataframe(df, width="stretch", height=520, hide_index=True)
        st.download_button("Unduh CSV", df.to_csv(index=False).encode("utf-8-sig"), nama + ".csv", key="dl_" + nama)

    with sub[0]:
        if paper_df.empty:
            st.info("File hasil_gabungan.csv tidak ditemukan pada path di panel samping.")
        else:
            cols = [c for c in ["year", "title", "authors", "journal", "doi", "doc_type", "abstract"] if c in paper_df]
            jr = paper_df[cols].copy()
            jr["jumlah_referensi"] = jr["doi"].str.lower().map(ref_df.groupby("paper_id").size()).fillna(0).astype(int)
            tampil(jr, "daftar_jurnal")
    with sub[1]:
        tampil(pd.DataFrame([{"judul": meta_ref[r]["title"], "tahun": meta_ref[r]["year"], "doi": meta_ref[r]["doi"],
                              "dikutip_oleh_jurnal": c_} for r, c_ in cited.most_common()]), "referensi_terbanyak")
    with sub[2]:
        pas = sorted(G.edges(data=True), key=lambda e: -e[2]["weight"])
        tampil(pd.DataFrame([{"referensi_A": meta_ref[a_]["title"] or a_, "referensi_B": meta_ref[b_]["title"] or b_,
                              "dikutip_bersama_oleh_jurnal": d["weight"]} for a_, b_, d in pas]), "pasangan_kosisasi")
    with sub[3]:
        pas = sorted(K.edges(data=True), key=lambda e: -e[2]["weight"])[:20000]
        tampil(pd.DataFrame([{"jurnal_A": K.nodes[a_]["title"], "jurnal_B": K.nodes[b_]["title"],
                              "referensi_sama": d["weight"]} for a_, b_, d in pas]), "pasangan_kopling")
    with sub[4]:
        tampil(ref_df.drop(columns=["ref_raw"], errors="ignore"), "seluruh_sitasi")

st.markdown("""
<div class="sumber">
<b>Sumber dan metode.</b> Pencarian literatur: Scopus. Daftar referensi: OpenAlex dengan cadangan Crossref.
Ko-sitasi dan kopling bibliografis dihitung dengan NetworkX, pembagian klaster dengan algoritma Louvain,
dan kata kunci klaster dengan pembobotan TF-IDF antar klaster. Cakupan referensi bergantung pada ketersediaan metadata di OpenAlex dan Crossref.
</div>
""", unsafe_allow_html=True)
