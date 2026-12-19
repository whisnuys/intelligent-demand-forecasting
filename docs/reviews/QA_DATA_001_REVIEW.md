# QA Review - QA DATA-001: Independent Review of M5 Acquisition and Provenance

- Task ID: QA-DATA-001 (independent review of DATA-001)
- Reviewer: QA / Reviewer Portfolio (independent)
- Review date: 2026-12-19 (QA verification time). Acquisition and document dates inside the task materials are historical records of the same day by the author and Tech Lead.
- Object of review: DATA-001 acquisition of the five M5 accuracy files, provenance records, checksums, raw-data inspection, and Git hygiene, against `docs/TASKS.md` (DATA-001 spec), `docs/reviews/QA_STRATEGY.md` (Phase 1 gate, section 3), `AGENTS.md`, `docs/data/M5_PROVENANCE.md`, and `docs/tasks/DATA-001.md`.
- Scope limits respected: QA performed read-only inspection of raw data, recomputed checksums, queried public metadata APIs and a public web page, and checked Git status. QA installed no packages, produced no Parquet, ran no preprocessing, trained nothing, committed nothing, and pushed nothing. Changes are limited to this review file. QA did not sign in to Kaggle and did not accept any rules.

## 1. Verdict

**PASS: DATA-001 is technically ready**, with one Medium licensing finding (documented by the author, now sharpened by QA verification) and Low notes. All measurable claims in `docs/data/M5_PROVENANCE.md` and `docs/tasks/DATA-001.md` that QA could recompute were reproduced exactly.

- No Critical or High findings.
- The Medium finding concerns the chain of title behind the Zenodo mirror's CC BY 4.0 declaration. It does not block DATA-002 or local, non-commercial research use, but it must be resolved by an owner-led license review before any public demo, published metric dataset, or derived-data release.
- This review does not approve any commit or push. The DATA-001 documentation changes are uncommitted in the working tree; Tech Lead and owner handle commits.

## 2. Files and State Reviewed

- Raw data (local, ignored): `data/raw/m5/` - `m5-forecasting-accuracy.zip`, `calendar.csv`, `sales_train_evaluation.csv`, `sales_train_validation.csv`, `sample_submission.csv`, `sell_prices.csv`. All six files have mode `-r--r--r--` (read-only), as claimed.
- Documentation: `docs/data/M5_PROVENANCE.md`, `docs/tasks/DATA-001.md`, `data/README.md`, `data/raw/README.md`, `data/processed/README.md`, `docs/data/README.md`, `docs/data/DATASET_RESEARCH.md`, `docs/decisions/ADR-002-dataset-selection.md`, `README.md`, `docs/TASKS.md`, `docs/PROGRESS.md`.
- Git state: one commit exists (`9e034ce`, the owner-approved ENV-001 initial commit) with remote `git@github.com:whisnuys/intelligent-demand-forecasting.git`. DATA-001 work is uncommitted: modified `README.md`, `docs/PROGRESS.md`, `docs/TASKS.md`, `docs/data/README.md`, `docs/data/DATASET_RESEARCH.md`, `docs/decisions/ADR-002-dataset-selection.md`; new `docs/data/M5_PROVENANCE.md` and `docs/tasks/DATA-001.md`. Consistent with the report's claim of no commit in this task.

## 3. QA Reproduction (commands and actual results, 2026-12-19)

### 3.1 Archive and per-file checksums - all reproduced exactly

| Command | Actual result |
|---|---|
| `unzip -tq m5-forecasting-accuracy.zip` | `No errors detected in compressed data` |
| `md5 -q` on the archive | `86f57416a314197f40a17cc6fc60cbb4` - matches Zenodo API metadata |
| `shasum -a 256` on the archive | `0349ba38...25dd12f5` - matches report |
| `md5` on the five CSVs | All five match the provenance table exactly (`3ffeab29...`, `b806dfc9...`, `26a366a2...`, `c281a69d...`, `08c591ca...`) |
| `shasum -a 256` on the five CSVs | All five match the provenance table exactly |
| `wc -l` | 1,970 / 30,491 / 30,491 / 60,981 / 6,841,122 header-inclusive lines = the claimed 1,969 / 30,490 / 30,490 / 60,980 / 6,841,121 data rows |
| `ls -l` sizes | 103,469 / 121,736,518 / 120,007,726 / 5,228,786 / 203,395,785 bytes; CSV total 450,472,284 bytes = 450.47 MB - matches; local footprint 498,481,447 bytes with archive |

