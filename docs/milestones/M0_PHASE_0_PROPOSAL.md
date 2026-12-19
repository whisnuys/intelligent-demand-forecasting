# Milestone 0 - Proposal Phase 0: Discovery and Project Planning

Status: **Phase 0 selesai.** Owner menyetujui proposal pada 2026-12-19 dan review QA independen menyatakan lulus.
Disusun: 2026-12-17. Semua isi adalah usulan dan belum diimplementasikan.

## Ringkasan Eksekutif

Proyek **Intelligent Demand Forecasting** akan memprediksi penjualan unit harian per produk per toko untuk 7, 14, dan 28 hari ke depan, membandingkan model machine learning dengan baseline sederhana secara adil, lalu menyajikannya lewat API dan dashboard minimal. Rekomendasi dataset: **M5 Forecasting** (Kaggle, University of Nicosia dan Walmart) dengan subset lokal yang tetap dan terdokumentasi. Fase ini hanya menghasilkan rencana, riset, dan keputusan; belum ada kode, data, training, atau deployment.

## Tujuan Milestone

Menjadi kontrak bersama sebelum implementasi: masalah apa yang diselesaikan, data apa yang dipakai, bagaimana kebenaran ramalan diukur, apa saja yang masuk MVP, apa yang tidak dikerjakan, dan bagaimana proyek diaudit serta dipelajari.

## Deliverables dan Status 22 Item Phase 0

| # | Item | Lokasi |
|---|---|---|
| 1 | Project problem statement | `docs/PROJECT_SPEC.md` bagian 1 |
| 2 | Business use case | `docs/PROJECT_SPEC.md` bagian 2 |
| 3 | Formal forecasting problem definition | `docs/PROJECT_SPEC.md` bagian 3 |
| 4 | Dataset research and comparison | `docs/data/DATASET_RESEARCH.md` bagian 2-3 |
| 5 | Recommended dataset and justification | `docs/data/DATASET_RESEARCH.md` bagian 1, 4; ADR-002 |
| 6 | Realistic MVP scope | `docs/PROJECT_SPEC.md` bagian 4 |
| 7 | Explicit out-of-scope features | `docs/PROJECT_SPEC.md` bagian 4.1 |
| 8 | Proposed architecture and data flow | `docs/ARCHITECTURE.md` bagian 1-3 |
| 9 | Justified technology stack | `docs/PROJECT_SPEC.md` bagian 6; ADR-001, 004, 005 |
| 10 | Lightweight uv development environment | ADR-001; rencana di `docs/PROJECT_SPEC.md` bagian 6 |
| 11 | Native development strategy without Docker | ADR-006; AGENTS.md bagian 4 |
| 12 | Machine learning methodology | `docs/PROJECT_SPEC.md` bagian 3; ADR-003, 004 |
| 13 | Temporal validation and evaluation strategy | `docs/PROJECT_SPEC.md` bagian 3.1-3.2; ADR-003 |
| 14 | Proposed forecasting baselines | `docs/PROJECT_SPEC.md` bagian 3.3 |
| 15 | Measurable success criteria | `docs/PROJECT_SPEC.md` bagian 7 (target usulan, bukan hasil) |
| 16 | Detailed development roadmap | `docs/ROADMAP.md` |
| 17 | Milestone-based task backlog | `docs/TASKS.md` |
| 18 | Documentation and repository structure | `docs/PROJECT_SPEC.md` bagian 10; README.md |
| 19 | Structured learning roadmap | `docs/LEARNING_GUIDE.md` |
| 20 | QA and review strategy | `docs/reviews/QA_STRATEGY.md` |
| 21 | Risks, assumptions, unresolved questions | `docs/PROJECT_SPEC.md` bagian 8-9 |
| 22 | Estimated computational and resource requirements | `docs/data/DATASET_RESEARCH.md` bagian 6; `docs/ROADMAP.md` resource section |

Laporan belajar Phase 0 dalam Bahasa Indonesia: `docs/learning/PHASE_0_LEARNING_REPORT.md`.

