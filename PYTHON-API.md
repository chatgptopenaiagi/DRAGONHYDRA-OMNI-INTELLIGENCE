# Python CLI and API

Install the wheel from the release with Python 3.11 or later. The core uses the standard library and bundles its public SQLite archive.

```sh
python -m venv .venv
# Activate this environment, then run:
python -m pip install ./dragonhydra_omni_intelligence-0.6.0b1-py3-none-any.whl
dragonhydra --help
dragonhydra --version
dragonhydra dashboard
dragonhydra calculator 2 3 4
dragonhydra calculator --format fractional 1/1 2/1 3/1
dragonhydra import results.csv
dragonhydra missions list
dragonhydra missions run Q01
dragonhydra missions run Q20 --connected --output awareness.json
dragonhydra missions run Q04 --team "FC Bayern München" --league Bundesliga
dragonhydra missions run Q17 --league "Premier League"
dragonhydra database status
dragonhydra sources status
dragonhydra sources collect football
dragonhydra reports list
dragonhydra reports show 1
```

```python
from dragonhydra import calculate_market, connect, import_results, run_mission
from pathlib import Path

with connect(Path("research/notebook.sqlite3")) as db:
    report = run_mission(db, "Q13", league="Premier League")
    print(report["findings"]["out_of_sample_evaluation"]["metrics"]["poisson"])
    print(report["evidence"][0]["url"])
    # To import your own UTF-8 file:
    # result = import_results(db, "results.csv", Path("results.csv").read_bytes())

market = calculate_market({"market":"1X2","prices":{"home":"2","draw":"3","away":"4"}})
print(market["overround"], market["outcomes"]["home"]["normalized"])
```

Use `DRAGONHYDRA_HOME` to choose the CLI notebook directory. The Python context manager commits completed operations and closes the database. Pass `persist=False` to compute a mission without adding a report. Source IDs below zero refer to local imports.

## Add a cited market

```sh
dragonhydra quotes add --event "Synthetic A vs B, FT" --book Example --observed 2025-01-01T12:00:00Z --reference "Synthetic example" 2 3 4
dragonhydra missions run Q07
```

Record the same event, market and UTC instant at two books for Q03, or repeat one bookmaker at a later instant for Q06. Only enter full-time 1X2 prices with equivalent settlement rules.

## Optional developer environments

Install optional groups from a checkout with `python -m pip install ".[science,visualization]"`. The other group names are `scraping`, `postgres`, `openai` and `local-ai`. These install libraries for custom extensions or notebooks. The built-in public data engine uses SQLite. For example, use NumPy on a real source-backed query:

```python
import numpy as np
from dragonhydra import connect
with connect() as db:
    goals = np.array([r[0] for r in db.execute("SELECT hg+ag FROM games")])
print(len(goals), goals.mean(), np.quantile(goals, [0.25, 0.5, 0.75]))
```

