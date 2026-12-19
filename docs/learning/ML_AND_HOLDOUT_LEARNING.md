# Laporan Belajar ML-001 sampai EVAL-002: Fitur, LightGBM, Validasi, Holdout

Semua angka di laporan ini aktual dari toko `CA_1`, 140 seri katalog ML, empat origin validasi sebelum holdout, dan satu holdout setelah model dibekukan.

## 1. Rangkaian yang Perlu Dipahami

1. **Fitur aman-leakage (ML-001)**: pada origin T kita hanya tahu penjualan sampai T. Fitur riwayat memakai lag dan rata-rata bergerak yang berakhir di T. Fitur kalender target (hari, bulan, event, SNAP) berasal dari tabel kalender yang memang diketahui lebih dulu. Harga memakai harga terakhir yang teramati sampai minggu origin, bukan harga minggu depan.
2. **Direct multi-horizon (ML-002)**: satu model LightGBM menerima fitur `horizon` 1–28 dan langsung meramalkan hari T+h. Model tidak memakai ramalan hari sebelumnya sebagai input hari berikutnya.
3. **Tiga kandidat L2 lalu satu Tweedie**: menambah kalender menurunkan WAPE h28 dari 0,6136 menjadi 0,5476. Menambah harga hanya menurunkan tipis ke 0,5467. Ketiganya L2 punya bias positif di atas 5%; Tweedie (loss untuk data non-negatif yang banyak nol) menurunkan WAPE ke 0,5440 dan bias ke 4,34%.
4. **Kriteria dipilih sebelum holdout**: kandidat harus mengalahkan baseline WAPE h28, menang di minimal 2 dari 4 origin, dan |bias relatif| <= 5%. Tweedie satu-satunya yang lolos. Kandidat L2 calendar dan price tetap dilaporkan sebagai gagal guard meskipun WAPE-nya lebih baik dari baseline.
5. **Error analysis (ML-003)**: model menang di tier volume tinggi/menengah/rendah, tetapi sedikit kalah pada segmen interminten (1,1423 vs 1,1376) dan FOODS_1 (0,7352 vs 0,7206). Ini harus ditulis, bukan disembunyikan.
6. **Freeze**: sebelum holdout, fingerprint konfigurasi+kode dicatat (`ef95a0f5…`). Holdout tidak boleh dipakai memilih fitur, model, atau ambang.
7. **Holdout sekali (EVAL-002)**: origin `d_1913`, target `d_1914`–`d_1941`. Model dilatih dengan target sampai `d_1913` saja, kalender target diketahui, lalu aktual holdout dimuat terpisah setelah ramalan dibuat. WAPE h28 model **0,4848** vs moving average **0,5308** (perbaikan relatif 8,67%); bias relatif +2,42%. Segmen interminten dan FOODS_1/HOBBIES_2 tetap kalah dari moving average.

## 2. Mengapa Tweedie?

Penjualan harian tidak pernah negatif dan banyak nol. Loss kuadrat (L2) cenderung mengejar rata-rata dan pada validasi menghasilkan ramalan yang terlalu tinggi secara sistematis (bias +5,6% sampai +6,6%). Tweedie adalah keluarga distribusi untuk data non-negatif dengan varians terkait rata-rata, cocok untuk besaran seperti unit penjualan; dengan power 1,5 kita hanya menguji satu pilihan wajar, bukan mencari-cari angka sampai holdout bagus. Tweedie memperbaiki WAPE dan bias, meskipun RMSE sedikit lebih tinggi daripada L2 price (6,0262 vs 5,9496). Itu trade-off yang dilaporkan.

## 3. Mengapa Bias Penting?

WAPE mengukur total error absolut; model bisa saja "kurang-lebih seimbang" secara absolut tetapi cenderung selalu meramal lebih tinggi. Jika dipakai untuk stok, bias positif sistematis berarti risiko kelebihan stok. Karena itu ada guard |bias relatif| <= 5%. Model Tweedie lolos di validasi (4,34%) dan holdout (2,42%), tetapi bias per origin berubah-ubah (validasi origin 1885 +10,32%, origin 1829 −2,14%).

## 4. Pertanyaan Pemahaman

1. Mengapa fitur `rolling_mean_7` aman dipakai pada origin T, sedangkan rata-rata penjualan seluruh 2011–2016 tidak aman?
2. Apa perbedaan RMSE, MAE, dan WAPE? Mengapa model Tweedie bisa lebih baik WAPE-nya tetapi RMSE-nya sedikit lebih buruk dari L2 price?
3. Mengapa model calendar L2 tidak dipilih meskipun WAPE-nya 0,5476 lebih baik dari moving average 0,5754?
4. Jika holdout menunjukkan WAPE 0,4848, bolehkah kita lalu mengganti hyperparameter dan mengevaluasi holdout lagi? Mengapa tidak?
5. Mengapa feature importance `item_code` tinggi dalam jumlah split tetapi bukan berarti produk itu "penyebab" penjualan?

## 5. Latihan Praktis

Buka `reports/metrics/comparison_validation.csv`, filter `breakdown=overall`, `horizon=28`. Urutkan berdasarkan WAPE lalu oleh relative_bias. Jelaskan mengapa urutan berdasarkan WAPE berbeda dari kandidat yang lolos kriteria. Lalu buka `reports/metrics/model_selection.json`, cek field `origins_better_than_best_baseline` untuk `lgbm_lags` (1 origin) vs `lgbm_tweedie_calendar_price` (4 origin). Terakhir buka `reports/metrics/holdout_all_models_metrics.csv`, filter breakdown `intermittency`, horizon28, bandingkan model dengan moving average.

## 6. Reproduksi

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
.venv/bin/python scripts/run_ml_validation.py
.venv/bin/python scripts/select_model.py
.venv/bin/python scripts/analyze_results.py
# freeze dan holdout sudah dijalankan sekali; lihat laporan API-001/EVAL-002 sebelum mengulang
```

Catatan: menjalankan ulang holdout membutuhkan sengaja `DEMAND_FORECASTING_ALLOW_HOLDOUT_RERUN=1`; jangan mengubah model setelah melihat hasilnya.
