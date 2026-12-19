# Dataset Research and Recommendation

Status: Phase 0 approved by owner on 2026-12-19; M5 selected as the dataset. Independent Phase 0 QA passed. The public M5 rules were verified on 2026-12-19. After the owner declined competition participation, DATA-001 acquired the five M5 files from a public Zenodo mirror under CC BY 4.0 metadata on 2026-12-19; actual inventory, sizes, checksums, counts, and license caveats are recorded in [M5_PROVENANCE.md](M5_PROVENANCE.md).
Research date: 17 December 2026. Sources were accessed on this date.
Scope: public retail forecasting datasets that fit a CPU-only machine with an 8 GB RAM target (the development host has 16 GB) and can support product-level and store-level daily demand forecasting.

Evidence labels used below:

- **Primary**: official dataset page, official rules, or peer-reviewed paper by the dataset organizers.
- **Secondary**: public mirrors, code repositories, or third-party write-ups. Useful leads, not final proof. Any secondary figure used for planning must be verified against the actual downloaded files in Phase 1.

## 1. Summary Recommendation

**Recommended for the MVP: M5 Forecasting (Kaggle, University of Nicosia and Walmart), used through a fixed local subset.**

Reasons:

- It is the only shortlisted dataset that combines **product x store x day unit sales**, several years of daily history, multiple forecast horizons, and rich known-in-advance covariates (calendar events, prices, SNAP promotion days).
- Its structure matches the project's core capabilities: product-level, store-level, multiple horizons, seasonality and calendar patterns, baseline and ML comparison.
- Its documentation is unusually strong: a peer-reviewed International Journal of Forecasting paper and official competitors' guide describe the data, splits, and known limitations, which supports learning and technical defense.
- It is manageable on a modest machine when reduced to a fixed store and product subset with Parquet and typed columns. The full dataset is larger than needed for an MVP.

**Fallback: Rossmann Store Sales** if M5 turns out to be too heavy or inaccessible. Rossmann is much smaller and still valid for forecasting, temporal validation, and gradient boosting, but it is **store-level revenue only**, with no product dimension and no unit sales. Switching to it is a scope change and needs owner approval.

**Not recommended as the primary dataset: UCI Online Retail II.** It is small and permissively licensed, but it is a transaction log, not a product-store daily demand panel, and lacks stores and promotion covariates.

## 2. Candidate Comparison