## Hasil Aktual

- Package dokumentasi Phase 0 sudah ditulis di folder kerja yang dikonfirmasi: `~/Documents/Projects/Individu/AI:ML/intelligent-demand-forecasting`.
- Observasi lingkungan: macOS x86_64, RAM 16 GB, 8 logical CPU, Python 3.15.3, `uv` belum terpasang. Ini pengukuran aktual, bukan estimasi.
- Riset dataset memakai sumber primer: halaman Kaggle M5, paper IJF tentang M5, halaman overview dan rules Favorita, halaman Kaggle Rossmann, halaman UCI Online Retail II. Semua diakses 2026-12-17 dan dicatat di dokumen riset.
- Beberapa angka Favorita dan Rossmann berasal dari sumber sekunder dan ditandai perlu verifikasi terhadap file asli di Phase 1.
- Belum ada eksperimen, skor model, pengukuran waktu training, penggunaan memori data, atau hasil bisnis. Tidak ada angka yang dikarang.

## Keputusan Teknis Utama (Usulan)

1. **Dataset M5 dengan subset lokal.** Satu-satunya kandidat yang punya unit sales harian per produk per toko, riwayat 2011-2016, kalender event, harga, dan SNAP. Komputer tetap ringan karena subset dibatasi pada toko dan produk tertentu. Konsekuensi: bukan hasil leaderboard penuh, aturan penggunaan M5 perlu dikonfirmasi di DATA-001, data mentah disimpan lokal, dan cakupan M5 terbatas pada retailer yang diteliti.
2. **Validasi temporal.** Rolling-origin backtest di dalam riwayat sebelum holdout; 28 hari terakhir adalah holdout yang diskor sekali setelah model dipilih. Tidak ada random split. Ini mencegah klaim akurasi palsu.
3. **Baseline sebelum LightGBM.** Naive, seasonal naive mingguan, dan moving average dijadikan pembanding dengan data, tanggal, dan horizon yang sama. Jika LightGBM tidak menang, itu dilaporkan jujur.
4. **Metrik utama WAPE.** Alasan: mudah dijelaskan dan stabil untuk volume besar. Dilengkapi MAE, RMSE, bias, RMSSE bila sesuai, serta evaluasi per horizon dan segmen. WAPE tidak terdefinisi saat total aktual nol, sehingga kasus itu dilaporkan terpisah.
5. **Arsitektur modular monolith.** Python dengan uv dan Python 3.15.3 (direvisi dari usulan awal 3.12 setelah pengecekan wheel), data mentah CSV tetap lokal, data olahan Parquet, artifact model diberi versi dan checksum, API FastAPI, dashboard Next.js minimal. Tanpa Docker, database, atau MLflow sampai ada bukti kebutuhan.
6. **Deployment ditunda dan digated.** Belum ada deployment sekarang. Di Phase 7 native Ubuntu VPS dengan Nginx dan systemd dibandingkan dengan Docker secara tertulis; hanya opsi yang disetujui owner yang diimplementasikan. Publikasi demo publik butuh izin terpisah dan pengecekan lisensi data.

## Batasan dan Risiko yang Diketahui

- Penjualan tercatat hanya proksi permintaan. M5 tidak menyediakan stok atau data stockout, jadi zero sales tidak bisa dibedakan antara tidak ada pembeli dan barang habis.
- M5 hanya satu retailer besar Amerika dengan 10 toko dan tiga kategori produk; generalisasi terbatas.
- DATA-001 akan mengonfirmasi aturan penggunaan dan distribusi dataset M5. Data mentah disimpan lokal dan dikecualikan dari Git.
- Akses M5 butuh akun Kaggle owner dan persetujuan aturan kompetisi di Phase 1. Ini aksi owner yang diperlukan, bukan hal yang bisa dilewati agent.
- Kaggle menampilkan 450,47 MB saat riset awal. DATA-001 akan mengukur ukuran unduhan dan file hasil ekstrak; penggunaan memori akan diukur saat pengolahan. Rencana subset satu toko dan produk terpilih adalah mitigasi, dengan Rossmann sebagai fallback yang butuh approval owner karena mengubah scope menjadi store-level saja.

