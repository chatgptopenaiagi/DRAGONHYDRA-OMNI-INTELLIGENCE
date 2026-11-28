# Scientific edition capability matrix

| Capability | Windows, Python, portable server | Offline browser and Pages | Android |
|---|---|---|---|
| Original Q01–Q20 | Python notebook and API | Browser methods and notebook | Native Java and SQLite |
| Scientific S01–S25 | Native Python and bundled browser worker | Bundled CPython 3.12 WebAssembly worker | Same offline engine in local WebView |
| Sources and full historical S01 evidence | SQLite tables, exported JSON | Source panel and full fixture export | Source panel and document export |
| Local persistence | SQLite, plus separate browser history | IndexedDB per origin | WebView storage plus native Q notebook |
| Input and report export | CLI, Python, JSON files | JSON import and report download | Operating-system document picker |
| PostgreSQL | Optional psycopg mirror into a dedicated schema | Unavailable | Unavailable |
| Report interpretation | Existing explicit endpoint selection | Deterministic computation | Native Q interpretation and deterministic scientific worker |
| External credentials for offline research | None | None | None |

On the desktop, work done in the web worker stays in the browser profile. Use the notebook mission selector or CLI to persist into SQLite. Browser history depends on the browser retaining site data. Scientific registry and full Q registry share the Python dispatch. Viewport checks cover a 390-pixel phone and desktop layouts. Android testing uses an x86-64 emulator. The source wheel supports Python 3.11+.
