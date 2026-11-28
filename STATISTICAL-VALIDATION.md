# Statistical validation

S01 uses the Wilson score interval for a binary proportion and a paired cluster bootstrap. Whole league-season blocks retain within-block outcome and selection dependence. Five final-season blocks provide limited precision. The holdout contains clubs encountered in training. Treat league and season breakdowns as descriptive. The S01 decision compares the stated point claim against both interval upper or lower bounds. Interval overlap gives an inconclusive result. An unspecified meaning of “approximately” prevents an equivalence test.

S05 fits two logistic models on earlier dates using fixed learning rates and epochs. The features are past Elo and long-window goal differential, with a five-game difference added in the larger model. S12 estimates rest from preceding league fixture dates. S25 reuses the original frozen frequency, Elo and Poisson 1X2 models. Multiclass and binary Brier scores have different scales. Inspect log loss, calibration, observed sample size and per-league results alongside rankings.

The threshold grid is exploratory. Choosing a winner from these comparisons would require a new confirmation period and multiplicity control. Manager matching, unadjusted rule changes and game-state associations cannot identify causal effects. Negative findings, missing values and all tested parameter settings are retained.

## Subsequent repeated-club sensitivity check

A dyadic cluster calculation accounts for fixtures sharing either participating club. It sums squared within-club residual totals, subtracts squared totals for repeated unordered club pairs to correct double counting, and divides by the squared qualifying sample size. The asymptotic 95% interval was 77.93–83.29% overall and **77.67–87.69% on the held-out sample**. The held-out interval includes 87%. This additional check preserves the original 1,526/1,893 and 253/306 measurements and the original two-interval decision.

The point claim was not reproduced. The held-out evidence alone cannot rule out 87% under this dependence model. Evidence about profitability is unavailable. Reproduce the addendum with `python tools/club_uncertainty.py research.sqlite3` on the populated SQLite release notebook. See `verification/club-uncertainty.json`.
