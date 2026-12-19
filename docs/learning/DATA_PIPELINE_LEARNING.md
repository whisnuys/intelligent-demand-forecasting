# Laporan Belajar DATA-002: Dari CSV Mentah ke Parquet yang Bisa Dipercaya

## 1. Tujuan

Mengubah lima file CSV M5 mentah (total 450,47 MB untuk 10 toko) menjadi tabel Parquet yang rapi untuk satu toko `CA_1` tanpa mengubah data mentah, tanpa membocorkan holdout, dan dengan bukti setiap sel cocok.

## 2. Konsep yang Perlu Dipahami

- **Data mentah itu immutable.** File di `data/raw/m5/` hanya dibaca, permission `-r--r--r--`, diabaikan Git. Kalau pipeline salah, perbaiki kodenya dan jalankan ulang dari mentah, bukan edit CSV.
- **Wide vs long.** CSV penjualan berbentuk lebar: satu baris per seri, 1.941 kolom harian `d_1`..`d_1941`. Bentuk panjang menyimpan satu baris per (seri, hari, unit) = 5.918.109 baris, lebih mudah difilter dan di-join. Di Parquet, angka disimpan sebagai uint16 (0–65535) sehingga hanya 2 byte per nilai, bukan teks.
- **Tabel dimensi.** `series.parquet` memetakan `series_id` 0–3048 ke nama item/departemen/kategori; `calendar.parquet` memetakan `day_index` ke tanggal, minggu, hari, event, SNAP. Penjualan tidak mengulang string panjang.
- **Nol bukan kosong.** Sel kosong berarti data hilang; nol berarti tercatat tidak ada penjualan (bisa tidak ada pembeli atau stok habis). Jangan diisi rata-rata. Di data toko ini 63,76% sel nol pada seluruh 1.941 hari.
- **Harga mingguan bisa tidak ada barisnya.** `sell_prices.csv` hanya memuat kombinasi toko-item-minggu yang punya catatan harga; 698.412 baris ada dari 859.818 kemungkinan. Minggu yang absen adalah struktur data, bukan harga kosong yang perlu dikarang.
- **Validasi = pemeriksaan yang bisa gagal.** Setiap aturan punya status pass/warn/fail. Contoh: tanggal kalender harus berurutan tanpa celah; tidak boleh ada (seri, hari) ganda; penjualan tidak boleh negatif. Ada 29 pemeriksaan, semuanya lulus pada eksekusi final.
- **Rekonsiliasi sel-per-sel.** Setelah menulis Parquet, kita baca kembali dan bandingkan semua 5.918.109 nilai dengan matriks CSV terpilih: jumlah total 7.832.248 unit, 3.773.330 nol, semuanya identik.
- **Checksum dan reproduksi.** SHA-256 file Parquet dicatat. Saat pipeline dijalankan ulang dari mentah, lima file menghasilkan ukuran dan SHA-256 yang sama persis. Ini bukti byte-nya deterministik, bukan sekadar “jumlah barisnya mirip”.
- **Peak RSS.** Memori puncak proses sekitar 831 MiB (sekitar 0,83 GiB) pada mesin 16 GiB. CSV lebar dibaca per potongan 1.024 baris; hanya baris `CA_1` yang disimpan.

## 3. Aturan Pemilihan Subset

- **Toko:** dipilih hanya dari metadata: semua toko punya 3.049 item, 7 departemen, 3 kategori, dan cakupan harga untuk semua item. Aturan tie-break alfabetis memilih `CA_1`. Tidak melihat penjualan atau performa.
- **Katalog ML:** ambil 20 item teratas per departemen berdasarkan total unit pada `d_1`–`d_1801` saja, yaitu sebelum target validasi pertama `d_1802`. Hasilnya 140 seri (20 di tiap dari 7 departemen). Ini mencegah pemilihan produk berdasarkan hasil validasi/holdout.
- **Risiko:** 140 item laris tidak mewakili ekor panjang. Karena itu baseline tetap dihitung pada semua 3.049 seri toko, dan metrik dilaporkan terpisah menurut scope serta segmen volume/intermitensi.

## 4. Pertanyaan Pemahaman

1. Mengapa nol penjualan tidak boleh diganti rata-rata penjualan seri?
2. Mengapa memilih toko berdasarkan total penjualan tertinggi berisiko untuk validitas cerita evaluasi?
3. Apa gunanya checksum file Parquet jika jumlah baris sudah sama?
4. Mengapa 161.406 kombinasi seri-minggu harga yang tidak ada tidak diisi nol atau harga terakhir di file Parquet?
5. Apa beda scope “seluruh toko” dan “140 seri katalog ML”, dan mengapa keduanya dilaporkan?

## 5. Latihan Praktis

Buka `reports/metrics/data_validation.json`. Cari pemeriksaan `sales_validation_vs_evaluation_full` dan `raw_to_parquet_value_reconciliation`. Tulis berapa baris/sel yang dibandingkan dan berapa ketidakcocokan. Lalu jalankan `.venv/bin/python scripts/run_data_pipeline.py` dan bandingkan lima SHA-256 di `data/processed/m5/manifest.json` sebelum/sesudah; buktikan sama. Baca `data/processed/m5/ml_series.parquet` dengan pandas dan hitung jumlah item per departemen serta tier volume (46 tinggi, 47 sedang, 47 rendah).

## 6. Reproduksi

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
.venv/bin/python scripts/run_data_pipeline.py
.venv/bin/pytest -q tests/test_data_validation.py
```

Keluaran: `reports/metrics/data_validation.json`, `data/processed/m5/manifest.json`, lima Parquet terproses. Data mentah tidak berubah.
