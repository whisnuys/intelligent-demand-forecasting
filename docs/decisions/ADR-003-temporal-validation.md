# ADR-003 - Temporal Validation Strategy

- Decision ID: ADR-003
- Status: Accepted by owner on 2026-12-19; independent Phase 0 QA review passed
- Date: 2026-12-17

## Context

Forecasts predict future demand. A model that looks accurate under a random split may simply have memorized future periods or leaked future information through features. The owner must be able to explain how validation works and why reported numbers are trustworthy.

## Problem

How should data be split, models be compared, and hyperparameters be chosen so that evaluation reflects real forecast performance at the moment a forecast is made?

## Considered Alternatives

1. **Random train/test split.** Rejected. Shuffling mixes past and future and overstates performance.
2. **Single chronological train-validation split.** Simple, but one window may favor a model by chance and gives limited evidence of stability.
3. **Random k-fold cross-validation.** Rejected for time series for the same leakage reason, unless a time-series-aware variant is used.
4. **Rolling-origin or walk-forward backtesting with multiple forecast origins, plus an untouched final holdout.** Selected.

## Selected Option

- Reserve the latest 28 observed days as the final holdout. It is scored once, only after the model and configuration are frozen.
- Before the holdout, create multiple chronological forecast origins. At each origin T, use only data up to T to produce forecasts for T+1 to T+28. Score each horizon once actuals are observed.
- Compare all baselines and candidate ML models on the same origins, series, and metric implementation.
- Fit preprocessing and feature statistics only on each origin's available history.
- Freeze the evaluation plan (primary WAPE, secondary metrics, segments) before comparing models.
- Use direct multi-horizon prediction or a single direct model with horizon feature, so recursive drift and future-target dependence are limited. Final strategy is confirmed in ML-001.

## Justification

- Mirrors how forecasts are actually produced and consumed.
- Reduces chance of selecting a model lucky on one period.
- Keeps a clean final test untouched by selection.
- Direct multi-step avoids feeding predicted values back as if observed.

## Consequences

- Model development uses fewer recent days because the final holdout is withheld.
- Baselines and models need more compute than one split but remain CPU feasible on a subset.
- Metric reports must be clear about origin dates, horizon, and which period was used for selection versus final reporting.
- Any gap or discontinuity around origins (holidays, stockouts) is documented rather than ignored.

## Limitations

- Backtests cannot guarantee future performance under distribution shift.
- A single historical holdout still has sampling variance; stability across origins is reported where possible.
- Results are conditional on the chosen subset and historical period.
- No statistical significance claim is made unless the chosen method supports it.

## Conditions for Revisiting

- If backtest windows lack enough history for seasonal patterns, shorten horizon or adjust origin spacing with owner approval, never by using holdout for selection.
- If new data with more history becomes available, design can be extended keeping the same temporal principle.
