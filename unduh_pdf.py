# =============================================================================
# unduh_pdf.py — Unduh PDF untuk daftar tugas satu mahasiswa
#
#   python unduh_pdf.py --tugas pembagian\tugas_Budi.csv --email anda@kampus.ac.id
# (pakai jaringan/VPN kampus + key Elsevier agar artikel berlangganan bisa terunduh)
#   key: set SCOPUS_API_KEY di PowerShell:  $env:SCOPUS_API_KEY="key_anda"
#
# Hasil: pdf_<nama>\*.pdf, status_<nama>.csv (semua artikel + berhasil/gagal),
#        tanpa_pdf_<nama>.csv (daftar referensi yang PDF-nya tidak bisa diunduh).
# Aman dijalankan ulang: yang sudah terunduh dilewati.
# =============================================================================
import argparse, csv, os, re, time
from pathlib import Path
import requests

ap = argparse.ArgumentParser()
ap.add_argument("--tugas", required=True)
ap.add_argument("--email", required=True, help="untuk Unpaywall")
a = ap.parse_args()

KEY = os.environ.get("SCOPUS_API_KEY", "")
nama = Path(a.tugas).stem.replace("tugas_", "")
folder = Path(f"pdf_{nama}"); folder.mkdir(exist_ok=True)
s = requests.Session()
s.headers["User-Agent"] = f"SLR-mahasiswa/1.0 (mailto:{a.email})"

def aman(doi): return re.sub(r"[^a-zA-Z0-9._-]", "_", doi)

def valid_pdf(resp):
    return resp.status_code == 200 and resp.content[:5] == b"%PDF-"

def coba_unpaywall(doi):
    r = s.get(f"https://api.unpaywall.org/v2/{doi}", params={"email": a.email}, timeout=30)
    if r.status_code != 200: return None
    loc = (r.json().get("best_oa_location") or {})
    url = loc.get("url_for_pdf")
    if not url: return None
    p = s.get(url, timeout=60)
    return p.content if valid_pdf(p) else None

def coba_elsevier(doi):
    if not KEY: return None
    p = s.get(f"https://api.elsevier.com/content/article/doi/{doi}",
              headers={"X-ELS-APIKey": KEY, "Accept": "application/pdf"}, timeout=60)
    return p.content if valid_pdf(p) else None

with open(a.tugas, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

for i, r in enumerate(rows, 1):
    doi = (r.get("doi") or "").strip()
    path = folder / f"{aman(doi) if doi else 'tanpa_doi_' + str(i)}.pdf"
    if path.exists():
        r["status"], r["metode"] = "berhasil", "sudah ada"
    elif not doi:
        r["status"], r["metode"] = "gagal", "tidak ada DOI"
    else:
        data, metode = None, ""
        for fn, nm in ((coba_unpaywall, "Unpaywall"), (coba_elsevier, "Elsevier API")):
            try:
                data = fn(doi)
            except requests.RequestException:
                data = None
            if data:
                metode = nm; break
            time.sleep(0.3)
        if data:
            path.write_bytes(data)
            r["status"], r["metode"] = "berhasil", metode
        else:
            r["status"], r["metode"] = "gagal", "tidak tersedia / perlu unduh manual"
    r["file_pdf"] = path.name if r["status"] == "berhasil" else ""
    print(f"[{i}/{len(rows)}] {r['status']:8} {doi or r.get('title','')[:60]}")

campur = list(rows[0].keys()) if rows else []
def tulis(p, data):
    with open(p, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campur, extrasaction="ignore")
        w.writeheader(); w.writerows(data)
tulis(f"status_{nama}.csv", rows)
tulis(f"tanpa_pdf_{nama}.csv", [r for r in rows if r["status"] == "gagal"])
ok = sum(r["status"] == "berhasil" for r in rows)
print(f"\nSelesai: {ok} berhasil, {len(rows)-ok} gagal dari {len(rows)}.")
