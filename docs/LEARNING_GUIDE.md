# Panduan Belajar - Intelligent Demand Forecasting

Status: disetujui owner 2026-12-19; implementasi belum dimulai. Panduan ini adalah peta belajar, belum laporan hasil. Bahasa Indonesia untuk materi owner; istilah teknis tetap Inggris bila lebih akurat.

## 1. Cara Memakai Panduan Ini

- Setiap task penting punya laporan belajar di `docs/learning/` yang menjawab 12 pertanyaan wajib (lihat template di bawah).
- Setiap akhir milestone menyediakan 2-3 pertanyaan pemahaman, 1 latihan praktik kecil, file yang perlu dipelajari, perintah reproduksi, dan saran eksperimen mandiri.
- Latihan tidak dikerjakan otomatis oleh agent kecuali owner meminta bantuan. Jika owner meminta bantuan, berikan petunjuk dulu, bukan jawaban langsung.
- Urutan konsep mengikuti kebutuhan task nyata, dari lingkungan Python sampai deployment. Jangan menghafal definisi tanpa menghubungkannya ke data dan hasil proyek.

## 2. Urutan Konsep Belajar

| Tahap | Konsep | Kaitan di proyek |
|---|---|---|
| Fondasi | Python environment, uv, packaging, reproducible setup | ENV-001, `pyproject.toml`, `uv.lock` |
| Data dasar | Struktur data, Pandas atau Polars, tipe data, missing values | DATA-001, DATA-002, data dictionary |
| Kualitas data | Validasi schema, duplikat, kontinuitas tanggal, outlier, zero sales | Laporan validasi, keputusan subset |
| EDA | Statistik deskriptif, distribusi, tren, musiman, intermittency | EDA-001, grafik dan implikasi modeling |
| Time series | Forecast origin, cutoff, horizon, komponen musiman | Problem definition dan split |
| Baseline | Naive, seasonal naive, moving average | BASE-001, benchmark awal |
| Metrik | MAE, RMSE, WAPE, bias, RMSSE, denominator nol | EVAL-001, perbandingan model |
| Validasi temporal | Walk-forward, rolling-origin, holdout, data leakage | EVAL-001, semua eksperimen |
| Feature engineering | Lag, rolling, kalender, event, harga, kategorikal, available at prediction time | ML-001 |
| ML | Supervised learning, tree-based models, gradient boosting, overfitting | ML-002 |
| Optimasi | Hyperparameter, early stopping, pencarian yang hemat | ML-002, hanya jika perlu |
| Interpretasi | Feature importance, error analysis per segmen, korelasi bukan kausal | ML-003 |
| Ketidakpastian | Interval prediksi, coverage, keterbatasan (fase lanjut) | Setelah core pipeline tervalidasi |
| Serving | FastAPI, validasi request, kontrak API, artifact versioning | API-001, API-002 |
| Operasional | Experiment tracking, drift, realized error, retraining, deployment | Phase 7, gated |

## 3. Checkpoint per Milestone

### Milestone 0 (Phase 0, sekarang)

Pertanyaan pemahaman:

1. Mengapa pembagian data acak tidak boleh dipakai untuk time series? Berikan contoh kebocoran konkret.
2. Apa bedanya penjualan tercatat dan permintaan sebenarnya? Mengapa perbedaan ini penting untuk dataset M5?
3. Mengapa baseline harus dibuat sebelum LightGBM? Metrik apa yang dipakai untuk memilih model dan mengapa bukan satu metrik saja?

Latihan praktik: pilih satu produk dan satu toko dari dataset M5 (setelah Phase 1), tulis tiga kalimat masalah perkiraan untuk pasangan tersebut: target, satuan, horizon, dan informasi apa yang tersedia saat ramalan dibuat. Jangan menghitung skor apa pun dulu.

File untuk dipelajari: `docs/PROJECT_SPEC.md`, `docs/data/DATASET_RESEARCH.md`, `docs/decisions/ADR-002-dataset-selection.md`, `docs/decisions/ADR-003-temporal-validation.md`.

Reproduksi: belum ada yang bisa dijalankan; langkah akan ditambahkan mulai Phase 1.

Saran eksperimen mandiri: bandingkan secara manual prediksi naive dan seasonal naive untuk satu deret pendek 14 hari. Tulis prediksi di kertas atau spreadsheet, lalu cocokkan dengan output kode saat BASE-001 selesai.

### Milestone 1 (Phase 1, setelah approval)

Pertanyaan: mengapa Parquet lebih hemat dari CSV? Mengapa raw data tidak boleh diubah? Apa arti checksum?

Latihan: jalankan ulang pipeline preprocessing ke folder sementara dan bandingkan checksum output.

### Milestone 2 (Phase 2)

Pertanyaan: pola musiman apa yang terlihat dan bagaimana mengeceknya? Mengapa zero sales bisa berarti dua hal berbeda?

Latihan: buat satu grafik baru untuk produk yang belum ditampilkan, lalu jelaskan implikasinya.

### Milestone 3 (Phase 3)

Pertanyaan: bagaimana origin dan cutoff bekerja pada horizon 28 hari? Mengapa WAPE dan RMSSE bisa memberi kesimpulan berbeda?

Latihan: hitung MAE dan WAPE manual untuk 5 angka, bandingkan dengan fungsi proyek.

### Milestone 4 (Phase 4)

Pertanyaan: fitur mana yang paling rawan bocor? Apa arti fitur lag 7 pada horizon 28?

Latihan: ubah nilai penjualan setelah origin pada fixture uji, pastikan fitur tidak berubah.

### Milestone 5 (Phase 5)

Pertanyaan: bagaimana memastikan API memberi fitur yang sama dengan training? Apa isi metadata artifact yang membuat model bisa direproduksi?

Latihan: kirim request valid dan invalid ke API lokal, catat kode respons.

### Milestone 6 (Phase 6)

Pertanyaan: apakah angka dashboard sama dengan API? Bagaimana membedakan riwayat dan ramalan pada grafik?

Latihan: bandingkan angka satu produk di dashboard dengan respons API.

## 4. Template Laporan Belajar (Bahasa Indonesia)

Setiap task penting menulis laporan di `docs/learning/` dengan 12 pertanyaan:

1. Apa masalah yang diselesaikan?
2. Mengapa task ini diperlukan?
3. Konsep apa yang digunakan?
4. Bagaimana konsep tersebut bekerja secara intuitif?
5. Bagaimana implementasinya secara teknis?
6. Mengapa pendekatan ini dipilih?
7. Apa alternatif yang tersedia?
8. Apa hasil aktualnya?
9. Bagaimana cara membaca dan menginterpretasikan hasilnya?
10. Apa keterbatasan dan potensi kesalahannya?
11. File atau bagian kode mana yang perlu dipelajari?
12. Bagaimana cara menjalankannya kembali secara mandiri?

Gunakan diagram, rumus dengan penjelasan, contoh angka kecil, grafik, walkthrough kode, perbandingan sebelum-sesudah bila relevan. Mulai dari intuisi, lanjut ke detail teknis.

## 5. Laporan Belajar Phase 0

Laporan lengkap ada di `docs/learning/PHASE_0_LEARNING_REPORT.md`.
