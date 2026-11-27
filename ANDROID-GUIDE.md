# OMNI Community for Android

Download **DRAGONHYDRA-OMNI-Android.apk** from the beta release to a phone or tablet running Android 8.0 (API 26) or later. Open the APK from Downloads, allow that file manager to install this app if prompted, and tap **Install**. The launcher entry is **OMNI Community**. The first launch installs the historical archive in the app's private storage. An internet connection and account are optional. [Release downloads](https://github.com/chatgptopenaiagi/DRAGONHYDRA-OMNI-INTELLIGENCE/releases/tag/v0.4.0-beta.1)

## Explore and research

Swipe the navigation strip horizontally to see the eight sections. Select a league on the overview chart to open its matches. In **Results**, filter by league, team name or event date. Select a fixture to inspect its original source and collection time, or save it to your notebook. **Compare** shows the wins, draws, losses and goals of two selected teams across the loaded matches.

**Missions** contains Q01–Q20. Selecting a mission runs its local research method and saves the resulting report. Reports include their scope and any missing evidence. The mobile archive covers historical football. The market comparison, movement and news workflows describe missing inputs. The training and validation missions evaluate historical home-win baselines with chronological separation.

**Calculator** accepts decimal, fractional and American three-way market prices. The results show converted odds, implied and normalized probabilities, the book's overround and its theoretical margin. Fractional display rounds decimal net odds to six places when necessary. American odds display as whole numbers.

**Notebook** lists the most recent reports, with bookmarks first, up to 100 entries. Select an entry to bookmark it, export its JSON through the Android document picker, or interpret it with a configured Ollama server. Research history and imported matches stay in the app's private SQLite database. Uninstalling removes local research and the installed archive. Export reports you intend to keep.

## Import completed fixtures

In **Results**, tap **Import match CSV or JSON** and choose a document. Use UTF-8 and these seven fields. CSV files may contain quoted names and commas. JSON accepts a list of equivalent objects or an object with a `matches` list.

```text
date,league,season,home,away,hg,ag
```

Use ISO event dates and integer goals from 0 to 99. Each document may contain up to 5,000 records and 4 MiB. Identical matches are skipped. A conflicting score or invalid row rolls back that document. Imports use a separate private table and appear in the same analysis screens. Source ID −1 identifies local imports. The app's report export contains analysis, while match import expects scored fixtures.

## Connected research

Tap **Online → Collect matchday** for the Bundesliga matchday from OpenLigaDB. This explicit action adds a timestamped observation to the notebook. The provider sets the matchday window and update cadence. A provider outage or offline device produces an error. [OpenLigaDB](https://www.openligadb.de/)

For optional interpretation, select a saved JSON report and tap **Interpret with Ollama**. Enter an HTTPS Ollama base URL and an installed model name, then tap **Send report**. The phone sends that one selected report to the configured server's `/api/generate` endpoint. The service must be reachable from the phone and present a trusted TLS certificate. The app saves a labeled interpretation and its source report in the notebook. Mobile supports an HTTPS Ollama service without a per-request credential prompt. A personal model endpoint was unavailable for live inference verification.

## Implementation and provenance

The APK uses native Android views, Java arithmetic and Android SQLite. It bundles one read-only-by-convention archive, a selected mission registry and DEX bytecode. The app has its own package ID, `io.github.chatgptopenaiagi.omnicommunity`. API 26 is the declared minimum. The APK contains no ABI-specific native libraries, so it can run on ARM64 and x86_64 Android runtimes. Testing used a dedicated x86_64 emulator. Physical ARM64 and minimum-API devices remain untested.

The public mobile implementation derives its Decimal128 market engine, icon and stock Android SDK build from commit `e0a31ba3ab50bdb051c3a93be843d8a3c6e472e4`. The source paths are `android/src/Market.java`, `android/res/drawable/mark.xml`, `android/build.py` and the mission descriptions in `application/living/mission_registry.json`. The community UI, archive, notebook, fixture importer, research methods and connected requests run natively.

## Build and verify

Set `ANDROID_HOME` to an SDK containing platform 36 and build-tools 36.0.0. Set `JAVA_HOME` to a JDK supporting `javac --release 8`. Set `DH_SIGN_PASSWORD` in the build environment for a release keystore that you control. Keep signing material outside source control. Run these commands from the source root, substituting your keystore, APK destinations and emulator serial.

```powershell
python android/build.py --keystore "$env:ANDROID_SIGN_STORE" --alias dragonhydra --out community.apk
python android/build.py --instrumentation --keystore "$env:ANDROID_SIGN_STORE" --alias dragonhydra --out acceptance.apk
python android/verify.py --serial emulator-5594 --adb-port 5549 --apk community.apk --test-apk acceptance.apk --out android-qa --connected
```

The acceptance runner uses a fresh English-language emulator with both test packages absent. It changes the emulator's networking and display configuration, opens the document picker, checks persistence, and removes the two packages after testing. Each output directory contains the measured report and phone/tablet screenshots.

## Beta measurements

The release APK is **954,971 bytes**. Its embedded SQLite archive is **3,715,072 bytes** and matches the public database byte for byte. Android StorageStats reported 1,097,728 app bytes and 3,858,432 data bytes after first launch, totaling **4,956,160 bytes**. Data includes 65,536 cache bytes. Cold activity launch took **2,253 ms** and the idle process used **19,189 KiB PSS** on the API 37 x86_64 emulator. Startup and memory are single observations on that emulator.

The 1080 × 2280 phone run exercised airplane-mode startup, result paging, comparisons, scoring, all twenty mission reports, odds conversions, source inspection, persistence, bookmarking and the overview chart. A second layout at 914 dp smallest width exercised tablet navigation and team comparisons. The system document picker imported a CSV and exported a mission report whose JSON was read back. The importer also passed a JSON duplicate check and rejected conflicting scores. Research survived a process restart and reinstall over the same version. Connected OpenLigaDB retrieval and saving succeeded, and both packages uninstalled successfully. [Machine-readable acceptance results](android/verification.json)

The APK uses v2 and v3 signatures. The SHA-256 signing certificate fingerprint is `ac58919d9e3e2487709e4e289f17c0ea4915349f0f7a8747fd24952d7265fc84`. Use the release checksums to verify the downloaded file.
