# Portable web server

On Windows x64, extract the web-server ZIP, open the extracted directory and double-click **START-DRAGONHYDRA-WEB.exe**. The local notebook opens in your default browser. Click **Stop local server** at the bottom of the notebook to end the process. Closing a tab alone leaves the server running.

This edition bundles the same Python runtime, SQLite archive, local HTTP service and playground as the desktop executable. It binds to IPv4 loopback and requests an available port. It attempts to reuse the last port for browser storage. SQLite research history persists across port changes. The Windows guide explains portable data locations.

For Linux or another machine with Python 3.11+, install the wheel and run `dragonhydra dashboard`. With `--no-browser` the CLI prints the local address. Ctrl+C also stops the foreground process. To serve only the offline playground run `python -m http.server 0 --bind 127.0.0.1` inside its extracted directory.

