# QA Review - QA-001: Independent Review of Phase 0 (PLAN-001)

- Task ID: QA-001
- Reviewer: QA / Reviewer Portfolio (independent)
- Review date: 2026-12-19 (waktu pemeriksaan QA). Tanggal 2026-12-17 di dokumen adalah tanggal historis penyusunan dan riset oleh penulis; tanggal 2026-12-19 adalah tanggal approval owner dan tanggal QA menjalankan verifikasi ulang.
- Object of review: PLAN-001 Phase 0 package (documentation only; no code, no data, no environment was created by the author, and QA created none).
- Criteria used: `docs/reviews/QA_STRATEGY.md` (severity model section 2, Phase 0 gates section 3, output requirements section 4) and `docs/TASKS.md` QA-001 spec.
- Scope limits respected: QA did not start Phase 1, did not install packages, did not download data, did not sign in to Kaggle or accept rules, did not run Git commands, did not deploy. Changes are limited to this review file.

## 1. Verdict

**PASS, dengan temuan non-blocking yang terdokumentasi** (sesuai pilihan verdict di `docs/reviews/QA_STRATEGY.md` section 4).

- Tidak ada temuan Critical atau High.
- 3 temuan Medium dan 4 temuan Low, semuanya sudah mempunyai jalur tindak lanjut yang ditugaskan di dokumen itu sendiri; tidak ada yang memblokir selesainya PLAN-001.
- Semua klaim yang bisa direproduksi QA tanpa akun atau instalasi berhasil direproduksi dan cocok.
- Hal yang belum terverifikasi tercantum di section 6 dan sudah dilabeli jujur oleh dokumen penulis.

## 2. Files Reviewed

25 file, seluruh isi workspace pada saat review (tidak ada file lain):

