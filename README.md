# SLR WSD Citation Network

[![Python](https://img.shields.io/badge/Python-3.11-3776AB.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B.svg)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-supported-2496ED.svg)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Proyek ini adalah alur analisis bibliometrik untuk tinjauan pustaka sistematis tentang Word Sense Disambiguation (Lesk, KBBI, NLP Bahasa Indonesia). Alurnya: pencarian Scopus, ekstraksi daftar referensi per jurnal (OpenAlex dan Crossref), lalu pembuatan graf sitasi, ko-sitasi, dan kopling bibliografis dengan dashboard Streamlit interaktif.

Ko-sitasi memetakan fondasi teori bidang, sedangkan kopling bibliografis mengelompokkan jurnal menjadi tema penelitian terkini. Dari 542 jurnal dan 6.514 referensi unik, karya inti yang muncul adalah Navigli (2009), Lesk (1986), WordNet, dan BERT. Hampir tidak ada rujukan inti khusus Bahasa Indonesia, sehingga mendukung celah penelitian pada skripsi terkait.

Repositori skripsi terkait: [indonesian-wsd-lesk](https://github.com/haninhammoud01/indonesian-wsd-lesk)

**Demo:** [Open Streamlit App](https://slr-wsd-citation-network.streamlit.app/)

## Dashboard Preview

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

## Getting Started

### Option 1: Run Locally

Requirements: Python 3.11+

```powershell
pip install -r requirements.txt
streamlit run app.py
```

Open the application at:

`http://localhost:8501`

### Option 2: Run with Docker

Requirements:
- Docker Desktop
- Docker Compose

Build and start the application:

```powershell
docker compose up --build -d
```

Open the application at:

`http://localhost:9011`

Check container status:

```powershell
docker compose ps
```

View application logs:

```powershell
docker compose logs -f slr-wsd
```

Stop the application:

```powershell
docker compose down
```

### Docker Configuration

The application is containerized using Docker Compose.

| Component | Configuration |
|---|---|
| Base Image | `python:3.11-slim` |
| Application | Streamlit |
| Internal Port | `8501` |
| Host Port | `9011` |
| Restart Policy | `unless-stopped` |

The host port can be changed in `docker-compose.yml` if required.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
