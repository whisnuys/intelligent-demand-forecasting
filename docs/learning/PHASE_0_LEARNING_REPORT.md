# Laporan Belajar Phase 0 - Discovery and Project Planning

Task: PLAN-001
Status: disetujui owner pada 2026-12-19 dan lulus review QA independen.
Untuk: owner (pembelajar)
Catatan: belum ada model, dataset yang diunduh, atau skor aktual. Semua angka di bagian contoh ditandai sebagai ilustrasi.

## 1. Apa masalah yang diselesaikan?

Phase 0 menjawab pertanyaan sebelum menulis kode: bisnis ingin memutuskan apa, ramalan apa yang dibutuhkan, data mana yang layak, bagaimana mengukur kebenaran ramalan, dan risiko apa yang harus dijaga.

Contoh masalah nyata: sebuah toko menjual ribuan barang. Stok terlalu banyak berarti modal menganggur dan barang bisa kedaluwarsa; stok terlalu sedikit berarti kehilangan penjualan. Ramalan per produk per toko membantu planner memperkirakan kebutuhan beberapa minggu ke depan. Sistem yang akan dibangun menjawab: berapa unit produk tertentu yang akan terjual di toko tertentu pada 7, 14, dan 28 hari ke depan.

## 2. Mengapa task ini diperlukan?

Tanpa definisi yang jelas, tim bisa sibuk membangun model yang menjawab pertanyaan salah, memakai validasi yang bocor, atau melaporkan angka yang tidak bisa dipertanggungjawabkan. Phase 0 menghasilkan kontrak bersama: scope MVP, metrik utama, strategi validasi, pilihan dataset, dan batas apa yang tidak dikerjakan.

## 3. Konsep apa yang digunakan?

- **Demand forecasting:** memperkirakan permintaan masa depan dari data historis.
- **Sales versus demand:** penjualan tercatat adalah bukti transaksi, bukan selalu permintaan sebenarnya. Jika barang habis, permintaan bisa lebih tinggi dari penjualan.
- **Granularity:** tingkat detail ramalan, di sini produk x toko x hari.
- **Horizon:** berapa hari ke depan ramalan dibuat (7, 14, 28 hari).
- **Temporal validation:** pengujian dengan urutan waktu yang benar, tidak mengocok data.
- **Baseline:** model sederhana pembanding sebelum model rumit.
- **Metrik error:** cara mengukur selisih ramalan dan aktual.
- **Data leakage:** informasi masa depan atau informasi yang tidak tersedia saat meramal ikut masuk ke pelatihan atau evaluasi.
- **MLOps ringan:** kebiasaan dan alat agar eksperimen, model, dan deployment bisa direproduksi serta dipantau.

## 4. Bagaimana konsep tersebut bekerja secara intuitif?

Bayangkan meramal cuaca besok. Anda tidak boleh melihat catatan cuaca minggu depan untuk menyusun ramalan besok. Pada time series, versi "mengintip" ini sering tidak sengaja terjadi. Misalnya memakai rata-rata penjualan 30 hari yang dihitung dari seluruh dataset, padahal pada hari ramalan dibuat 10 hari terakhir belum terjadi. Angka validasinya bisa terlihat bagus, tetapi di dunia nyata ramalan itu tidak bisa dibuat.

Temporal validation meniru urutan nyata: hari ini kita hanya tahu penjualan sampai tanggal T. Kita membuat ramalan untuk T+1 sampai T+28. Setelah 28 hari berlalu, barulah kita tahu aktualnya dan menghitung error. Proses ini diulang di beberapa "tanggal mulai" berbeda agar tidak bergantung pada satu periode keberuntungan.

Baseline bekerja seperti pengecekan kewajaran: apakah model canggih benar-benar lebih baik daripada "besok sama dengan minggu lalu"? Jika tidak, model canggih belum memberi nilai.

## 5. Bagaimana implementasinya secara teknis?

Phase 0 belum mengimplementasikan kode. Yang sudah ada adalah rancangan teknis:

- Dataset rekomendasi: M5 (Kaggle, University of Nicosia dan Walmart), subset lokal.
- Validasi: rolling-origin backtest, dengan 28 hari terakhir sebagai holdout yang tidak disentuh sampai model dipilih.
- Baseline: naive, seasonal naive mingguan, moving average.
- Kandidat ML: LightGBM dengan fitur lag, rolling, kalender, event, dan harga yang tersedia saat prediction time.
- Metrik utama: WAPE. Sekunder: MAE, RMSE, bias, RMSSE bila sesuai.
- Penyimpanan: CSV mentah tetap lokal dan tidak diubah, Parquet untuk data olahan, artifact model lokal dengan metadata dan checksum.
- Antarmuka: FastAPI untuk prediksi, dashboard Next.js minimal untuk visualisasi.

Rumus metrik penting:

- **MAE** = rata-rata |y - ŷ|. Contoh ilustrasi: aktual [10, 0, 4], ramalan [8, 2, 4]. Error absolut = [2, 2, 0], MAE = 4/3 = 1,33 unit.
- **Bias** = rata-rata (ŷ - y). Contoh di atas: [8-10, 2-0, 4-4] = [-2, 2, 0], bias = 0. Artinya error positif dan negatif saling menutupi, bukan berarti tiap ramalan tepat.
- **WAPE** = jumlah |y - ŷ| dibagi jumlah |y|. Contoh di atas: 4 / 14 = 0,286 atau 28,6% dari total aktual. Jika total aktual nol, WAPE tidak terdefinisi dan harus dilaporkan eksplisit.
- **RMSE** = akar dari rata-rata (y - ŷ) kuadrat. Contoh: (4 + 4 + 0)/3 = 2,667, RMSE = 1,63 unit. Error besar dihukum lebih berat daripada MAE.

