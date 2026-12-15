# Suplemen: Adopsi RPKI pada Autonomous System Indonesia 2020–2026

Kode dan data turunan untuk naskah "Adopsi RPKI pada Autonomous System Indonesia Tahun 2020–2026: Validasi Asal Rute BGP Berbasis Data Publik dan Perbandingan dengan Lima Negara ASEAN".

Semua angka dalam naskah dihasilkan oleh skrip di folder `kode/` dari data publik berikut:

| Data | Sumber |
|---|---|
| Alokasi ASN/IP per negara | https://ftp.apnic.net/stats/apnic/ (`delegated-apnic-extended-YYYYMMDD.gz`) |
| Rute BGP (prefiks–AS asal) | https://publicdata.caida.org/datasets/routing/routeviews-prefix2as/ dan `routeviews6-prefix2as/` |
| ROA tervalidasi (VRP) | https://ftp.ripe.net/rpki/<tal>/YYYY/MM/DD/roas.csv.xz untuk afrinic, apnic, arin, lacnic, ripencc |

URL persis setiap berkas yang diunduh, per snapshot, ada di `sumber_data_urls.json`. Data mentah (sekitar 100 MB) tidak disertakan karena dapat diunduh ulang.

## Menjalankan ulang

Kebutuhan: Python 3.14 dengan numpy, pandas, scipy, matplotlib, requests; Node.js dengan paket `docx` 9.16.2 (hanya untuk membangun .docx).

```
python kode/fetch.py data            # unduh data mentah ke folder data/
python kode/test_validate.py kode/analyze.py   # uji logika RFC 6811 (13 kasus)
python kode/analyze.py data hasil    # validasi semua rute, tulis CSV hitungan
python kode/stats.py hasil           # proporsi, selang Wilson, uji statistik -> results.json
python kode/figures.py hasil gambar  # gambar 1-5
python kode/make_content.py hasil content.json  # isi naskah dari hasil
node kode/paper.js content.json gambar naskah.docx
python kode/crosscheck.py hasil naskah.docx content_numbers.json  # cocokkan angka naskah dengan hitung ulang
```

`analyze.py` membutuhkan sekitar 3 menit untuk delapan snapshot.

## Isi folder `hasil/`

| Berkas | Isi |
|---|---|
| `country_summary.csv` | Jumlah rute Valid/Invalid/NotFound per negara ASEAN, versi IP, snapshot |
| `as_summary.csv` | Status setiap AS (negara ASEAN) per snapshot |
| `invalid_detail.csv` | Setiap rute Invalid beserta jenisnya (length = lebih spesifik dari maxLength; origin = AS asal tidak cocok) |
| `global_summary.csv` | Status seluruh rute global per versi IP, serta rute AS Indonesia yang tidak teratribusi |
| `meta.csv` | Ukuran data per snapshot |
| `country_props.csv`, `country_props_combined.csv`, `as_trend.csv`, `id_as_size.csv`, `compare_latest.csv`, `as_compare_latest.csv`, `global_props.csv`, `id_invalid_by_snapshot.csv` | Tabel turunan untuk naskah |
| `results.json` | Statistik uji (Cochran–Armitage, khi-kuadrat, Cohen h, Cramér V) |

## Definisi singkat

- Rute: pasangan prefiks–AS asal dari pfx2as; rute multi-origin dipecah, rute AS-set dikeluarkan.
- Negara prefiks: blok alokasi APNIC (allocated/assigned) yang memuat prefiks secara utuh. Negara AS: catatan ASN APNIC.
- Valid/Invalid/NotFound: RFC 6811; VRP AS0 tidak pernah menghasilkan Valid (RFC 6483).
