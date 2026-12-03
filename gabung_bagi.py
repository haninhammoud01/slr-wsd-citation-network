# =============================================================================
# gabung_bagi.py — Gabung CSV semua mahasiswa, hapus duplikat, bagi tugas download PDF
#
# Cara pakai (PowerShell):
#   1. Kumpulkan semua hasil_gabungan.csv teman ke satu folder, mis. csv_mahasiswa\
#      (beri nama berbeda: budi.csv, ani.csv, ...)
#   2. python gabung_bagi.py --folder csv_mahasiswa --nama Budi Ani Citra Dedi
# Hasil di folder pembagian\ :
#   gabungan_tanpa_duplikat.csv, laporan_duplikat.txt (angka untuk PRISMA),
#   tugas_<nama>.csv (daftar artikel yang harus di-download tiap orang)
# =============================================================================
import argparse, csv, glob, re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--folder", default="csv_mahasiswa")
ap.add_argument("--nama", nargs="+", required=True, help="nama mahasiswa, urutan bebas")
ap.add_argument("--out", default="pembagian")
a = ap.parse_args()

def norm_doi(d):
    d = (d or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d)

def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())

rows, fields = [], []
for f in sorted(glob.glob(f"{a.folder}/*.csv")):
    with open(f, encoding="utf-8-sig", newline="") as fh:
        r = csv.DictReader(fh)
        for c in r.fieldnames:
            if c not in fields:
                fields.append(c)
        data = list(r)
        print(f"{Path(f).name}: {len(data)} baris")
        rows += data
total_awal = len(rows)

seen_doi, seen_title, bersih = set(), set(), []
dup_doi = dup_judul = 0
for r in rows:
    d, t = norm_doi(r.get("doi")), norm_title(r.get("title"))
    if d and d in seen_doi:
        dup_doi += 1; continue
    if t and t in seen_title:
        dup_judul += 1; continue
    if d: seen_doi.add(d)
    if t: seen_title.add(t)
    r["doi"] = d
    bersih.append(r)

out = Path(a.out); out.mkdir(exist_ok=True)
for i, r in enumerate(bersih):
    r["petugas"] = a.nama[i % len(a.nama)]
fields += ["petugas"]

def tulis(path, data):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(data)

tulis(out / "gabungan_tanpa_duplikat.csv", bersih)
for n in a.nama:
    tulis(out / f"tugas_{n}.csv", [r for r in bersih if r["petugas"] == n])

lap = (f"Total record dari semua CSV : {total_awal}\n"
       f"Duplikat (DOI sama)         : {dup_doi}\n"
       f"Duplikat (judul sama)       : {dup_judul}\n"
       f"Record setelah duplikat     : {len(bersih)}\n\n"
       + "\n".join(f"{n}: {sum(r['petugas']==n for r in bersih)} artikel" for n in a.nama))
(out / "laporan_duplikat.txt").write_text(lap, encoding="utf-8")
print("\n" + lap)
