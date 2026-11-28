# Over 1.5 historical validation

The three statistical filters selected 1,893 of 17,991 league fixtures. They reached two goals 1,526 times. The independent final season produced 253 successes from 306 qualifiers. The fitted result falls below the exact 87% benchmark. The original presenter supplied neither a claim tolerance nor a replicable price archive. Profitability remains unknown.

| Scope | Examined | Failed | Unknown | Over 1.5 among qualifiers | Wilson 95% | All fixtures |
|---|---|---|---|---|---|---|
| Original 35 documents | 12513 | 8966 | 2395 | 935 / 1,152 (81.16%) | 78.80% to 83.32% | 77.41% |
| Expanded archive | 17991 | 13473 | 2625 | 1,526 / 1,893 (80.61%) | 78.77% to 82.33% | 76.77% |
| test | 1732 | 1297 | 129 | 253 / 306 (82.68%) | 78.04% to 86.51% | 77.71% |
| train | 14507 | 10858 | 2350 | 1,042 / 1,299 (80.22%) | 77.96% to 82.29% | 76.46% |
| validation | 1752 | 1318 | 146 | 231 / 288 (80.21%) | 75.22% to 84.40% | 78.42% |
| Bundesliga | 3060 | 2028 | 527 | 432 / 505 (85.54%) | 82.21% to 88.34% | 82.09% |
| La Liga | 3790 | 3043 | 464 | 210 / 283 (74.20%) | 68.81% to 78.95% | 72.88% |
| Ligue 1 | 3551 | 2739 | 501 | 256 / 311 (82.32%) | 77.69% to 86.15% | 75.42% |
| Premier League | 3800 | 2841 | 548 | 328 / 411 (79.81%) | 75.66% to 83.40% | 77.76% |
| Serie A | 3790 | 2822 | 585 | 300 / 383 (78.33%) | 73.93% to 82.16% | 76.65% |
| 2015-16 | 1826 | 1228 | 598 | 0 / 0 (Unknown) | Unknown | 74.37% |
| 2016-17 | 1826 | 1246 | 580 | 0 / 0 (Unknown) | Unknown | 77.16% |
| 2017-18 | 1826 | 1413 | 306 | 86 / 107 (80.37%) | 71.85% to 86.79% | 74.42% |
| 2018-19 | 1826 | 1421 | 196 | 169 / 209 (80.86%) | 74.99% to 85.62% | 76.56% |
| 2019-20 | 1725 | 1361 | 184 | 146 / 180 (81.11%) | 74.77% to 86.16% | 78.14% |
| 2020-21 | 1826 | 1366 | 181 | 223 / 279 (79.93%) | 74.84% to 84.21% | 77.82% |
| 2021-22 | 1826 | 1411 | 147 | 219 / 268 (81.72%) | 76.65% to 85.88% | 76.73% |
| 2022-23 | 1826 | 1412 | 158 | 199 / 256 (77.73%) | 72.25% to 82.40% | 76.56% |
| 2023-24 | 1752 | 1318 | 146 | 231 / 288 (80.21%) | 75.22% to 84.40% | 78.42% |
| 2024-25 | 1732 | 1297 | 129 | 253 / 306 (82.68%) | 78.04% to 86.51% | 77.71% |

The final-season difference was +4.97 percentage points. A seeded 2,000-draw paired league-season bootstrap estimated a difference interval of +1.33 to +8.81 points and a qualifying frequency interval of 77.16% to 86.88%. The final season has only five league blocks. Repeated clubs across seasons, source revision timing and selection choices limit inference. A single historical replication cannot establish a universal success rate.

Every archived price component was unknown. The selected cohort passed filters A–C. The number shown for qualifying fixtures makes no assertion that any passed D.

Run `python tools/verify_strategy_evidence.py` for an independent SQL implementation. Run `dragonhydra missions run S01 --details --output fixtures.json` for every cutoff, filter and supporting fixture.

## Subsequent repeated-club sensitivity check

A dyadic cluster calculation accounts for fixtures sharing either participating club. It sums squared within-club residual totals, subtracts squared totals for repeated unordered club pairs to correct double counting, and divides by the squared qualifying sample size. The asymptotic 95% interval was 77.93–83.29% overall and **77.67–87.69% on the held-out sample**. The held-out interval includes 87%. This additional check preserves the original 1,526/1,893 and 253/306 measurements and the original two-interval decision.

The point claim was not reproduced. The held-out evidence alone cannot rule out 87% under this dependence model. Evidence about profitability is unavailable. Reproduce the addendum with `python tools/club_uncertainty.py research.sqlite3` on the populated SQLite release notebook. See `verification/club-uncertainty.json`.
