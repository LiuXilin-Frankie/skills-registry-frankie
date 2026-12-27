# Quantitative Model and SQL Review Checks

Include the applicable checks below under **Questions** when reviewing quantitative trading models, backtests, or SQL code.

1. **Formulas and conventions**: verify variable definitions, signs, units, annualization factors, tolerances, rounding, and boundary inequalities (`>` vs `>=`) match the authoritative model document.
2. **Prediction-time information boundary**: check every feature timestamp, calibration/training window, as-of join alignment, same-day cutoff, and revised-data handling to confirm no future information leaks into predictions.
3. **Fallback and exception paths**: trace missing values, sparse data, invalid inputs, and rejected or non-convergent fits end to end; confirm callers cannot bypass helper-level fallbacks.
4. **SQL dialect and version semantics** (when SQL is in scope): check window frames, `NULL` semantics, division/cast behavior, timezones, ordering ties, and date arithmetic against the actual target engine and version; flag untested cross-version assumptions as unverified.
5. **Behavior-preserving refactors**: for changes claimed not to alter numerical outputs, confirm outputs were compared on a named fixed input sample with stated tolerance and random seeds.
6. **Read-only boundary**: confirm the review or verification steps never submit orders, modify risk limits, or mutate production trading data.
