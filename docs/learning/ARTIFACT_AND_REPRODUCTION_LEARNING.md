# Laporan Belajar API-001: Artefak, Checksum, dan Reproduksi

## 1. Apa yang Dibuat?

Setelah model dipilih dan holdout dinilai sekali, model dilatih ulang dengan konfigurasi yang sama memakai seluruh label sampai `d_1941` (22 Mei 2016). Hasilnya disimpan lokal di `artifacts/mvp/`:

- `bundle.json`: snapshot untuk API berisi 140 seri toko `CA_1`; tiap seri punya 56 hari riwayat (`d_1886`–`d_1941`, 28 Maret–22 Mei 2016) dan 28 hari ramalan (`d_1942`–`d_1969`, 23 Mei–19 Juni 2016). Total 7.840 titik riwayat dan 3.920 titik ramalan.
- `bundle.sha256`: hash SHA-256 dari byte persis `bundle.json`. Hash ini membuktikan file tidak berubah, bukan membuktikan model bagus.
- `model.txt`: model native LightGBM (300 pohon) dan `model.sha256`.
- `metadata.json`: nama/versi model, 37 fitur dan urutannya, parameter, origins latih, jendela holdout/validasi, daftar seri, ringkasan evaluasi, batasan.
- `bundle.json` memuat `schema_version: 1`, `model` (nama, versi, origin, generated_at UTC), `metrics` (21 entri WAPE validasi saja untuk 7 model × horizon 7/14/28), dan `series`.

## 2. Mengapa Ada Banyak Lapisan Verifikasi?

- **Checksum** memastikan byte tidak berubah. Jika satu karakter JSON diubah, sidecar tidak cocok.
- **Kontrak/skema** memastikan bentuk benar: versi 1, horizon hanya 7/14/28, tanggal berurutan tanpa celah, riwayat 56 hari berakhir di origin, ramalan 28 hari dimulai sehari setelah origin, unit tidak negatif, tidak ada seri ganda.
- **Metadata fitur** memastikan urutan 37 fitur saat training sama dengan saat prediksi. Kalau urutan tertukar, model bisa menghasilkan angka tanpa error tetapi artinya salah; karena itu loader menolak daftar fitur yang basi.
- **Originalitas model** dicek dengan membaca ulang teks model native di proses baru dan memprediksi ulang 140×28 baris; hasilnya harus sama dengan ramalan di bundle.
- **Freeze fingerprint** membuktikan konfigurasi, subset, dan kode penilaian tidak diubah setelah holdout dibuka. Memilih model lalu mengubah kode setelah melihat holdout akan merusak bukti.

## 3. Angka Aktual yang Perlu Diingat

- Versi: `lgbm_tweedie_calendar_price` / `gbt-20261219-01`.
- Origin ekspor: 22 Mei 2016 (`d_1941`); riwayat 28 Maret–22 Mei 2016; ramalan 23 Mei–19 Juni 2016.
- `bundle.json` 920.002 byte; SHA-256 `6f8fbc80bb5444a3af50a68e1b86d03773469aae0d839affeeb04a22ac094dad`.
- `model.txt` 1.115.086 byte; SHA-256 `4ed4c990f376bbb7410f86d477a0220c18409577b30b4b73aeee36e0705363ec`.
- 140 seri, 7.840 riwayat, 3.920 ramalan, 21 metrik WAPE validasi; metrik holdout tidak dimasukkan ke field `metrics` bundle melainkan disimpan di metadata/laporan.
- Waktu latih ulang ekspor 17,92 detik; inferensi 0,02 detik untuk 3.920 baris; puncak memori sekitar 598 MiB.

## 4. Mengapa Ramalan 23 Mei–19 Juni Tidak Memakai Penjualan Masa Depan?

Fitur riwayat pada origin 22 Mei hanya membaca penjualan sampai 22 Mei. Untuk hari target 23 Mei–19 Juni, yang dipakai adalah kalender/event/SNAP yang memang diketahui lebih dulu dan harga terakhir yang teramati sampai minggu origin. Tidak ada label penjualan setelah 22 Mei di data mentah, dan ekspor tidak mengasumsikan penjualan masa depan nol atau diketahui.

## 5. Pertanyaan Pemahaman

1. Apa bedanya checksum `bundle.sha256` dengan laporan WAPE?
2. Mengapa riwayat di bundle harus 56 hari tepat berakhir di origin, bukan 55 atau 57?
3. Mengapa field `metrics` di bundle hanya memuat WAPE validasi, sedangkan WAPE holdout ada di metadata?
4. Apa yang terjadi jika API memuat model dengan urutan fitur berbeda? Bagaimana metadata membantu mencegahnya?
5. Mengapa timestamp `generated_at` bisa berubah saat ekspor diulang, tetapi prediksi seharusnya sama?

## 6. Latihan Praktis

Jalankan verifikasi checksum manual dan baca sidecar:

```sh
cd "/Users/whisnuys/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting"
shasum -a 256 artifacts/mvp/bundle.json
cat artifacts/mvp/bundle.sha256
.venv/bin/python - <<'PY'
from pathlib import Path
from demand_forecasting.training.artifacts import load_and_verify_bundle, load_mvp_artifact
root = Path('.')
bundle = load_and_verify_bundle(root/'artifacts/mvp/bundle.json', root/'artifacts/mvp/bundle.sha256', expected_series=140)
print(bundle['model'])
print(len(bundle['series']), len(bundle['metrics']), bundle['series'][0]['item_id'])
booster, metadata = load_mvp_artifact(root)
print(booster.num_trees(), metadata['model']['version'])
PY
```

Lalu ubah satu angka di salinan sementara `bundle.json` (jangan file asli) dan buktikan `load_and_verify_bundle` menolak checksum. Kembalikan salinan jika perlu; file asli tidak boleh diedit.