### 3.2 Read-only streaming inspection (Python standard library) - all reproduced exactly

- `calendar.csv`: 14 columns; 1,969 data rows; `d_1`..`d_1969`; dates 2011-01-29..2016-06-19; 1,969 unique dates and a 1,969-day span, i.e. zero gaps. Boundary days confirmed: `d_1`=2011-01-29, `d_1913`=2016-04-24, `d_1914`=2016-04-25, `d_1941`=2016-05-22, `d_1942`=2016-05-23, `d_1969`=2016-06-19. Blanks only in event columns (1,807 / 1,807 / 1,964 / 1,964); SNAP columns take only 0/1; event types Cultural, National, Religious, Sporting; 30 distinct `event_name_1`, 4 distinct `event_name_2`. All match.
- `sales_train_evaluation.csv`: 1,947 columns (6 metadata + `d_1`-`d_1941`); 30,490 rows, 30,490 unique IDs, 3,049 items, 10 stores (CA_1-CA_4, TX_1-TX_3, WI_1-WI_3), 3 states, 3 categories, 7 departments. 59,181,090 sales cells; 0 blank, 0 negative, 0 non-integer; 40,241,819 zeros = 68.00%. All match.
- `sales_train_validation.csv`: 1,919 columns (6 metadata + `d_1`-`d_1913`); 30,490 rows; 58,327,370 cells; 0 blank/negative/non-integer; 39,777,094 zeros = 68.20%. All match.
- `sample_submission.csv`: 29 columns; 60,980 rows = 30,490 `_validation` + 30,490 `_evaluation` IDs, all unique; all 1,707,440 forecast cells are zero with no non-numeric cell. All match.
- `sell_prices.csv`: 4 columns; 6,841,121 rows, 0 malformed rows, 0 blank or non-positive prices; 10 stores, 3,049 items; 282 distinct weeks `11101`-`11621`; minimum 0.01, maximum 107.32. All match.
- Cross-file consistency (sampled): QA compared metadata (excluding the `id` column, whose `_validation`/`_evaluation` suffix differs by design) and the first 1,913 daily values for every 100th row (305 rows): 0 mismatches; base IDs (suffix stripped) match across all 30,490 rows. The report's full-population 0-mismatch claim was verified by QA on this 1% sample, not in full (see section 6).

### 3.3 Source metadata (Zenodo API) - reproduced exactly

- Record 12636070: title "M5 Forecasting Accuracy dataset", DOI 10.5281/zenodo.12636070, creators `Kaggle`, publication date 2024-07-03, access right `open`, license `cc-by-4.0`, description "Taken over from [Kaggle M5 data page]", file `m5-forecasting-accuracy.zip` size 48,009,163 with `md5:86f57416a314197f40a17cc6fc60cbb4`. Every field matches `M5_PROVENANCE.md` section 1.
- Record 10203108 (University of Nicosia, "M5 dataset"): open access, license field `None` (exactly as the provenance document states), five CSVs whose published MD5s match the local extracted files byte-for-byte. The cross-mirror verification claim is real and is strong evidence of authenticity.

### 3.4 Git hygiene - reproduced

- `git check-ignore -v` shows `data/raw/m5/calendar.csv` and the zip matched by `.gitignore:20:data/raw/*`.
- `git status --porcelain --ignored data/raw/m5` reports only `!! data/raw/m5/`; no raw file appears as untracked or staged anywhere in `git status --porcelain`.
- No credentials or secrets exist in the new documents; no Kaggle credential was used (none was available or required).

### 3.5 Kaggle competition rules text - now independently verified by QA

Static fetches of the Kaggle rules page return only a JavaScript shell (browser and archive.org snapshots both). QA therefore opened the public rules page in the browser (no sign-in, no rule acceptance) and read section **B.7 "COMPETITION DATA."** directly:

