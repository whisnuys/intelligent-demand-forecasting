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

1. **M5 Forecasting, Kaggle, University of Nicosia and Walmart.** Daily unit sales, 3,049 products, 10 stores, three US states, 2011-01-29 to 2016-06-19, calendar events, prices, SNAP days. Kaggle displayed 450.47 MB during initial research; DATA-001 will verify the archive and extracted file sizes. Kaggle data tab marks it "Subject to Competition Rules"; exact terms to confirm after login, with non-commercial research use expected and no redistribution.
2. **Corporación Favorita Grocery Sales Forecasting, Kaggle.** Daily store-item `unit_sales` and `onpromotion` in an Ecuadorian grocery chain. Secondary sources describe about 125 million training rows and a roughly 4 GB full training object in memory. Strong fit but heavy for the MVP and target machine.
3. **Rossmann Store Sales, Kaggle.** Daily store turnover for 1,115 German drugstores over 2013-2015 with promos, holidays, and store metadata. Around one million rows, manageable, but no product dimension and target is revenue, not unit demand.
4. **UCI Online Retail II.** About 1.07 million transaction lines for one UK online giftware retailer, CC BY 4.0. Not a store-level demand panel and lacks promotion, holiday, and stock data.

## Selected Option

Adopt **M5 Forecasting** through a fixed local subset. Keep raw files immutable and local, not committed and not redistributed. Define subset in Phase 1 by store metadata and pre-holdout volume rules; document selection and generalizability limits. Use Rossmann only as a fallback with owner approval.

## Justification

- Only candidate with product x store x day unit sales plus forecast-time covariates and long daily history.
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
