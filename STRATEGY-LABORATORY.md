# Scientific Strategy Laboratory

Open `playground/science.html` or select Scientific Strategy Laboratory from Windows, Android or the research desk. Select an instrument to inspect its published result. Execute research to run the shared Python engine locally. The queue processes one instrument at a time. Stop terminates the worker and keeps completed reports. Expand the statistics or source panel for the underlying evidence. Export an entire S01 observation file for fixture-by-fixture review.

| ID | Instrument | Research question |
|---|---|---|
| S01 | Over 1.5 goals | Does the three-filter cohort reach the proposed 87% frequency? |
| S02 | Probability and expected value | How do probability assumptions change a price's expected value? |
| S03 | Multi-provider odds | Do providers quote different prices on equivalent selections? |
| S04 | Closing line value | How do recorded prices compare with documented closing prices? |
| S05 | Recent-form bias | Does recent form improve home-win predictions beyond longer-term strength? |
| S06 | New-manager effect | Does performance change after a documented appointment relative to similar clubs? |
| S07 | Cup competition favorites | How often do documented favorites win knockout games in regulation? |
| S08 | Over/Under 2.5 goals | Do normalized Over prices systematically misestimate observed frequency? |
| S09 | Both teams to score | Do BTTS probabilities match outcomes across fixtures? |
| S10 | Referee statistics | How much do cards per game and per foul differ by referee? |
| S11 | Rule changes | Does a measured baseline shift across a documented effective date? |
| S12 | Environment and congestion | Does rest improve a historical home-win model? |
| S13 | Draw No Bet and AH 0 | Under identical rules, do DNB and AH 0 settle alike? |
| S14 | Double Chance and AH +0.5 | Which double-chance selections match AH +0.5? |
| S15 | Cash-out and transaction costs | What is the difference between the offered exit and holding a virtual position? |
| S16 | Accumulator and system mathematics | How does joint dependence affect the distribution of system outcomes? |
| S17 | Opening and closing price sequence | How much do documented prices change during the observed pre-match period? |
| S18 | Team news and latency | How long after an announcement is the next changed quote observed? |
| S19 | In-play states | How do subsequent regulation goals vary with the score and time remaining? |
| S20 | Red-card impact | How do post-dismissal goal differentials compare with matched game states? |
| S21 | Corners and trailing favorites | Do trailing pre-match favorites take more corners after a chosen minute? |
| S22 | Late-game margins | Does overround increase late within the same market? |
| S23 | Promotion terms | How much virtual value remains under specified promotional terms? |
| S24 | Historical performance and risk | What return dispersion and drawdown arise under explicit virtual exposure? |
| S25 | Universal strategy validation | Which hypotheses survive comparison with their baseline in the tested scope? |

## Python and private observations

```powershell
dragonhydra missions list
dragonhydra missions run S01 --output results.json
dragonhydra missions run S05 --league Bundesliga --output form.json
dragonhydra missions run S25 --output comparison.json
dragonhydra observations cited-inputs.json
```

The observation importer accepts a JSON array. Each row needs a kind and reference. Fixture identities in the league archive are compact UTF-8 JSON strings containing date, league, home and away in order. Tournament identifiers use `statsbomb:<match_id>`. Within the research platform use the identifiers printed by the fixture export. Supply an ISO timestamp with a UTC offset for each quote, kickoff and collection. Validate equivalent settlement terminology and price units. Retain records in separate accounts for historical and simulated ledgers.

```json
[{"kind":"quote","reference":"Synthetic example, not historical evidence","fixture":"example-only","provider":"A","source":"Training archive","observed":"2020-06-01T12:00:00Z","kickoff":"2020-06-01T15:00:00Z","collected":"2020-06-03T12:00:00Z","settlement":"regulation","phase":"prematch","market":"total","line":1.5,"prices":{"over":1.5,"under":2.85}}]
```

Supported kinds include quote, news, rule, manager, environment, match_events, system and ledger. Tests in `tests/test_strategy.py` supply executable examples of input rows and expected outputs. A quote without a reliable source time cannot be represented as a known pre-match snapshot. For closing-line research supply role closing and closing_reference. Keep source and provider identities separate. An imported event fixture requires complete regulation coverage, final goals and ordered event tuples of minute, period, event index, type, side and evidence ID.

A scientific notebook contains versioned source definitions, immutable experiment identities, append-only cited input records and individual S01 fixture observations. Use the supplied up migration for a dedicated database or schema. The down migration removes only the dedicated scientific tables and is destructive to the scientific history in that schema. Restore from an independent backup if rollback is necessary. The SQLite distribution includes the completed public experiment notebook.
