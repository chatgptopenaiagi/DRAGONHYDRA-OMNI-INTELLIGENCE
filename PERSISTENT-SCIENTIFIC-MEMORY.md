# Persistent scientific memory

K04 records a plan, hypothesis version, content identity of the data, implementation digest, parameters, evaluation interval, environment, random seeds, measurements and limitations. SHA-256 over canonical JSON identifies equivalent experiments. A write transaction serializes lookup and insertion. A completed duplicate returns its existing receipt. Explicit replication writes a separate execution with a link to earlier evidence.

Use `runs` to find completed, failed or contradicted experiments. Use `receipt`, `compare`, `correct`, `backup`, `restore` and `export` with explicit JSON arguments. Corrections and model interpretations are append-only records linked to an execution. Scientific failures can be inspected alongside successful executions. SQLite triggers protect historical rows from ordinary updates and deletion. A human with file-level write access can change a database. The exported checksum verifies contents against a separately retained digest.

Backups use `dragonhydra.knowledge/1`. Restore validates the complete content digest and row shapes, checks conflicting immutable records, rebuilds the search index, checks references and rolls back a partial import on failure. Restored pending work is paused. Starting with a separate empty database is appropriate for recovering a different notebook history. Browser writes use a revision check to protect changes from competing tabs.

The portable seed contains the original 25 Mission 013 receipts. Further records preserve the club-dependence analysis, exact filter replication, temporal analysis, recovery comparison and NOAA comparison. The source distribution also retains both archival SQLite files and the reproducible release reference.
