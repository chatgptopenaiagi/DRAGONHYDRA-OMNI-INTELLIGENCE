# Community architecture

| Layer | Implementation |
|---|---|
| Evidence | Immutable SQLite archive and build-time JavaScript projection from a pinned manifest. Per-match links identify the league-season document, collection time and SHA-256. |
| Personal notebook | SQLite in the chosen user directory. The Python connection attaches the archive read-only. A temporary view combines public results with private imports. Quote evidence and report history remain local. |
| Deterministic research | Decimal market transforms, empirical proportions, Wilson intervals, same-day batched Elo, Poisson goals and chronological holdouts. Each mission exposes its input scope, observations and gaps. |
| Clients | Python API and CLI; a Windows executable bundling the same Python modules; static browser JavaScript; Android Java with native SQLite. |
| Connected mode | Explicit requests to named sources with timeout, payload ceiling and collection clock. An optional user-selected model receives the chosen report on demand. |
| Distribution | Standalone Windows runtime, per-user installer, portable ZIPs, signed universal APK, pure-Python wheel, HTML ZIP and database ZIP. GitHub Pages serves static public files. |

The Windows and wheel notebook bind to loopback. Browser mutations carry a per-process token and same-origin checks. Browser-only history is scoped to the browser profile and origin. Android uses app-private storage and the operating system document picker. Uninstall behavior differs across platforms.

The Community branch began as a new repository. Its selected source parent is Mission 010 commit `e0a31ba3ab50bdb051c3a93be843d8a3c6e472e4`. For the original modules and public replacements, see the [software inventory](SOFTWARE-INVENTORY.md).