Mengapa WAPE primer? Karena WAPE membaca total unit yang meleset relatif terhadap volume total, mudah dijelaskan ke planner, dan tidak meledak hanya karena ada deret dengan penjualan nol. Kekurangannya: produk dengan penjualan sangat kecil bisa tampak sepele secara agregat, maka kita tetap melihat error per segmen.

## 6. Mengapa pendekatan ini dipilih?

- M5 punya unit sales harian per produk per toko, variabel kalender dan harga, serta penjelasan ilmiah yang kuat. Ini paling sesuai dengan kebutuhan produk dan toko.
- Validasi temporal mencegah klaim akurasi palsu.
- Baseline dulu mencegah overengineering dan memberi angka pembanding yang jujur.
- LightGBM ramah CPU dan cukup untuk data tabular; belum perlu deep learning.
- Tanpa Docker pada tahap awal mengurangi beban setup di komputer kecil.
- Laporan eksperimen lokal dulu mencegah tooling seperti MLflow sebelum benar-benar dibutuhkan.

## 7. Apa alternatif yang tersedia?

- **Favorita:** sangat kaya dan product-level, tetapi sekitar 125 juta baris menurut sumber sekunder, berat untuk MVP.
- **Rossmann:** ringan, tetapi hanya total penjualan per toko (bukan unit per produk), sehingga mengurangi inti kapabilitas proyek.
- **Online Retail II:** lisensi ramah, tetapi berupa log transaksi satu toko online tanpa dimensi jaringan toko dan promosi.
- **Random split atau k-fold biasa:** mudah tetapi bocor untuk data waktu.
- **Deep learning:** belum ada bukti perlu; mahal secara data dan waktu.
- **Docker atau database:** menambah kompleksitas sebelum ada kebutuhan terukur.

## 8. Apa hasil aktualnya?

Belum ada eksperimen atau skor model. Hasil aktual yang terukur sejauh ini hanya observasi lingkungan pada 2026-12-17: macOS x86_64, RAM 16 GB, 8 logical CPU, Python 3.15.3, `uv` belum terpasang. Folder proyek masih kosong sebelumnya; sekarang berisi dokumen Phase 0. Tidak ada data yang diunduh, tidak ada dependensi yang dipasang, tidak ada training, tidak ada deployment.

## 9. Bagaimana cara membaca dan menginterpretasikan hasilnya?

Skor model nanti dibaca sebagai perbandingan yang adil: model dan baseline diuji pada deret, tanggal, dan horizon yang sama. WAPE lebih rendah lebih baik, tetapi harus dicek per horizon dan per kelompok produk. Model yang hanya unggul di rata-rata agregat tetapi memburuk di produk lambat laku atau memiliki bias sistematis tidak otomatis dipilih. Hasil buruk atau kalah dari baseline adalah temuan yang sah dan tetap dilaporkan.

## 10. Apa keterbatasan dan potensi kesalahannya?

- M5 hanya satu retailer Amerika, 10 toko, tiga kategori; tidak mewakili toko kecil atau Indonesia.
- M5 tidak punya informasi stok habis. Penjualan nol bisa berarti tidak ada permintaan atau habis; proyek tidak boleh mengklaim mengukur unconstrained demand.
- Aturan kompetisi M5 perlu dikonfirmasi di DATA-001. Data mentah disimpan lokal. Hasil pada subset tidak bisa langsung dibandingkan dengan leaderboard kompetisi yang memakai dataset lengkap.
- Backtest tidak menjamin performa masa depan jika pola berubah.
- Rencana metrik dan subset masih usulan; angka aktual apa pun harus diukur, bukan dikira-kira.
- Dataset lain belum diuji langsung; angka Favorita dan Rossmann sebagian berasal dari sumber sekunder dan harus diverifikasi jika dipakai.

## 11. File atau bagian kode mana yang perlu saya pelajari?

Belum ada kode. Mulai dari:

- `docs/PROJECT_SPEC.md` bagian 3 (problem definition, metrik, validasi temporal) dan bagian 4 sampai 7.
- `docs/data/DATASET_RESEARCH.md` untuk alasan pemilihan dataset.
- `docs/ARCHITECTURE.md` untuk alur data dan batas leakage.
- `docs/decisions/ADR-002-dataset-selection.md`, `ADR-003-temporal-validation.md`, `ADR-004-model-strategy.md`.
- `docs/reviews/QA_STRATEGY.md` untuk melihat bagaimana kualitas akan diaudit.

## 12. Bagaimana cara menjalankannya kembali secara mandiri?

Phase 0 tidak memiliki perintah eksekusi. Untuk memeriksa ulang klaim lingkungan secara mandiri:

```sh
which uv && uv --version
python3 --version
sysctl -n hw.memsize hw.ncpu
uname -m
ls docs
```

Perintah setup proyek dan reproduksi data akan ditambahkan di laporan task Phase 1 setelah owner menyetujui proposal.

## Latihan Mandiri

1. Jelaskan dengan kata sendiri mengapa rata-rata bergerak yang dihitung dari seluruh dataset untuk validasi adalah kebocoran.
2. Untuk aktual [5, 0, 3] dan ramalan [4, 1, 5], hitung MAE, bias, dan WAPE manual. Cek dengan kode saat EVAL-001 tersedia.
3. Tulis satu keputusan bisnis yang tidak boleh diklaim dari dataset ini, beserta alasannya.

Petunjuk: untuk nomor 2, bias memakai (ramalan - aktual), WAPE membandingkan total error absolut dengan total aktual. Jika ragu, tulis rumusnya dulu sebelum memasukkan angka.
