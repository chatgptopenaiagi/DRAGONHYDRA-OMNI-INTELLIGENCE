# Twenty research missions

Each mission records its scope, evidence, processing time and gaps. The table describes the desktop/Python path. Web and mobile implement their own supported research methods. [Platform comparison](CAPABILITY-MATRIX.md)

| Mission | Name | Community research |
|---|---|---|
| Q01 | Global Football Intelligence | Historical goals and results; optional next-day English fixtures and Bundesliga matchday. |
| Q02 | Global Sporting Awareness | Latest archive context plus connected football and NBA scoreboards. |
| Q03 | Bookmaker Comparison | Compare cited simultaneous full-time 1X2 price sets for the same event. |
| Q04 | Historical Team Performance | Team-perspective wins, draws, losses, scoring and five recent matches. |
| Q05 | Statistical Probability Research | Empirical home-win share and Wilson interval with sample size. |
| Q06 | Odds Movement Intelligence | Changes between the latest two documented quotes from the same bookmaker and event. |
| Q07 | Mathematical Market Analysis | Market total, normalized probabilities, fair prices, margin and overround for an entered market. |
| Q08 | Football Goals Intelligence | Goal distribution, averages, both-teams-scored and over/under 2.5. |
| Q09 | Live Sporting Awareness | Provider-reported fixture statuses and times on request. |
| Q10 | Historical Pattern Discovery | Count repeated match scorelines in the historical sample. |
| Q11 | Multisport Intelligence | Football archive scope and connected football/basketball events. |
| Q12 | Team Form and Competitive Strength | Recent team form and ranked Elo ratings calculated from dated results. |
| Q13 | Statistical Model Competition | Compare uniform, frequency, Elo and Poisson models using a later season. |
| Q14 | Universal Historical Data Discovery | Inspect the archive scope, source catalog and provenance of local imports. |
| Q15 | Internet Source Intelligence | Enumerate documented sources; optionally probe OpenLigaDB and BBC. |
| Q16 | Football League Comparative Research | Compare sample size, goals per match, home win and draw shares. |
| Q17 | Historical Prediction Validation | Chronological holdout metrics, calibration and the retained original frozen benchmark. |
| Q18 | Sporting News and Information Correlation | Collect BBC headlines and scoreboard fixtures; match literal team names when present. |
| Q19 | Autonomous Daily Intelligence Report | Combine archive context and scoring statistics with optional current news and fixtures. |
| Q20 | Universal Central Awareness Mission | Combine coverage, results, goals, league comparisons and optional four-feed collection. |

Run `dragonhydra missions list` to inspect the registry. Run `dragonhydra missions run Q20 --output report.json` to save an offline report. Add `--connected` for named public sources. The user initiates each run.

