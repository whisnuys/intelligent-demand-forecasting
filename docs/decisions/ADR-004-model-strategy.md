# ADR-004 - Forecasting Model Strategy

- Decision ID: ADR-004
- Status: Accepted by owner on 2026-12-19; independent Phase 0 QA review passed
- Date: 2026-12-17

## Context

The goal is a credible ML engineering portfolio, not the most complex model. The machine is CPU-only with modest memory. The owner needs to understand why each model is used and what a complex model adds over baselines.

## Problem

Which family of forecasting models should be developed, in what order, and how should model choice be justified?

## Considered Alternatives

1. **Classical statistical models only (exponential smoothing, ARIMA family).** Useful, but per-series fitting for thousands of sparse series is operationally heavy and less central to the tabular ML stack the owner wants to learn.
2. **Deep learning sequence models (LSTM, Transformer, TFT, N-BEATS).** Usually data and compute hungry; not justified for the MVP and explicitly deferred by the owner instructions.
3. **Baselines first, then gradient-boosted decision trees (LightGBM).** Selected.
4. **Scikit-learn HistGradientBoosting or RandomForest.** Reasonable secondary comparison if LightGBM installation or memory is an issue, or as a simple benchmark; not the primary plan.

## Selected Option

Implement naive, seasonal naive (weekly), and moving average baselines first. Then evaluate CPU-friendly LightGBM for daily unit sales using leakage-safe lag, rolling, calendar, event, price, and identifier features. Start with simple sensible configurations. Add complexity only with documented evidence. Document every substantive experiment, including failures and worse-than-baseline results.

Optional additional statistical method or HistGradientBoosting is allowed only if a clear question justifies it. Deep learning remains out of scope for the MVP.

## Justification

- Baselines establish whether ML adds value at all.
- Gradient-boosted trees are strong on tabular time-series features and run well on CPUs.
- LightGBM is widely used in demand forecasting and has interpretable feature importance with caveats.
- Keeps operational surface small and artifacts portable.

## Consequences

- Need careful feature engineering for lags and rolling windows, including multi-step strategy.
- Need to guard against overfitting validation origins and against feature leakage.
- If LightGBM fails to beat baselines, the honest result is reported and the simpler model is justifiable.
- No deep learning framework dependency in MVP.

## Limitations

- Tree models cannot extrapolate trends outside training range without specific handling.
- Feature importance is not causal evidence.
- Intermittent and zero-heavy series may favor simpler or specialized methods; any failure is documented.

## Conditions for Revisiting

- If gradient boosting provides no improvement, investigate error patterns before adding models.
- Deep learning is reconsidered only if simpler methods are fully evaluated and a clear need is demonstrated, with owner approval.
