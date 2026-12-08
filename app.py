# =============================================================================
# app.py - Pintu masuk aplikasi multi-halaman (satu repo, satu port)
#   Halaman 1: Analisis ko-sitasi dan kopling bibliografis jurnal WSD
#   Halaman 2: Web crawler dan analisis PageRank
# Jalankan: streamlit run app.py
# =============================================================================
import streamlit as st

st.set_page_config(page_title="Graph Analysis Explorer", layout="wide",
                   initial_sidebar_state="expanded")

halaman = st.navigation([
    st.Page("halaman/kositasi.py", title="Ko-sitasi Jurnal WSD", url_path="kositasi", default=True),
    st.Page("halaman/pagerank.py", title="PageRank Web Crawler", url_path="pagerank"),
])
halaman.run()