| Criterion | M5 Forecasting (recommended) | Corporación Favorita | Rossmann Store Sales | Online Retail II (UCI) |
|---|---|---|---|---|
| Source | Kaggle, University of Nicosia / Walmart | Kaggle, Corporación Favorita | Kaggle, Rossmann | UCI Machine Learning Repository |
| Retail context | 10 Walmart stores in CA, TX, WI, USA | Grocery chain in Ecuador | Drugstore chain in Germany | UK online giftware retailer |
| Granularity | Product x store x day | Store x item x day | Store x day only | Invoice line (product x transaction x customer country) |
| Target | Daily unit sales | Daily `unit_sales` (can be negative returns per secondary) | Daily `Sales` turnover, not units | Transaction `Quantity`, includes cancellations |
| Product dimension | Yes, 3,049 products | Yes, thousands of items | No | Product codes, no store |
| Store dimension | Yes, 10 stores | Yes, 54 stores (secondary) | Yes, 1,115 stores | No physical stores, customer country only |
| Time coverage | 2011-01-29 to 2016-06-19, 1,969 days (primary) | 2013-01-01 to 2017-08-15 (secondary) | 2013-01-01 to 2015-07-31 (secondary) | 2009-12-01 to 2011-12-09 (primary) |
| Forecast task in origin | 28 days ahead (primary) | 16 days ahead, Aug 2017 (secondary) | 6 weeks ahead, Aug-Sep 2015 (primary) | Not a fixed forecasting benchmark |
| Covariates | Calendar events (4 classes), weekly store prices, SNAP days, item/store hierarchy metadata | `onpromotion`, holidays/events, oil price, store metadata, daily transactions | Promo, Promo2, state and school holidays, store type, assortment, competitor distance and opening | Date and time, price, customer country, product description |
| Size and CPU fit | Kaggle displayed 450.47 MB during initial research; DATA-001 will verify the download size and extracted file sizes. Wide daily table is large; subset needed | Very large: about 125 million training rows, full train object ~4 GB in memory (secondary) | Secondary: 1,017,209 train rows, 41,088 test rows, store metadata for 1,115 stores, copy ~39.5 MB | Primary: 1,067,371 instances, 43.5 MB xlsx |
| Access and license | Kaggle data tab states "Subject to Competition Rules". [Section B.7](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules) limits data use to non-commercial purposes and prohibits redistribution to non-participants. DATA-001 acquired the public Zenodo mirror under CC BY 4.0 after the owner declined competition participation; no Kaggle account acceptance was used. See [M5 provenance](M5_PROVENANCE.md). | Kaggle Competition Rules, non-commercial/research/education, no redistribution (primary rules page fetched) | Kaggle competition data; secondary sources state no redistribution. Rules page was rate limited; confirm before use | CC BY 4.0 (primary) |
| Missing data and quality concerns | Zeros can mix no demand with stockout; no inventory data; price missing when product not sold that week | Sparse rows; returns negative; missing `onpromotion`; no inventory; new items at test (secondary) | Closed-store rows, promotional and holiday effects, no product detail, no stock | Missing customer IDs, cancellations, returns, wholesale outliers, no stock or promotions |
| Known limitations | US only, one giant low-price retailer, 3 categories, only 10 stores; findings may not generalize (primary paper) | Ecuador only, grocery specific, huge | Store-level revenue only; 942 days is short for multi-season patterns; German drugstore specific | Not a store-level demand panel; single retailer; only two years |
| Overall fit | Best alignment with product and store forecasting, good learning docs; needs subset | Strong alignment and rich covariates, but heaviest data engineering for MVP | Good temporal benchmark and easy compute, but missing product-level core capability | Useful supplementary data-cleaning practice only |

## 3. Dataset Notes and Sources

### 3.1 M5 Forecasting (recommended)

Primary sources:

- Kaggle competition page and data tab: `https://www.kaggle.com/competitions/m5-forecasting-accuracy` and `/data`. The data tab lists `calendar.csv`, `sell_prices.csv`, `sales_train_validation.csv` (`d_1` to `d_1913`), `sales_train_evaluation.csv` (`d_1` to `d_1941`), and `sample_submission.csv`; displayed total 450.47 MB, CSV, License: Subject to Competition Rules. QA could not independently confirm the listed files or size without access; DATA-001 will record the actual file inventory and sizes.
- Makridakis, Spiliotis, and Assimakopoulos, "The M5 competition: Background, organization, and implementation", International Journal of Forecasting 38(4), 1325–1336 (2022, online 2021), DOI `10.1016/j.ijforecast.2021.07.007`.
- M5 Competitors' Guide, `Mcompetitions/M5-methods` repository.

Verified facts from the paper and guide:

- Daily unit sales of 3,049 products in 10 stores across California, Texas, and Wisconsin.
- Three product categories (Foods, Hobbies, Household) and seven departments.
- Bottom-level product-store series: 30,490; all hierarchy levels: 42,840 series.
- Dates 2011-01-29 to 2016-06-19, 1,969 days. Original competition train: days 1-1,913, validation: 1,914-1,941, test: 1,942-1,969 (28 days).
- Exogenous variables: calendar events in four classes, SNAP days, and selling prices at week-store level. Prices may change over time and are unavailable when a product was not sold that week.
- Original evaluation metric: weighted root mean squared scaled error (WRMSSE), weighted by recent dollar sales.

Limitations and governance notes:

