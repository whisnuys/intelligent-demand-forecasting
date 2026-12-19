# Laporan Belajar BASE-001 & EVAL-001: Backtest Waktu dan Metrik

Semua angka di bawah adalah hasil aktual pada toko `CA_1`, empat origin validasi (`d_1801`, `d_1829`, `d_1857`, `d_1885`), horizon langsung 28 hari. Holdout `d_1914`–`d_1941` tidak dipakai.

## 1. Konsep yang Perlu Dipahami

- **Origin T** adalah akhir hari T; ramalan dibuat untuk T+1 sampai T+28. Pada setiap origin, model/baseline hanya boleh melihat penjualan sampai T.
- **Rolling-origin validation** mengulang ramalan di beberapa titik waktu. Ini lebih jujur daripada satu split atau random split karena menguji kestabilan di beberapa periode.
- **Naive** membawa nilai terakhir ke semua 28 hari. **Seasonal naive 7** memakai nilai hari yang sama seminggu sebelumnya. **Moving average 28** merata-ratakan 28 hari terakhir dan memakainya untuk semua horizon.
- **WAPE** = total error absolut dibagi total penjualan aktual. WAPE 0,576 berarti total error absolut sekitar 57,6% dari total unit aktual. **MAE** dalam unit; **RMSE** menghukum error besar lebih kuat; **bias** = rata-rata (ramalan − aktual); **relative bias** = total (ramalan − aktual) / total aktual; **RMSSE** membagi error kuadrat dengan skala error naive satu langkah tiap seri.
- Bila total aktual = 0, WAPE dan relative bias tidak terdefinisi; laporkan `None`, jangan paksa nol. Bila skala RMSSE = 0 (seri konstan), baris itu dikecualikan dan jumlahnya dilaporkan.

## 2. Hasil Aktual Baseline

| Scope | Naive WAPE h28 | Seasonal naive | Moving average 28 |
|---|---:|---:|---:|
| Seluruh toko (3.049 seri) | 1,0376 | 0,8857 | **0,7567** |
| 140 seri katalog ML | 0,8304 | 0,6769 | **0,5754** |

Moving average mengalahkan baseline lain di semua empat origin pada seluruh toko. Pada 140 seri yang sama, moving average adalah pembanding utama ML dengan WAPE 0,5754. Naive paling buruk karena tidak menangkap level permintaan yang berubah.

## 3. Mengapa Harus Baris yang Identik?

Model ML tidak boleh dibandingkan dengan angka baseline seluruh toko kalau model hanya dinilai pada 140 seri laris. Penjualan 140 seri laris jauh lebih tinggi per seri; WAPE bisa terlihat lebih baik semata karena populasinya berbeda. Karena itu baseline dihitung ulang pada 140 seri yang sama, origin yang sama, tanggal yang sama, dan fungsi metrik yang sama.

## 4. Pertanyaan Pemahaman

1. Mengapa WAPE 0,7567 pada seluruh toko tidak boleh langsung dibandingkan dengan WAPE model pada 140 seri?
2. Apa bedanya bias −0,0491 unit dengan WAPE 0,7567?
3. Jika total penjualan aktual suatu kelompok nol, apa yang harus dilaporkan untuk WAPE?
4. Mengapa moving average lebih baik daripada naive di data ini?

## 5. Latihan Praktis

Hitung manual MAE, RMSE, WAPE, bias untuk aktual `[1, 2, 3, 4]` dan ramalan `[1, 1, 4, 2]`. Cocokkan dengan test `tests/test_metrics.py` (MAE 1, RMSE √1,5, WAPE 0,4, bias −0,5). Lalu buka `reports/metrics/baselines_all_store_metrics.csv`, filter `breakdown=volume_tier`, `horizon=28`, dan jelaskan mengapa WAPE seri volume rendah lebih tinggi.

## 6. Reproduksi

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
.venv/bin/python scripts/run_baselines.py
.venv/bin/pytest -q tests/test_metrics.py tests/test_splits_baselines.py
```
