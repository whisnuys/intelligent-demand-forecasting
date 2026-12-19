# Penutupan MVP lokal

**Selesai pada 19 Desember 2026.** MVP Intelligent Demand Forecasting mencakup pipeline M5, pembanding sederhana, model LightGBM, API, dan dashboard lokal. Dashboard menampilkan prediksi 7, 14, dan 28 hari untuk 140 produk di toko CA_1. [Cara menjalankan](../deployment/LOCAL_RUNBOOK.md)

## Hasil pengujian akhir

| Horizon | LightGBM Tweedie | Rata-rata bergerak |
|---|---:|---:|
| 7 hari | 47,87% | 53,89% |
| 14 hari | 48,23% | 53,32% |
| 28 hari | 48,48% | 53,08% |

WAPE membandingkan total kesalahan absolut dengan total unit terjual. Untuk 28 hari, penurunan kesalahannya 4,60 poin persentase, atau 8,66% secara relatif dari angka sebelum pembulatan. Rata-rata bergerak lebih baik untuk produk yang sering tidak terjual, juga pada departemen FOODS_1 dan HOBBIES_2. Hasil mencakup satu toko dan periode uji 25 April–22 Mei 2016. [Evaluasi akhir](../experiments/EXP-FINAL-holdout.md)

Model yang ditampilkan dashboard dilatih ulang setelah pengujian dengan resep terpilih dan data sampai 22 Mei. Dashboard menampilkan prediksi untuk 23 Mei–19 Juni 2016. Dataset tidak memuat penjualan aktual untuk tanggal prediksi tersebut. [Kartu model](../experiments/MODEL_CARD.md)

## Verifikasi dan batas rilis

QA independen lulus tanpa temuan Critical atau High. QA membangun ulang lingkungan dari lock file, menjalankan 38 tes Python, menghitung ulang nilai WAPE dari prediksi tersimpan, dan mencocokkan dashboard dengan API. Pemeriksaan lint, tipe, dan build frontend juga lulus. Uji lokal ini belum mencakup beban produksi. [Laporan QA](../reviews/QA_LOCAL_MVP_REVIEW.md)

Kode MVP dan hasil pengujian tersedia di workspace lokal. Perubahan MVP belum di-commit atau di-push. CI GitHub dan deployment publik berada di tahap rilis terpisah. Publikasi demo dengan data atau prediksi M5 menunggu verifikasi hak penggunaan. [Status proyek](../PROGRESS.md) · [Provenans M5](../data/M5_PROVENANCE.md)
