# Software inventory

**Source baseline** is `e0a31ba3ab50bdb051c3a93be843d8a3c6e472e4`, read from Git objects. The clean public repository contains a curated derivative, public evidence and new distribution code.

| Original path | Community use |
|---|---|
| application/dragonhydra/market_signals.py | Point-in-time quote and Decimal conversions in dragonhydra/market_signals.py |
| application/living/market_analysis.py | Exhaustive outcomes, overround, theoretical margin and expected-value scenario calculations |
| application/living/mission_stats.py and season_models.py | Descriptive statistics, Wilson intervals, Elo and holdout evaluation. Community changes handle scoreless training seasons and numerically large model rates. |
| application/living/mission_registry.json | Twenty original mission definitions. Available resources and execution coverage are reported separately by each Community client. |
| application/living/web/backtest.json | Original public, source-hashed frozen benchmark included with Q17 |
| tests/test_missions.py and android/test/assets/scenarios.json | Reused statistical assertions and shared market vectors |
| installer/installer.py | Scoped per-user installation/rollback, Start-menu registration and uninstall adapted to a distinct Community product |
| android/src/Market.java | Native market mathematics preserved in the new Android application |

New implementation includes the SQLite notebook and archive builder, mission dispatch, providers, optional model protocols, native Android research UI, browser research desk, desktop loopback service, packaging and acceptance harnesses.

Python runtime builds use CPython 3.11 for Windows x64 with standard-library SQLite, networking and decimal arithmetic. PyInstaller 6.22.3 bundles the executable and installer. Tk supplies the installer interface. The Windows portable and web editions include Python and PyInstaller notices. The pure Python wheel has no required third-party dependencies. Android build tools and targeted SDK are described in [the Android guide](ANDROID-GUIDE.md).

OpenFootball supplies the public historical records, including 35 pinned league-season files. [Manifest](data/sources.json) · [OpenFootball](https://github.com/openfootball/football.json)

The website includes two actual acceptance screenshots and the Instrument Serif font with its OFL notice. [Instrument Serif source](https://github.com/google/fonts/tree/main/ofl/instrumentserif)

The private database, recovery tooling, customer datasets, local model weights, workstation process controllers and authentication material are outside the public source selection.

