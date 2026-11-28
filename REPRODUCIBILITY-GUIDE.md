# Reproducibility guide

Install the wheel in Python 3.11 or later. Select an empty user data folder through `DRAGONHYDRA_HOME`. Run `dragonhydra knowledge dashboard`, `dragonhydra knowledge datasets` and `dragonhydra knowledge tools`. The source tree supports `python -m dragonhydra` as the same entry point.

1. Save `{"question":"Was annual mean CO2 at Mauna Loa higher in 2000–2019 than in 1960–1979?","domain":"climate"}` to question.json.
2. Run `dragonhydra knowledge propose --input question.json` and inspect the groups, units, assumptions and source.
3. Run `dragonhydra knowledge plan --input question.json --output plan.json`. Save the returned plan_id in run.json as a JSON object.
4. Run `dragonhydra knowledge run --input run.json --output receipt.json`. Repeat once to observe the cache flag. Add `"replicate":true` to request an independent execution of the same code and dataset.
5. Export the complete notebook with `dragonhydra knowledge backup --output memory.json`. To restore, wrap that document under the `archive` key and use `dragonhydra knowledge restore --db NEW_PATH --input restore.json`. Keep backups outside the public source tree.

The selected football data has 17,991 records from 50 source documents. The release locks the underlying match evidence and stores its digest. The NOAA station document contains annual means and measurement uncertainties. The named blocks and method digest belong to the fingerprint. Seed builds use real execution times and new receipt IDs. Original measurements, source revisions and published artifacts remain available in earlier tags.

To rebuild, use the tagged sources and the Mission 013 research.sqlite3 distributed in its SQLite ZIP. Extract its prior receipts with `python tools/import_strategy_history.py PATH`. Run `python tools/build_knowledge_evolution.py`, then `python tools/build_knowledge_web.py PATH_TO_PINNED_SQLITE_WHEEL`. The latter validates the exact Pyodide 0.27.7 sqlite3 extension digest. The existing scientific worker supplies the other offline Python dependencies. Run the complete Python and browser tests before packaging. [Pyodide SQLite wheel](https://cdn.jsdelivr.net/pyodide/v0.27.7/full/sqlite3-1.0.0-cp312-cp312-pyodide_2024_0_wasm32.whl)
