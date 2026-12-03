# Alur kerja SLR topik WSD (Simplified Lesk + KBBI)

1. Isi key di jalankan.py (SCOPUS_API_KEY, WOS_API_KEY, EMAIL) lalu jalankan:  python jalankan.py
   -> hasil_slr/hasil_gabungan.csv   (kueri dibaca dari kueri.py yang sudah berisi kata kunci WSD)
2. python ekstrak_referensi.py --csv hasil_slr/hasil_gabungan.csv --email emailmu@kampus.ac.id
   -> hasil_referensi/referensi_long.csv, ringkasan_per_jurnal.csv, tanpa_referensi.csv
3. python buat_graph.py --ref hasil_referensi/referensi_long.csv
   -> hasil_graph/*.png, *.graphml (buka di Gephi/VOSviewer), edges_*.csv
Dependensi: pip install requests networkx matplotlib