- One US retailer, ten selected stores, three categories, a particular "everyday low price" strategy. The paper itself warns against generalizing to small retailers, promotion-heavy retailers, other countries, or other periods.
- No inventory, stockout, or lead-time fields. Zero unit sales may mean no demand or no stock. Sales are a proxy for demand.
- The price table is weekly average observed selling price; future prices must be known or forecast separately. Using future observed prices during evaluation is leakage.
- The Kaggle data tab labels the dataset "Subject to Competition Rules". The [public competition rules](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules) were accessible on 2026-12-19. Section B.7 limits use to non-commercial purposes, including academic research and education, and prohibits making the data available to non-participants. DATA-001 recorded the public Zenodo mirror acquisition without Kaggle login and cross-mirror MD5 matches; raw files stay local and uncommitted. Whether a public demo later falls inside those terms needs review before any deployment; not part of this proposal.

### 3.2 Corporación Favorita Grocery Sales Forecasting (second choice)

Primary sources accessed:

- Kaggle competition overview and evaluation page: `https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting`
- Kaggle competition rules page: `https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/rules`

Verified facts from primary pages:

- Sponsored by Corporación Favorita C.A., a large Ecuadorian grocery retailer.
- Target `unit_sales` per item per store per day, and `onpromotion` indicator.
- Evaluation in the original competition: Normalized Weighted Root Mean Squared Logarithmic Error (NWRMSLE); perishable items carry weight 1.25, other items 1.0.
- Rules: competition data may be used for the competition, research, education, and other non-commercial purposes after accepting the rules; no transmitting, publishing, or redistributing data to non-participants; external data restrictions apply.

Secondary leads that need verification on the real files:

- Data mirrors and write-ups describe about 125 million training rows from 2013-01-01 to 2017-08-15, 54 stores, roughly 4,100 items, 33 families, and a 16-day test window (2017-08-16 to 2017-08-31).
- One public data package documents the full training table at roughly 4 GB in R, which suggests meaningful memory pressure for an 8 GB machine.
- Write-ups mention negative `unit_sales` (returns), missing `onpromotion` values, and items present in test but absent from training. Treat these as risks to validate in Phase 1, not established facts from the primary page.

Why not first: excellent alignment, but roughly 125 million rows and a long sparse table make the MVP heavier than necessary. It is a good candidate for a later scale-up experiment if the project continues.

### 3.3 Rossmann Store Sales (fallback)

Primary sources accessed:

- Kaggle overview and evaluation page: `https://www.kaggle.com/competitions/rossmann-store-sales`

Verified facts from primary page:

- Rossmann operates over 3,000 drug stores in seven European countries.
- The competition forecasts six weeks of daily sales for 1,115 stores in Germany.
- Target is daily `Sales` turnover per store, with inputs such as `Promo`, `StateHoliday`, `SchoolHoliday`, store type, assortment, competition distance, and Promo2 metadata.
- Original metric: RMSPE, ignoring days and stores with zero sales.
- Training files include store metadata; `Customers` is not present in the test set and must not be used as a forecast-time feature.

Secondary leads that need verification on the real files:

- Training rows: 1,017,209; test rows: 41,088 for 856 stores from 2015-08-01 to 2015-09-17; training dates 2013-01-01 to 2015-07-31, 942 days.
- Some stores are closed for refurbishment or missing periods; `Open` and zero sales need careful treatment.
- The Kaggle rules page could not be fetched during research due to rate limiting. Verify license and allowed use after login before any acquisition.

Why fallback only: simple and light, but no product-level demand and no unit counts. Choosing it would narrow the project scope and require owner approval.

### 3.4 Online Retail II (supplementary only)

Primary source: UCI Machine Learning Repository, `https://archive.ics.uci.edu/dataset/502/online+retail+ii`, DOI `10.24432/C5CG6D`.

Verified facts from UCI:

