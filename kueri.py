# =============================================================================
# kueri.py — Kueri pencarian untuk topik skripsi:
#   "Word Sense Disambiguation (Simplified Lesk + KBBI) Bahasa Indonesia
#    untuk Automatic Essay Scoring biologi SMA"
# Dibaca otomatis oleh slr_fetch.py (struktur sama dengan kueri.py dosen: 5 blok AND).
# Repo: https://github.com/haninhammoud01/indonesian-wsd-lesk
# =============================================================================

TAHUN_MULAI = 2016
TAHUN_AKHIR = 2026

# Blok 1 = tugas utama (WSD)
# Blok 2 = metode (Lesk / berbasis pengetahuan & kamus)
# Blok 3 = bahasa/sumber daya (Indonesia, KBBI, WordNet, low-resource)
# Blok 4 = pembanding/baseline (embedding, BERT, similarity)
# Blok 5 = aplikasi & evaluasi (penilaian esai otomatis, akurasi, uji statistik)

# --- Scopus ---
SCOPUS = (
    'TITLE-ABS-KEY(("word sense disambiguation" OR "WSD" OR "sense disambiguation" '
    'OR "Lesk algorithm" OR "simplified Lesk") '
    'AND ("Indonesian" OR "Bahasa Indonesia" OR "KBBI" OR "low-resource language" '
    'OR "knowledge-based" OR "gloss" OR "dictionary-based" '
    'OR "BERT" OR "sentence embedding" OR "semantic similarity" '
    'OR "automatic essay scoring" OR "short answer grading")) '
    'AND (DOCTYPE(ar) OR DOCTYPE(cp)) AND LANGUAGE(english)'
)

# --- Web of Science (TS = Topic) ---
WOS = (
    'TS=("word sense disambiguation" OR WSD OR "sense disambiguation" '
    'OR "word sense" OR polysemy) '
    'AND TS=(Lesk OR "simplified Lesk" OR "gloss overlap" OR "knowledge-based" '
    'OR "dictionary-based" OR unsupervised) '
    'AND TS=(Indonesian OR "Bahasa Indonesia" OR KBBI OR "Indonesian WordNet" '
    'OR "low-resource language") '
    'AND TS=(BERT OR IndoBERT OR "Sentence-BERT" OR "sentence embedding" '
    'OR "semantic similarity" OR "word embedding") '
    'AND TS=("automatic essay scoring" OR "automated essay scoring" OR "short answer grading" '
    'OR "automatic grading" OR accuracy OR McNemar)'
)

# --- ScienceDirect: hanya field title & qs (maks 250 karakter masing-masing).
#     Dipecah jadi 2 kueri; hasil digabung & duplikat dibuang otomatis.
SCIENCEDIRECT = [
    {
        "title": '"word sense disambiguation" OR "sense disambiguation" OR "Lesk" OR "word sense"',
        "qs": '("Indonesian" OR "Bahasa Indonesia" OR "KBBI" OR "low-resource language") AND ("automatic essay scoring" OR "short answer grading" OR "semantic similarity")',
    },
    {
        "title": '"automatic essay scoring" OR "automated essay scoring" OR "short answer grading"',
        "qs": '("word sense disambiguation" OR "Lesk" OR "WSD") AND ("Indonesian" OR "KBBI") AND ("BERT" OR "sentence embedding" OR "semantic similarity")',
    },
]
