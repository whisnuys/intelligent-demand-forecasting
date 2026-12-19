# Laporan Belajar EDA-001: Memahami Pola Permintaan

Laporan ini untuk pemilik proyek, ditulis dalam bahasa Indonesia. Status teknis EDA-001 masih menunggu QA independen. Semua angka di sini dihitung dari toko `CA_1`, 3.049 seri, hari `d_1`–`d_1913` (sebelum holdout).

## 1. Yang Perlu Dipahami

- **Penjualan tercatat bukan sama dengan permintaan sebenarnya.** Angka 0 bisa berarti memang tidak ada yang membeli atau barang sedang habis. Data M5 tidak punya kolom stok, jadi kita tidak bisa membedakan keduanya.
- **Data sangat banyak nol.** Dari 5.832.737 sel seri-hari, 3.729.880 (63,95%) bernilai nol. Median penjualan harian satu seri adalah 0, tetapi 10% teratas hari yang laku mencapai 3 unit atau lebih dan maksimumnya 648 unit.
- **Sebagian besar seri jarang laku.** 72,7% seri punya minimal separuh hari bernilai nol. Rata-rata penjualan pada hari yang positif adalah 3,66 unit.
- **Penjualan terkonsentrasi di sedikit produk.** 10% produk teratas menyumbang 52,39% unit; 20% teratas menyumbang 67,84%. Artinya rata-rata toko sangat dipengaruhi produk laris, sementara ekor panjang tetap penting untuk operasi.
- **Hari libur akhir pekan lebih ramai.** Rata-rata total unit per hari: Sabtu 5.064,7 dan Minggu 5.129,7, sedangkan Rabu 3.320,0. Ini alasan fitur hari-dalam-pekan penting.
- **Ada pola musiman dan perubahan level.** Rata-rata harian bulanan terendah Januari (3.877,7) dan tertinggi Agustus (4.290,9). Rata-rata unit per hari juga naik dari 3.147,8 pada 2011 parsial ke 4.402,4 pada 2015, lalu 4.414,4 pada 2016 parsial. Ini observasi, bukan bukti sebab-akibat.
- **Hubungan event, SNAP, dan harga bersifat observasi.** Hari event rata-rata lebih rendah (3.778,7 vs 4.045,6), hari SNAP lebih tinggi (4.282,9 vs 3.897,1), tetapi hari-hari itu bercampur dengan hari lain dalam pekan dan musim. Jangan mengklaim "event menurunkan penjualan" tanpa uji sebab-akibat.
- **Harga jarang berubah mingguan.** Dari 695.363 pasangan minggu berurutan yang punya harga di kedua minggu, 99,084% harganya sama, 0,370% turun, 0,546% naik. Jadi fitur harga mungkin hanya memberi tambahan kecil; itu harus dibuktikan di validasi, bukan diasumsikan.

## 2. Mengapa Ini Penting untuk Model

1. **Metrik utama WAPE masuk akal** karena total aktual jarang nol, sedangkan persentase per baris tidak stabil untuk data banyak nol. Tetap laporkan MAE, RMSE, bias, dan RMSSE.
2. **Baseline moving average kuat** karena penjualan cenderung bertahan di level terdekat dan punya pola mingguan. Model ML harus membuktikan diri mengalahkan baseline ini, bukan hanya mengalahkan tebakan asal.
3. **Model harus memakai kalender target** (hari, bulan, hari ke-tahun, event, SNAP) dan fitur level terbaru (rata-rata bergerak, lag, seberapa lama sejak terakhir laku).
4. **Evaluasi harus dipecah segmen.** Model bisa menang total tetapi kalah pada seri jarang laku. Itu tetap temuan yang harus dilaporkan.
5. **Data latih tidak boleh "menghapus" nol.** Nol adalah observasi. Jangan mengisi nol dengan rata-rata atau menghapus seri jarang laku tanpa alasan yang diuji.

## 3. Pertanyaan Pemahaman

1. Mengapa rata-rata penjualan per sel (1,32 unit) jauh lebih kecil daripada rata-rata pada hari yang laku (3,66 unit)?
2. Jika sebuah model menang WAPE total karena sangat bagus di FOODS_3, apakah itu otomatis berarti model bagus untuk HOBBIES_2? Jelaskan.
3. Mengapa "hari SNAP rata-rata lebih tinggi" belum membuktikan SNAP menyebabkan kenaikan?
4. Apa risiko memakai holdout `d_1914`–`d_1941` untuk memilih fitur atau grafik EDA?

## 4. Latihan Praktis

Jalankan ulang EDA dan buka `reports/metrics/eda_segment_summary.csv`. Hitung sendiri berapa persen seri di tier volume tinggi yang tergolong interminten (jawaban dari data: 231 dari 1.016). Lalu buka `reports/metrics/eda_summary.json` bagian `prices` untuk menjelaskan persentase harga tidak berubah. Tulis satu paragraf "so what" untuk keputusan fitur harga.

## 5. Reproduksi

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
.venv/bin/python scripts/run_eda.py
```

Keluaran: 8 gambar di `reports/figures/`, ringkasan `reports/metrics/eda_summary.json`, serta CSV pendukung. Skrip hanya membaca data terproses sampai `d_1913`; holdout tidak dihitung.
