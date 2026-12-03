# SLR WSD Citation Network

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Proyek ini adalah alur analisis bibliometrik untuk tinjauan pustaka sistematis tentang Word Sense Disambiguation (Lesk, KBBI, NLP Bahasa Indonesia). Alurnya: pencarian Scopus, ekstraksi daftar referensi per jurnal (OpenAlex dan Crossref), lalu pembuatan graf sitasi, ko-sitasi, dan kopling bibliografis dengan dashboard Streamlit interaktif. Ko-sitasi memetakan fondasi teori bidang, sedangkan kopling bibliografis mengelompokkan jurnal menjadi tema penelitian terkini. Dari 542 jurnal dan 6.514 referensi unik, karya inti yang muncul adalah Navigli (2009), Lesk (1986), WordNet, dan BERT. Hampir tidak ada rujukan inti khusus Bahasa Indonesia, sehingga mendukung celah penelitian pada skripsi terkait.

Repositori skripsi terkait: [indonesian-wsd-lesk](https://github.com/haninhammoud01/indonesian-wsd-lesk)

**Demo:** [https://slr-wsd-citation-network.streamlit.app/](https://slr-wsd-citation-network.streamlit.app/)

## Tampilan Dashboard

### 1. Ringkasan
![Ringkasan](docs/1-ringkasan.png)

### 2. Peta Ko-sitasi
![Peta Ko-sitasi](docs/2-peta-kositasi.png)

### 3. Jaringan Sitasi
![Jaringan Sitasi](docs/3-jaringan-sitasi.png)

### 4. Kopling Bibliografis
![Kopling Bibliografis](docs/4-kopling-bibliografis.png)

### 5. Tabel
![Tabel](docs/5-tabel.png)

## TO RUN

```powershell
pip install -r requirements.txt
streamlit run app.py
```
