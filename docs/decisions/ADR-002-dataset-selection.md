# ADR-002 - Dataset Selection

- Decision ID: ADR-002
- Status: Accepted by owner on 2026-12-19; independent Phase 0 QA review passed
- Date: 2026-12-17
- Research evidence: `docs/data/DATASET_RESEARCH.md`

## Context

The system needs daily retail sales with product and store dimensions, multiple forecast horizons, calendar or promotion information, enough history for seasonality, and feasibility on a consumer CPU with about 8 GB RAM. Data must come from a verifiable public source, and license terms must allow a public portfolio repository without redistributing raw competition data. The owner suggested M5 as one candidate but not an automatic choice.

## Problem

Which dataset should power the MVP while giving technically credible product-level and store-level demand forecasting and keeping compute, legal, and learning risks manageable?

## Considered Alternatives

1. **M5 Forecasting, Kaggle, University of Nicosia and Walmart.** Daily unit sales, 3,049 products, 10 stores, three US states, 2011-01-29 to 2016-06-19, calendar events, prices, SNAP days. Kaggle displayed 450.47 MB during initial research; DATA-001 will verify the archive and extracted file sizes. The [Kaggle rules](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules) limit dataset use to non-commercial purposes and restrict redistribution under section B.7.
2. **Corporación Favorita Grocery Sales Forecasting, Kaggle.** Daily store-item `unit_sales` and `onpromotion` in an Ecuadorian grocery chain. Secondary sources describe about 125 million training rows and a roughly 4 GB full training object in memory. Strong fit but heavy for the MVP and target machine.
3. **Rossmann Store Sales, Kaggle.** Daily store turnover for 1,115 German drugstores over 2013-2015 with promos, holidays, and store metadata. Around one million rows, manageable, but no product dimension and target is revenue, not unit demand.
4. **UCI Online Retail II.** About 1.07 million transaction lines for one UK online giftware retailer, CC BY 4.0. Not a store-level demand panel and lacks promotion, holiday, and stock data.

## Selected Option

Adopt **M5 Forecasting** through a fixed local subset. Keep raw files immutable and local, not committed and not redistributed. Define subset in Phase 1 by store metadata and pre-holdout volume rules; document selection and generalizability limits. Use Rossmann only as a fallback with owner approval.

On 2026-12-19, the owner reaffirmed M5 after reviewing newer alternatives. [FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) is a candidate for a follow-up seven-day evaluation with stockout annotations. Its 90 training days and seven evaluation days suit that use case. M5 provides 5.4 years of daily sales for repeated backtests at the MVP horizons of 7, 14, and 28 days.

On the same day, the owner instructed to download M5 without joining the Kaggle competition. DATA-001 acquired the five M5 accuracy files from public Zenodo record 12636070 (metadata license CC BY 4.0, creator listed as Kaggle) without a Kaggle login and verified their MD5s against the University of Nicosia Zenodo record 10203108. Provenance and the caveat that original Kaggle competition rules remain separately recorded are in [M5_PROVENANCE.md](../data/M5_PROVENANCE.md). Raw files stay local and uncommitted.

## Justification

- Combines product x store x day unit sales, calendar data, and a multi-year daily history.
- Peer-reviewed data description and official competitors' guide provide unusually strong documentation for learning and defense.
- Official forecast horizon of 28 days maps naturally to 7, 14, and 28 day horizons.
- Feasible with typed Parquet, single-store starting subset, and column pruning.
- Raw data can stay out of Git under competition rules, so no redistribution is needed.

## Consequences

- Requires the owner's Kaggle account and acceptance of M5 competition rules in Phase 1.
- Raw data cannot be committed or reposted; derived aggregate figures, metrics, and artifacts metadata can be shared subject to rules review. Any public demo or dataset hosting needs separate license review.
- Results on a subset are not full M5 leaderboard results and must be labeled as subset results.
- No inventory, stockout, or lead time fields: sales are a proxy for demand.
- US-only data: no Indonesian retail representativeness claim.

## Limitations

- One retailer with an everyday low price strategy; low external validity to small or promotion-heavy retailers.
- Zeros may combine no demand with stockouts.
- Weekly observed prices are not necessarily future-known prices; feature design must respect this.
- Favorita and Rossmann counts from secondary sources still require verification if they become primary; M5 properties were verified from primary sources and must be confirmed again against downloaded files.

## Conditions for Revisiting

- Owner cannot access Kaggle or accept M5 rules.
- Measured memory or runtime on the actual subset makes the MVP impractical.
- Owner chooses a different retail context or has an authorized proprietary dataset.
- A dataset change requires owner approval and an updated ADR.
