# Build and verify

Use a new checkout and a fresh writable build directory. Python 3.11+ builds the core and wheel. Use Windows x64 for the Windows binaries. All commands below assume the repository root.

```sh
python -m venv .venv
# Activate .venv
python -m pip install build setuptools wheel
python -m build --wheel --outdir ../release
python tools/build_knowledge.py --verify-only
python -m unittest discover -s tests -p "test_*.py" -v
node --test tests/browser_research.cjs
```

Install the wheel into a second, empty environment using `pip install --no-index --no-deps PATH_TO_WHEEL`. Copy test_community.py and market-vectors.json from tests to an external working directory and run `python -I -m unittest discover -s . -p test_community.py -v` there. Run the installed entry point and verify the bundled playground and data.

## Windows

Install PyInstaller 6.22.3 in a Windows Python environment with Tk. Run `python tools/build_windows.py --work ../work/windows --out ../release`. Use a fresh work directory for a clean release. The script embeds the same public assets in a windowed executable and builds the setup around the validated archive. The web-server package uses the same entry point with a distinct launcher name.

Run `python tests/verify_windows.py ../release "../work/acceptance étude"` with an unused acceptance directory. It launches the real binaries, imports and persists a research report, checks the port endpoint, tests the installer and uninstall, and uses a path-specific installation registration.

## Android, browser and data

Follow [Android build and signing](ANDROID-GUIDE.md), [archive reproduction](SQLITE-DATABASE.md) and the browser harness options in `python tests/browser_playground.py --help`. The static app has no compilation step. Serve docs/ at the project path on GitHub Pages. Zip the contents of docs/playground/ with index.html at the archive root for offline distribution.

Source and release packages use selected tracked files. Use the release's BUILD-MANIFEST.json, VERIFICATION.json and SHA256SUMS.txt to identify the published build. Python wheels and native executables can carry toolchain-dependent build timestamps.


## Scientific release

Use `python tools/build_strategy_data.py --cache PATH` to rebuild the scientific supplement and `python tools/published_experiments.py` to reproduce the packaged reports. Use `npm pack pyodide@0.27.7` and `python tools/build_science_web.py PATH_TO_TARBALL` to reproduce the offline worker from the Python modules. The pinned npm tarball has SHA-256 `89d5d952675eb08e11286e52c7238f1248ce71726e896db9703e73bef23dc343`. Run `python tools/verify_strategy_evidence.py` and `python tests/browser_strategy.py --browser BROWSER_PATH`. Copy both test_*.py files for installed-wheel verification.

## Knowledge release

Follow REPRODUCIBILITY-GUIDE.md for the exact prior SQLite receipt import and Pyodide SQLite extension. Add tests/test_knowledge.py to clean-wheel acceptance. Run tests/verify_knowledge_browser.py on an actual Chromium browser. Exercise each K engine, recovery of the user database, Android file-protocol mode and the controlled queue. The portable SQLite ZIP retains the earlier strategy research database alongside the distinct public knowledge seed.