`AGENTS.md`, `README.md`, `.gitignore`, `artifacts/README.md`, `data/raw/README.md`, `data/processed/README.md`, `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `docs/LEARNING_GUIDE.md`, `docs/data/README.md`, `docs/data/DATASET_RESEARCH.md`, `docs/decisions/ADR-001` sampai `ADR-006` (6 file), `docs/learning/PHASE_0_LEARNING_REPORT.md`, `docs/milestones/M0_PHASE_0_PROPOSAL.md`, `docs/reviews/QA_STRATEGY.md`, `docs/tasks/TEMPLATE.md`, `docs/tasks/PLAN-001-phase-0.md`.

## 3. Method

1. Read-through independen seluruh 25 file.
2. Reproduksi klaim lingkungan di host pada 2026-12-19: `sw_vers`, `uname -m`, `sysctl -n hw.memsize hw.ncpu`, `python3 --version`, `which uv`.
3. Pengecekan ulang klaim ekosistem Python melalui metadata publik: PyPI JSON API (uv, NumPy, Pandas, PyArrow, SciPy, scikit-learn, pydantic-core, LightGBM, Ruff), GitHub API release python-build-standalone.
4. Spot-check sumber primer dataset: halaman UCI Online Retail II di-fetch ulang oleh QA; DOI M5 dicek melalui DOI resolver dan Crossref; DOI UCI dicek melalui DataCite. Halaman Kaggle tidak bisa di-fetch sebagai halaman statis (hanya shell JavaScript, 5.890 byte) dan QA tidak sign in sesuai batasan tugas.
5. Pemindaian tautan internal Markdown semua file `.md` (tidak ditemukan tautan rusak).
6. Rekalkulasi angka: 1.969 hari kalender M5 dihitung ulang dari tanggal; contoh metrik di laporan belajar dihitung ulang manual.
7. Checklist kelengkapan 22 item Phase 0 terhadap tabel lokasi di milestone dan isi dokumen yang ditunjuk.

## 4. Findings

| ID | Severity | Finding | Evidence | Required action / owner |
|---|---|---|---|---|
| F-1 | Medium | Klaim ukuran dan daftar file M5 (total 450,47 MB; `calendar.csv`, `sell_prices.csv`, `sales_train_validation.csv` `d_1`-`d_1913`, `sales_train_evaluation.csv` `d_1`-`d_1941`, `sample_submission.csv`) berasal dari data tab Kaggle dan belum bisa direproduksi QA: halaman Kaggle butuh JavaScript/akun, dan QA dilarang sign in. Angka ini dasar estimasi resource di item 22. | `docs/data/DATASET_RESEARCH.md` section 3.1 dan baris "Size and CPU fit" tabel section 2; `docs/data/DATASET_RESEARCH.md` section 6; percobaan fetch QA 2026-12-19 hanya mengembalikan shell JS. | Verifikasi ulang terhadap file asli di DATA-001 (sudah dijadwalkan dokumen; TECH/Executioner, Phase 1). Tidak memblokir. |
| F-2 | Medium | Status lisensi belum terverifikasi penuh. Teks aturan M5 ("Subject to Competition Rules") belum dibaca karena butuh login dan penerimaan rules; rules Rossmann tidak pernah terverifikasi (rate-limited saat riset, tidak diulang); rules Favorita diklaim terverifikasi penulis 2026-12-17 tetapi QA tidak bisa mereproduksinya dengan metode statis. Karena M5 adalah dataset yang disetujui, risiko lisensi M5 adalah yang material. | `docs/data/DATASET_RESEARCH.md` baris "Access and license" section 2 dan section 3.1-3.3; `README.md` section "Data and licensing"; `AGENTS.md` section 8. | Baca teks rules M5 di DATA-001 saat owner login; keputusan demo publik tetap digated per ADR-006. Tidak memblokir Phase 1 start. |
| F-3 | Low | Stack di tabel `docs/PROJECT_SPEC.md` section 6 memuat paket yang tidak di-cek di ADR-001: Matplotlib, Seaborn, JupyterLab, Polars (opsional), pnpm dan chart library Next.js. ADR-001 jujur membatasi cek ke core stack dan menyatakan Polars belum diverifikasi, tetapi risiko ketidakcocokan cp315 untuk paket plotting belum tercatat sebagai item eksplisit. | `docs/PROJECT_SPEC.md` section 6; `docs/decisions/ADR-001-python-environment.md` paragraf "Polars was not verified..." dan section Limitations. | Tambahkan satu kalimat per paket saat fase terkait menambahkannya (ENV-001/Phase 2), mengikuti kebijakan fallback ADR-001. Executioner, saat paket pertama kali dipakai. |
| F-4 | Low | Sitasi paper IJF pertama ditulis "(2021)". Crossref mencatat terbit tercetak Oktober 2022, International Journal of Forecasting 38(4), 1325-1336; DOI dan judul benar. Paper kedua ditulis (2022) dan konsisten. | `docs/data/DATASET_RESEARCH.md` line 53 dan line 163; cek Crossref QA 2026-12-19 untuk DOI 10.1016/j.ijforecast.2021.07.007. | Perbaiki tahun sitasi ke 2022 (38(4)) atau tambahkan "(published online 2021)" saat dokumen berikutnya disentuh. Executioner, opsional. |
| F-5 | Low | `AGENTS.md` section 5 merujuk "template in `docs/PROJECT_SPEC.md` section 13 of the master instructions". Master instructions tidak ada di repo dan `PROJECT_SPEC.md` hanya punya 12 section; template sebenarnya ada di section 11 dan `docs/tasks/TEMPLATE.md`. Pembaca baru bisa salah cari. | `AGENTS.md` line 47; `docs/PROJECT_SPEC.md` section 11. | Ubah rujukan menjadi "template in `docs/tasks/TEMPLATE.md` (mirrored from owner master instructions)". Tech Lead/Executioner, opsional. |
| F-6 | Low | Tidak ada rencana file LICENSE proyek di struktur target `docs/PROJECT_SPEC.md` section 10. Kode proyek akan dipublikasikan sebagai portfolio, tetapi lisensi kode (berbeda dari lisensi data) belum diputuskan. | `docs/PROJECT_SPEC.md` section 10 (tidak ada entri LICENSE); `AGENTS.md` section 8 hanya membahas lisensi data Kaggle. | Putuskan lisensi kode proyek di ENV-001 dan tambahkan ke struktur. Tech Lead + owner. |
| F-7 | Low | Inkonsistensi kecil ukuran mesin: `docs/data/DATASET_RESEARCH.md` scope dan tabel risiko menyebut "8 GB machine", sedangkan host aktual 16 GB. `docs/PROJECT_SPEC.md` section 9 asumsi #2 sudah menjelaskan keduanya ("about 8 GB RAM or the current 16 GB machine"), jadi ini hanya kerapuhan bacaan, bukan kontradiksi. | `docs/data/DATASET_RESEARCH.md` line 5 dan baris risiko; `docs/PROJECT_SPEC.md` section 8 baris pertama tabel risiko, section 9 asumsi 2; ukuran host QA-verified 17.179.869.184 byte. | Tambahkan keterangan "(target constraint; actual host 16 GB)" pada penyebutan 8 GB berikutnya. Opsional. |

## 5. Positive Verifications (bukti yang berhasil direproduksi QA)

Pada 2026-12-19 QA mereproduksi, tanpa akun dan tanpa instalasi:

1. **Lingkungan host, cocok persis dengan klaim di `docs/PROGRESS.md` section "Environment and Compatibility Observations" dan ADR-001 section Context:** macOS 15.7.9 (build 24G830), x86_64, RAM 17.179.869.184 byte (16 GiB), 8 logical CPU, `python3 --version` = 3.15.3, `uv` tidak ditemukan di PATH.
2. **uv 0.14.0 adalah versi terbaru di PyPI** (dicek ulang via PyPI JSON API): cocok dengan ADR-001.
3. **python-build-standalone release 20261215 (dipublikasi 2026-12-15T21:46:23Z) memuat `cpython-3.15.3+20261215-x86_64-apple-darwin-install_only.tar.gz`** (GitHub API): cocok dengan ADR-001, jadi uv dapat mem-provision CPython 3.15.3 di Intel Mac ini.
4. **Seluruh daftar wheel di ADR-001 "Verification Performed on 2026-12-19" cocok karakter-per-karakter dengan metadata PyPI yang QA cek ulang 2026-12-19:**
   - NumPy 2.5.5: `cp315-cp315-macosx_10_15_x86_64` dan `macosx_14_0_x86_64` ✓
   - Pandas 3.1.2: `cp315-cp315-macosx_10_15_x86_64` ✓
   - PyArrow 26.0.1: `cp315-cp315-macosx_12_0_x86_64` ✓
   - SciPy 1.18.1 dan scikit-learn 1.10.0: wheel cp315 macOS x86_64 ✓
   - pydantic-core 2.50.5: `cp315-cp315-macosx_10_12_x86_64` ✓ (ADR juga menyatakan host memenuhi tag `10_12` ✓)
   - LightGBM 4.7.0: `py3-none-macosx_10_15_x86_64` ✓
   - Ruff 0.17.8: `py3-none-macosx_10_12_x86_64` ✓ (biner macOS x86_64, sesuai deskripsi ADR)
   Kesimpulan QA: revisi Python 3.15.3 di ADR-001 berbasis bukti nyata dan dapat direproduksi, bukan asumsi. Batas ADR-001 sendiri (static check, bukan instalasi) tetap benar dan menjadi tugas ENV-001.
5. **Kelengkapan 22 item Phase 0:** seluruh 22 baris tabel di `docs/milestones/M0_PHASE_0_PROPOSAL.md` menunjuk lokasi yang ada, dan isi lokasi tersebut benar-benar menjawab itemnya (mis. item 13 → `docs/PROJECT_SPEC.md` 3.1-3.2 + ADR-003; item 15 → section 7; item 22 → DATASET_RESEARCH section 6 + ROADMAP resource table). Tidak ada item yang kosong atau hanya judul.
6. **Konsistensi antar dokumen:** status "Phase 0 approved 2026-12-19, QA pending, Phase 1 not started" konsisten di README, AGENTS.md, PROJECT_SPEC, ROADMAP, TASKS, PROGRESS, milestone, task report, dan ADR-001-006. Tidak ada dokumen yang mengklaim QA sudah menyetujui. TASKS.md masih mencantumkan QA-001 "Pending", yang benar saat review ini ditulis.
7. **Tanggal kalender M5:** 2011-01-29 sampai 2016-06-19 inklusif = 1.969 hari, dihitung ulang QA; cocok dengan klaim primary di DATASET_RESEARCH dan struktur d_1-d_1913/d_1941/d_1969 yang dikutip.
8. **Contoh metrik di laporan belajar** (`docs/learning/PHASE_0_LEARNING_REPORT.md` section 5): aktual [10,0,4], ramalan [8,2,4] memberi MAE = 4/3 ≈ 1,33, bias = 0, WAPE = 4/14 ≈ 0,286, RMSE = √2,667 ≈ 1,63. Semua angka benar, dan definisi WAPE/RMSSE (termasuk penanganan denominator nol) konsisten dengan `docs/PROJECT_SPEC.md` section 3.1.
9. **Sumber primer Online Retail II:** halaman UCI di-fetch ulang QA 2026-12-19: 1.067.371 instances, `online_retail_II.xlsx` 43,5 MB, lisensi CC BY 4.0, DOI 10.24432/C5CG6D (DataCite: judul dan tahun 2012 cocok). Klaim di DATASET_RESEARCH section 3.4 akurat.
10. **Paper M5:** DOI 10.1016/j.ijforecast.2021.07.007 resolve dan judul cocok ("The M5 competition: Background, organization, and implementation"); DOI paper kedua juga resolve dengan judul yang dikutip.
11. **Kejujuran angka:** tidak ditemukan satu pun metrik, skor model, waktu training, atau klaim bisnis yang dikarang. Semua angka yang ada adalah observasi lingkungan (QA-reproduced), fakta dataset bersumber (sebagian secondary dilabeli), atau estimasi yang dilabeli eksplisit ("estimates, not measurements").
12. **Batasan scope terpenuhi:** hanya 25 file dokumentasi/konfigurasi ada; tidak ada kode, `.venv`, data, artifact, notebook, atau `.git`. `.gitignore` sudah menutup `data/raw/`, `data/processed/`, `artifacts/`, `.env`, `*.parquet`, `*.csv` dengan pengecualian README.
13. **Keamanan validasi temporal (design review):** ADR-003 dan PROJECT_SPEC 3.2 memilih rolling-origin + holdout 28 hari terakhir yang diskor sekali setelah freeze; preprocessing fit per origin; multi-step langsung tanpa feeding prediksi sebagai observasi; price/calendar harus tersedia sebelum origin dengan flag eksplisit untuk weekly observed price (risiko leakage harga mingguan sudah disebut di ADR-002 dan DATASET_RESEARCH); ARCHITECTURE section 3 menetapkan test yang mengubah nilai masa depan dan memeriksa fitur tidak berubah. Desain ini masuk akal secara ilmiah dan gate QA per fase sudah menunggu implementasinya (BASE-001, ML-001, EVAL-002).
14. **Rancangan metrik dan baseline:** WAPE primer dengan definisi benar dan kasus denominator nol dilaporkan eksplisit; MAE/RMSE/bias/RMSSE sekunder dengan catatan care untuk RMSSE; baseline naive, seasonal naive 7 hari, moving average dengan window pre-declared; semua model dibandingkan pada series, origin, horizon, dan implementasi metrik yang sama; kriteria seleksi pre-declared, bukan satu agregat. Sesuai gate Phase 3-4 di QA_STRATEGY.
15. **Kesesuaian lingkup:** out-of-scope eksplisit (PROJECT_SPEC 4.1) mencakup deep learning, optimasi inventori, multi-tenant, streaming, k8s, retraining otomatis, probabilistik sebagai syarat MVP, Docker di fase awal. MVP tetap besar (satu end-to-end path) tetapi dipecah dalam 8 fase dengan gate QA dan owner di setiap exit, dan subset strategi menjaga mesin 8-16 GB tetap realistis.
16. **Pemisahan tanggal:** tanggal historis (disusun 2026-12-17, akses sumber 2026-12-17, approval 2026-12-19) dipisahkan dengan benar dari waktu pemeriksaan; QA melakukan verifikasinya sendiri pada 2026-12-19 dan mencatatnya di sini.

## 6. Unverified Items (belum terverifikasi oleh QA)

1. Ukuran dan daftar file M5 di data tab Kaggle (450,47 MB, 5 file) - butuh akun Kaggle; lihat F-1.
2. Teks lengkap aturan kompetisi M5 - butuh sign in dan penerimaan rules oleh owner; lihat F-2.
3. Rules Favorita (klaim verifikasi penulis 2026-12-17, tidak direproduksi QA) dan rules Rossmann (tidak pernah terverifikasi); lihat F-2.
4. Angka-angka secondary Favorita dan Rossmann (±125 juta baris, 54 toko, 1.017.209 train rows, dll.) - dilabeli oleh penulis untuk verifikasi di Phase 1 bila jadi dipakai; M5 adalah dataset yang disetujui sehingga tidak memblokir.
5. Instalasi nyata stack di CPython 3.15.3 (`uv sync --locked`, smoke test) - milik ENV-001; pengecekan QA bersifat metadata statis, memperkuat feasibilitas, bukan membuktikan instalasi.
6. Kompatibilitas cp315 untuk Matplotlib, Seaborn, JupyterLab, Polars, dan tooling frontend - lihat F-3.
7. Fakta deskriptif M5 dari paper (3.049 produk, 10 toko, 30.490/42.840 series, WRMSSE) konsisten dengan deskripsi publik yang dikenal dan dengan DOI yang resolve, tetapi angka per-file hanya bisa dikonfirmasi final terhadap file yang diunduh di DATA-001, sesuai rencana dokumen itu sendiri.

## 7. Verification of Earlier Findings

Tidak ada. Ini review QA pertama untuk proyek ini; belum ada temuan sebelumnya yang harus diverifikasi ulang.

## 8. Next Steps (untuk Tech Lead dan owner)

1. Tech Lead merekam verdict ini dan memperbarui status QA-001/PLAN-001 di `docs/TASKS.md` dan section QA di `docs/tasks/PLAN-001-phase-0.md` (perubahan itu di luar scope QA).
2. Temuan F-1 dan F-2 otomatis tertutup oleh checklist DATA-001 (checksum, inspeksi file, pembacaan rules saat owner login); pastikan keduanya masuk acceptance criteria DATA-001 secara eksplisit bila belum.
3. F-3 sampai F-7 bisa dijadwalkan opsional sesuai tabel findings; tidak ada yang menahan ENV-001 dimulai setelah owner memberi lampu hijau Phase 1.
