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

