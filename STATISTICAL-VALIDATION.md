# Statistical validation

S01 uses the Wilson score interval for a binary proportion and a paired cluster bootstrap. Whole league-season blocks retain within-block outcome and selection dependence. Five final-season blocks provide limited precision. The holdout contains clubs encountered in training. Treat league and season breakdowns as descriptive. The S01 decision compares the stated point claim against both interval upper or lower bounds. Interval overlap gives an inconclusive result. An unspecified meaning of “approximately” prevents an equivalence test.

S05 fits two logistic models on earlier dates using fixed learning rates and epochs. The features are past Elo and long-window goal differential, with a five-game difference added in the larger model. S12 estimates rest from preceding league fixture dates. S25 reuses the original frozen frequency, Elo and Poisson 1X2 models. Multiclass and binary Brier scores have different scales. Inspect log loss, calibration, observed sample size and per-league results alongside rankings.

The threshold grid is exploratory. Choosing a winner from these comparisons would require a new confirmation period and multiplicity control. Manager matching, unadjusted rule changes and game-state associations cannot identify causal effects. Negative findings, missing values and all tested parameter settings are retained.
