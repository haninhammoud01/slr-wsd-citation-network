# =============================================================================
# ekstrak_referensi.py — Ekstrak daftar referensi (daftar pustaka) dari tiap jurnal
#
#   python ekstrak_referensi.py --csv hasil_slr/hasil_gabungan.csv --email anda@kampus.ac.id
#
# Sumber data (urutan percobaan, tanpa perlu mengunduh PDF):
#   1. OpenAlex  : field referenced_works  -> di-resolve jadi DOI/judul/tahun
#   2. Crossref  : field reference         -> (cadangan, kalau OpenAlex kosong)
# Hasil di folder hasil_referensi\ :
#   referensi_long.csv      1 baris = 1 pasangan (jurnal -> referensi yang dikutip)
#   ringkasan_per_jurnal.csv  jumlah referensi per jurnal + sumbernya
#   tanpa_referensi.csv     jurnal yang referensinya tidak ditemukan
# Aman dijalankan ulang (pakai cache), jadi kalau putus tinggal ulang.
# =============================================================================
import argparse
import csv
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import requests

OPENALEX = "https://api.openalex.org/works"
CROSSREF = "https://api.crossref.org/works/"


def norm_doi(d):
    d = (d or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d)


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


class Cache:
    def __init__(self, folder):
        self.f = Path(folder)
        self.f.mkdir(parents=True, exist_ok=True)

    def _p(self, key):
        return self.f / (hashlib.md5(key.encode()).hexdigest() + ".json")

    def get(self, key):
        p = self._p(key)
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                return None
        return None

    def put(self, key, data):
        self._p(key).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def get_json(s, url, params=None, tries=4):
    for i in range(tries):
        try:
            r = s.get(url, params=params, timeout=40)
        except requests.RequestException:
            time.sleep(2 * (i + 1))
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 404:
            return None
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(3 * (i + 1))
            continue
        return None
    return None


# ---------------------------------------------------------------- OpenAlex ---
def oa_work(s, cache, doi, email):
    key = "oa_work:" + doi
    hit = cache.get(key)
    if hit is not None:
        return hit
    data = get_json(s, f"{OPENALEX}/doi:{doi}",
                    {"select": "id,doi,title,publication_year,referenced_works", "mailto": email})
    time.sleep(0.15)
    cache.put(key, data or {})
    return data or {}


def oa_resolve(s, cache, ids, email):
    """ids: daftar 'https://openalex.org/W123' -> dict id -> {doi,title,year}"""
    out, todo = {}, []
    for i in ids:
        h = cache.get("oa_id:" + i)
        if h is not None:
            out[i] = h
        else:
            todo.append(i)
    for k in range(0, len(todo), 50):
        chunk = todo[k:k + 50]
        short = "|".join(x.rsplit("/", 1)[-1] for x in chunk)
        data = get_json(s, OPENALEX, {
            "filter": f"openalex:{short}", "per_page": 50,
            "select": "id,doi,title,publication_year", "mailto": email})
        time.sleep(0.15)
        found = {}
        for w in (data or {}).get("results", []):
            found[w["id"]] = {"doi": norm_doi(w.get("doi")), "title": w.get("title") or "",
                              "year": w.get("publication_year") or ""}
        for i in chunk:
            rec = found.get(i, {"doi": "", "title": "", "year": ""})
            cache.put("oa_id:" + i, rec)
            out[i] = rec
    return out


def refs_openalex(s, cache, doi, email):
    w = oa_work(s, cache, doi, email)
    ids = w.get("referenced_works") or []
    if not ids:
        return []
    meta = oa_resolve(s, cache, ids, email)
    res = []
    for i in ids:
        m = meta.get(i, {})
        res.append({"ref_id": m.get("doi") or "oa:" + i.rsplit("/", 1)[-1],
                    "ref_doi": m.get("doi", ""), "ref_title": m.get("title", ""),
                    "ref_year": m.get("year", ""), "ref_raw": ""})
    return res


# ----------------------------------------------------------------- Crossref --
def refs_crossref(s, cache, doi):
    key = "cr:" + doi
    d = cache.get(key)
    if d is None:
        d = get_json(s, CROSSREF + doi) or {}
        time.sleep(0.15)
        cache.put(key, d)
    res = []
    for r in (d.get("message") or {}).get("reference", []) or []:
        rdoi = norm_doi(r.get("DOI"))
        title = r.get("article-title") or r.get("volume-title") or ""
        raw = r.get("unstructured") or ""
        rid = rdoi or "cr:" + (norm_title(title or raw)[:40] or hashlib.md5(json.dumps(r, sort_keys=True).encode()).hexdigest()[:12])
        res.append({"ref_id": rid, "ref_doi": rdoi, "ref_title": title,
                    "ref_year": r.get("year", ""), "ref_raw": raw})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="hasil_slr/hasil_gabungan.csv")
    ap.add_argument("--email", required=True, help="email Anda (sopan untuk OpenAlex/Crossref)")
    ap.add_argument("--out", default="hasil_referensi")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(exist_ok=True)
    cache = Cache(out / "cache")
    s = requests.Session()
    s.headers["User-Agent"] = f"SLR-mahasiswa/1.0 (mailto:{a.email})"

    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        papers = list(csv.DictReader(f))

    long_rows, summary = [], []
    for n, p in enumerate(papers, 1):
        doi = norm_doi(p.get("doi"))
        title = p.get("title", "")
        refs, sumber = [], ""
        if doi:
            refs = refs_openalex(s, cache, doi, a.email)
            sumber = "OpenAlex"
            if not refs:
                refs = refs_crossref(s, cache, doi)
                sumber = "Crossref" if refs else ""
        for r in refs:
            long_rows.append({"paper_id": doi, "paper_title": title, "paper_year": p.get("year", ""), **r})
        summary.append({"paper_id": doi, "title": title, "year": p.get("year", ""),
                        "jumlah_referensi": len(refs), "sumber": sumber or "tidak ditemukan"})
        print(f"[{n}/{len(papers)}] {len(refs):4d} ref  {sumber or '-':9} {doi or title[:50]}")

    def tulis(name, rows, fields):
        with open(out / name, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    tulis("referensi_long.csv", long_rows,
          ["paper_id", "paper_title", "paper_year", "ref_id", "ref_doi", "ref_title", "ref_year", "ref_raw"])
    tulis("ringkasan_per_jurnal.csv", summary, ["paper_id", "title", "year", "jumlah_referensi", "sumber"])
    tulis("tanpa_referensi.csv", [r for r in summary if r["jumlah_referensi"] == 0],
          ["paper_id", "title", "year", "jumlah_referensi", "sumber"])
    kosong = sum(r["jumlah_referensi"] == 0 for r in summary)
    print(f"\nSelesai: {len(papers) - kosong} jurnal punya referensi, {kosong} tidak ditemukan. "
          f"Total {len(long_rows)} pasangan sitasi -> {out}/referensi_long.csv")


if __name__ == "__main__":
    sys.exit(main())