- **A. Data Access and Use:** Competition Data may be accessed and used "for **non-commercial purposes only**, including for participating in the Competition and on Kaggle.com forums, and for academic research and education."
- **B. Data Security:** participants agree "not to transmit, duplicate, publish, redistribute or otherwise provide or make available the Competition Data to any party not participating in the Competition."

QA assessment: the summary in `docs/data/DATASET_RESEARCH.md` and ADR-002 ("Section B.7 limits data use to non-commercial purposes and prohibits redistribution to non-participants") is **accurate**. This closes Phase 0 finding F-2's "rules text unverified" gap for M5 at the summary level.

## 4. Findings

| ID | Severity | Finding | Evidence | Required action |
|---|---|---|---|---|
| F-1 | Medium | The usable license for the project's copy rests on a third-party mirror's CC BY 4.0 declaration, not on a verified chain of title. Zenodo record 12636070 is uploaded by an unknown third party (metadata creator field says "Kaggle", description says "taken over from Kaggle"), while the QA-verified Kaggle rules prohibit participants from making the Competition Data available to non-participants. A public mirror redistributing the data is in tension with that restriction, and its CC BY 4.0 label cannot be treated as authoritative for data whose upstream rights holders are Kaggle/University of Nicosia/Walmart. QA does not give legal advice and makes no legal determination. | Zenodo API records 12636070 and 10203108 (section 3.3); QA-verified B.7 text (section 3.5); `docs/data/M5_PROVENANCE.md` section 1 "Licensing caveat" (already records both claims honestly). | Keep the current posture exactly: raw data stays local, read-only, uncommitted, never redistributed. Before any public demo, publication of derived data, or dataset redistribution, the owner must do a documented license review (or accept the documented risk in writing). Local non-commercial research use may proceed in the meantime. Owner decision; does not block DATA-002. |
| F-2 | Low | The report's full-population cross-file consistency claim (all 30,490 validation rows equal evaluation metadata and first 1,913 sales values) was verified by QA only on a 1% sample (305 rows, 0 mismatches) plus all base IDs. The full 58-million-cell comparison was not independently rerun by QA. | QA reproduction section 3.2; `docs/tasks/DATA-001.md` "Testing and Validation". | None required. DATA-002's validation suite should include the full cross-file check as an automated test, which will close this permanently. Executioner, DATA-002. |
| F-3 | Low | The archive member timestamps are 2020-06-01 14:59, i.e. the files predate both Zenodo records (2023/2024). This is consistent with the "taken over from Kaggle" story (Kaggle M5 was published in 2020), but it also underlines that provenance is mirror-based; nothing here certifies the uploader's relationship to the rights holders. | `unzip -l` timestamps; Zenodo record dates. | Covered by F-1's license review. No separate action. |
| F-4 | Low | The owner's direction was to download without joining the competition. The acquisition therefore bypassed the original access-control flow (Kaggle sign-in + rule acceptance) in favor of a public mirror. The documents record this honestly and no access control was bypassed technically (the mirror is public). QA notes it as a governance nuance for the owner's license review, not as a rule violation by the agents. | Owner messages 2026-12-19 ("tidak perlu ikut kompetisi"); `M5_PROVENANCE.md` section 1. | Fold into F-1's owner license review. |
| F-5 | Low | `git status --porcelain` shows `?? data/` and `?? artifacts/` because the folder-marker READMEs under `data/` and `artifacts/` are untracked (they were deliberately excluded from the ENV-001 initial commit per Tech Lead's report). Anyone reviewing Git status sees untracked directories that contain only markers plus ignored raw data. | `git status --porcelain`; `.gitignore` `data/raw/*` with `!data/raw/README.md`. | No action needed now; the pending documentation commit will fold the new/modified docs in. Tech Lead, at the next commit. |

No Critical or High findings. The Phase 1 QA_STRATEGY gate for acquisition ("raw data provenance, checksums, and license handling verified; raw data absent from version control") is satisfied at the level this phase can satisfy it, with the license chain caveat explicitly documented and carried forward.

## 5. Positive Verifications (summary)

1. Every checksum, byte size, and row count claimed in the provenance document was recomputed by QA and matched exactly, including the archive MD5 against Zenodo's published metadata and the five per-file MD5s against the independent University of Nicosia record.
2. The zip integrity test passes; the compressed size (48.01 MB) versus extracted CSV total (450.47 MB) is consistent, and the extracted total now corroborates the Kaggle data-tab size recorded in Phase 0 research (Phase 0 finding F-1 can be closed as verified-in-substance: the inventory and total size match the plan).
3. All data facts QA scanned reproduce exactly: calendar continuity and boundary dates, series/item/store/category/department/state counts, zero share (68.00% evaluation, 68.20% validation), absence of blank/negative/non-integer sales cells, sample submission template properties, price table coverage and bounds.
4. Zenodo metadata (license, creator, dates, description, file MD5) matches the provenance document field-for-field, including the honest note that record 10203108 declares no license.
5. The Kaggle rules summary (non-commercial use; no redistribution to non-participants, section B.7) is now QA-verified from the live public rules page text.
6. Git hygiene is correct: raw data fully ignored and unstaged; raw files read-only on disk; no secrets anywhere in the new documents.
7. Documentation consistency: `M5_PROVENANCE.md`, `DATA-001.md`, `README.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `DATASET_RESEARCH.md`, and ADR-002 all agree on status (Under Review, QA pending), the owner's no-competition direction, the Zenodo source, and the license caveat. No document claims QA approval.
8. The author's methodological honesty is notable: estimates were replaced by measurements, the mirror-license caveat was volunteered rather than hidden, and no legal conclusion was invented.

## 6. Unverified Items (not tested by QA)

1. Full-population validation-versus-evaluation equality (58,327,370 compared cells): verified by QA only on a 1% sample plus all base IDs; F-2.
2. Kaggle data-tab displayed figures (file list and 450.47 MB) were not re-fetched from Kaggle by QA (JS-only page, no sign-in); they are corroborated by the extracted byte total and the two Zenodo records.
3. Nothing about the mirror uploader's identity or authority over the data can be verified by technical means; that is inherent to the mirror route and belongs to F-1's license review.
4. Whether any public redistribution of the Zenodo archive itself is lawful is a legal question outside QA's competence.
5. Downstream steps (preprocessing, Parquet, subset selection, ML packages, training) have not been performed and are not reviewed here.

## 7. Verification of Earlier Findings

- **Phase 0 QA-001 F-1 (M5 file inventory and 450.47 MB size unverifiable without sign-in):** now closed in substance. QA verified the five-file inventory and the 450,472,284-byte extracted total against the plan, corroborated by two independent Zenodo records with matching MD5s.
- **Phase 0 QA-001 F-2 (license terms unverified):** substantially advanced. The M5 rules summary is now QA-verified from the live public page (section 3.5). The residual risk moves to F-1 of this review (chain of title behind the mirror's CC BY 4.0 claim), which is the correct, narrower remainder and requires an owner decision only before publication.
- **Phase 0 QA-001 F-3 (plotting/frontend packages unverified):** unchanged; not touched by DATA-001.
- **Phase 0 QA-001 F-4 (IJF citation year), F-5 ("section 13" reference), F-7 (8 GB vs 16 GB wording):** still open, still Low and non-blocking; not touched by DATA-001.
- **Phase 0 QA-001 F-6 (no project LICENSE):** resolved on 2026-12-19; the repository now carries an MIT `LICENSE` chosen per owner direction ("rekomendasimu"), and README states the code license is separate from M5 data terms. Verified present in the working tree/commit history.
- **ENV-001 QA findings F-1 (exact-equality Python pin) and F-2 (workaround path examples):** unchanged; not touched by DATA-001.
- No earlier finding was contradicted by DATA-001 work.

## 8. Next Steps (for Tech Lead and owner)

1. Record this verdict and set DATA-001 status in `docs/TASKS.md`, the DATA-001 task report QA section, and `docs/PROGRESS.md` (Tech Lead; outside QA's change scope).
2. Surface F-1 to the owner as the standing licensing condition: local non-commercial use may proceed; any public demo, derived-data publication, or redistribution needs a documented owner license decision first. No purchase, sign-in, or owner action is needed for DATA-002 to start.
3. Proceed to DATA-002 (validation and Parquet subset) under the existing workspace and scope rules; include the full cross-file consistency check as an automated test there (F-2).
4. Keep the raw files read-only and ignored by Git; never commit, redistribute, or publish them or the archive.