- 1,067,371 instances. Transactions from 2009-12-01 to 2011-12-09 (the UCI text writes 01/12/2009 to 09/12/2011).
- UK-based, registered, non-store online retail selling all-occasion giftware; many customers are wholesalers.
- Variables: InvoiceNo, StockCode, Description, Quantity, InvoiceDate (day and time), UnitPrice in pounds, CustomerID, Country. Missing values present. File `online_retail_II.xlsx`, 43.5 MB.
- License: CC BY 4.0, allows sharing and adaptation for any purpose with attribution.

Why not primary: it is a transaction log from one online retailer, with no store network, no daily demand panel, no promotion or holiday covariates, and messy negatives and missing customer IDs. It is good practice material for data cleaning, not a credible source for store-level and product-level demand planning.

## 4. Selection Criteria and Outcome

Criteria fixed before the recommendation:

1. Supports product-level and store-level daily forecasting.
2. Target is unit sales, not only aggregate revenue.
3. Has covariates known at forecast time (calendar, events, promotion or price).
4. Has enough history for weekly and annual seasonality.
5. Feasible on CPU with about 8 GB RAM via documented subset.
6. Access and license compatible with a public portfolio repository.
7. Sufficient official documentation for learning and independent QA.

Outcome: M5 satisfies criteria 1, 2, 3, 4, and 7 directly, criterion 5 through a subset, and criterion 6 with strict local-only data handling. No shortlisted dataset satisfies the Indonesian context; that remains a stated limitation, not a hidden assumption.

## 5. Proposed Subset Strategy for M5

- Download and keep raw M5 files locally under `data/raw/` (ignored by Git). Do not commit them.
- Record file names, sizes, and SHA-256 checksums in `docs/data/` after actual acquisition.
- Select stores by ID from store metadata only. One store for the first working subset is the proposed default; a second store can be added only if measured memory allows.
- Within the store, keep all series for baseline evaluation. For ML feature tables, select a fixed list of high-volume items or one or two departments based on historical sales computed before the final holdout. Never choose items using holdout performance.
- Keep all products' zeros where they are observed, and document that zeros are not distinguished from stockouts.
- Store raw as CSV, processed as Parquet. Use small integer types for counts where safe and float32 only for model inputs where precision loss is acceptable; verify aggregates before and after conversion.
- Report actual subset row counts, memory usage, and training durations in Phase 1. No subset numbers are asserted here.

## 6. Resource Estimate (estimates, not measurements)

- Raw download: about 450 MB compressed CSV per official Kaggle page. Expanded CSV size is larger and will be measured in Phase 1.
- Processed subset: expected to be far smaller than raw, likely tens to low hundreds of MB in Parquet. This is an estimate only.
- Peak memory target: stay below roughly 4 GB during preprocessing and training on a 8 GB machine by loading only selected columns and partitions. Actual peak RSS will be measured.
- Training: CPU-friendly LightGBM on a subset is expected to run in minutes per configuration on a modern consumer CPU. Exact timing will be measured; no performance claim is made before measurement.

## 7. References

- Kaggle, "M5 Forecasting - Accuracy", University of Nicosia, 2020. `https://www.kaggle.com/competitions/m5-forecasting-accuracy` (accessed 2026-12-17).
- Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2021). "The M5 competition: Background, organization, and implementation." International Journal of Forecasting. DOI `10.1016/j.ijforecast.2021.07.007`.
- Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). "M5 accuracy competition: Results, findings, and conclusions." International Journal of Forecasting. DOI `10.1016/j.ijforecast.2021.11.013`.
- Kaggle, "Corporación Favorita Grocery Sales Forecasting", Corporación Favorita, 2017. `https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting` (accessed 2026-12-17).
- Kaggle, "Rossmann Store Sales", 2015. `https://www.kaggle.com/competitions/rossmann-store-sales` (accessed 2026-12-17).
- Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. DOI `10.24432/C5CG6D`. `https://archive.ics.uci.edu/dataset/502/online+retail+ii` (accessed 2026-12-17).