## Temuan QA

QA-001 lulus dengan 3 temuan Medium dan 4 Low. QA mengonfirmasi kelengkapan 22 item, rancangan validasi berdasarkan waktu, dan tersedianya paket inti untuk CPython 3.15.3 dari metadata. DATA-001 akan memeriksa daftar, ukuran, dan aturan penggunaan file M5; ENV-001 akan menguji instalasi paket dasar. [Laporan lengkap QA](../reviews/QA_PHASE_0_REVIEW.md).

## Dokumentasi

- Ringkasan ini: `docs/milestones/M0_PHASE_0_PROPOSAL.md`
- Spesifikasi dan batasan: `docs/PROJECT_SPEC.md`
- Riset dataset: `docs/data/DATASET_RESEARCH.md`
- Arsitektur: `docs/ARCHITECTURE.md`
- Roadmap dan backlog: `docs/ROADMAP.md`, `docs/TASKS.md`
- Keputusan: `docs/decisions/` ADR-001 sampai ADR-006
- QA: `docs/reviews/QA_STRATEGY.md`
- Laporan task: `docs/tasks/PLAN-001-phase-0.md`; template: `docs/tasks/TEMPLATE.md`
- Belajar: `docs/LEARNING_GUIDE.md`, `docs/learning/PHASE_0_LEARNING_REPORT.md`
- Progres: `docs/PROGRESS.md`
- Aturan repo: `AGENTS.md`; gambaran publik: `README.md`; ignore rules: `.gitignore`

## Learning Checkpoint

Pertanyaan pemahaman:

1. Mengapa random split tidak sah untuk data time series? Jelaskan satu contoh kebocoran fitur.
2. Apa beda penjualan dan permintaan? Mengapa M5 tidak cukup untuk mengklaim permintaan tanpa batas stok?
3. Mengapa memilih WAPE sebagai metrik utama, dan apa keterbatasannya?

Latihan praktik: hitung MAE, bias, dan WAPE manual untuk aktual [5, 0, 3] dan ramalan [4, 1, 5]. Tulis perhitungan sebelum memakai kalkulator.

File untuk dipelajari: `docs/PROJECT_SPEC.md` bagian 1-4 dan 7; `docs/data/DATASET_RESEARCH.md`; ADR-002, ADR-003, ADR-004; `docs/learning/PHASE_0_LEARNING_REPORT.md`.

Reproduksi: belum ada perintah runtime. Laporan belajar bagian 12 mencantumkan perintah read-only untuk mengecek klaim lingkungan.

Saran eksperimen mandiri: tulis prediksi naive dan seasonal naive untuk satu deret 14 hari, lalu cocokkan dengan kode saat BASE-001 selesai.

## Milestone Berikutnya yang Disarankan

Phase 1 - Project Foundation and Data Engineering: ENV-001 (initialize repo lokal dan environment uv Python 3.15.3), DATA-001 (owner login Kaggle, terima rules, unduh M5, catat checksum), DATA-002 (validasi dan preprocessing ke Parquet subset). Laporan task tetap menjadi dokumentasi wajib. Tidak ada training atau aplikasi di Phase 1.

## Approval Owner

Owner memberi persetujuan pada 2026-12-19 untuk scope MVP, dataset M5, rencana stack, dan kelanjutan proyek. Owner juga menanyakan mengapa memakai Python 3.12 dan bukan versi lebih tinggi. Setelah pengecekan ketersediaan wheel pada hari yang sama, ADR-001 direvisi ke CPython 3.15.3; usulan awal 3.12 hanya default konservatif, bukan kebutuhan teknis. Detail bukti ada di `docs/decisions/ADR-001-python-environment.md`.

Persetujuan owner dan review QA-001 memenuhi syarat untuk mulai ENV-001. Penerimaan aturan M5 tetap menjadi langkah owner saat DATA-001.
