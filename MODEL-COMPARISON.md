# Chronological model comparison

The held-out home-win experiment covers 1,732 matches. Lower binary Brier score and logarithmic loss indicate more accurate probability estimates.

| Home-win estimator | Brier | Log loss |
|---|---|---|
| strength | 0.210213 | 0.607798 |
| strength_plus_last_five | 0.210361 | 0.608002 |
| league_frequency | 0.244394 | 0.681900 |

Adding last-five form slightly worsened the held-out score. Calibration bins and the validation period are available in S05.

| League | 1X2 model | Held-out Brier | Log loss | Calibration error |
|---|---|---|---|---|
| Bundesliga | uniform | 0.666667 | 1.098612 | 0.052288 |
| Bundesliga | frequency | 0.663859 | 1.092492 | 0.064399 |
| Bundesliga | elo | 0.630553 | 1.049830 | 0.055382 |
| Bundesliga | poisson | 0.634804 | 1.054151 | 0.102297 |
| La Liga | uniform | 0.666667 | 1.098612 | 0.112613 |
| La Liga | frequency | 0.647054 | 1.070162 | 0.011169 |
| La Liga | elo | 0.596155 | 1.001682 | 0.049357 |
| La Liga | poisson | 0.585469 | 0.984073 | 0.026981 |
| Ligue 1 | uniform | 0.666667 | 1.098612 | 0.133987 |
| Ligue 1 | frequency | 0.636800 | 1.054331 | 0.030543 |
| Ligue 1 | elo | 0.592868 | 0.997396 | 0.049811 |
| Ligue 1 | poisson | 0.586372 | 0.985221 | 0.050019 |
| Premier League | uniform | 0.666667 | 1.098612 | 0.074561 |
| Premier League | frequency | 0.655589 | 1.080894 | 0.039690 |
| Premier League | elo | 0.617155 | 1.029422 | 0.042891 |
| Premier League | poisson | 0.669607 | 1.105624 | 0.107780 |
| Serie A | uniform | 0.666667 | 1.098612 | 0.069369 |
| Serie A | frequency | 0.662693 | 1.093641 | 0.028779 |
| Serie A | elo | 0.596938 | 0.995619 | 0.032191 |
| Serie A | poisson | 0.591013 | 0.986480 | 0.063188 |

S25 trains on fixtures before July 2023. The final-season 1X2 predictions use frozen team strengths. The model named uniform assigns one third to each outcome.
