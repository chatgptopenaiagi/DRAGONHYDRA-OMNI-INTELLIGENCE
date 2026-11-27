# Platform capabilities

| Function | Windows notebook and Python | Browser / offline HTML / Pages | Android |
|---|---|---|---|
| Historical football | 12,513 fixtures, five leagues | Same public archive | Same public archive |
| Local storage | SQLite research notebook | Browser local storage; archive is static JavaScript | App-private SQLite |
| Twenty missions | Q01–Q20, scoped research, report history | Q01–Q20, scoped research, bookmarks | Q01–Q20, native controls, bookmarks |
| Historical exploration | Interactive playground plus Python queries | Charts, scope, search, comparison | Search, league chart, team comparison |
| Mathematics | Decimal market engine; chart and conversion tools | Three-way comparisons and conversions | Native full-time 1X2 conversion and normalization |
| Model evaluation | Uniform, frequency, Elo, Poisson; chronological league-season holdout | Chronological baseline comparison | Chronological home-win baselines |
| Market evidence | User-recorded event/book/time/source price sets | Two manually entered scenario sets | User-entered calculator prices; mission gaps for book histories |
| Connected collection | ESPN football/NBA, OpenLigaDB, BBC RSS | OpenLigaDB when browser/network permits | OpenLigaDB over HTTPS |
| Imports and export | Local UTF-8 CSV/JSON to SQLite; JSON reports | CSV/JSON import; JSON download | CSV/JSON via document picker; JSON reports |
| AI | Compatible chat, OpenAI or Ollama endpoints on demand | Available through local notebook on desktop | User-configured HTTPS Ollama |
| Deployment | Windows x64 standalone; Python 3.11+ wheel | Static files and modern JavaScript browser | Universal pure Java/Dalvik bytecode; API 26+ |

The portable Windows web edition runs the desktop notebook. Browser research history in that playground and the desktop SQLite notebook have distinct storage. Saved reports show input coverage and information gaps for feeds, news associations, cross-sport history or quotes.

The Android release passed x86_64 emulator tests on API 37. Physical ARM64 execution and minimum-version device behavior remain unverified. Live billable model inference remains unverified. See [engineering results](ENGINEERING-REPORT.md) and [source coverage](SOURCES.md).

