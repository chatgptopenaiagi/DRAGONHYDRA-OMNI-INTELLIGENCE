# Knowledge database schema

Schema version 1 contains 12 tables in a dedicated notebook. The SQL migration supports SQLite and PostgreSQL. Related low-volume scientific attributes are stored in canonical JSON with indexed relational identifiers.

| Tables | Role |
|---|---|
| knowledge_meta, knowledge_domains | Schema version, opt-in queue status and domain contracts |
| dataset_versions, computational_instruments | Versioned evidence manifests or imported measurements, and 50 tool contracts |
| knowledge_entries, knowledge_versions, knowledge_terms | Identities, source and claim versions, plus an inverted text index |
| research_plans | Hypothesis version and immutable plan identity |
| experiment_executions | Fingerprint, plan, state, status, timestamp and complete scientific report |
| scientific_contradictions, scientific_corrections | Investigated claim pairs, corrections and separate AI annotations |
| knowledge_queue | Due time, task state, lease, execution limits and terminal outcome |

The portable application initializes a separate per-user knowledge.sqlite3. Existing Q and S notebook schemas retain their original paths. The PostgreSQL mirror copies records transactionally to dragonhydra_knowledge_v1, compares conflicts in immutable data, and refreshes snapshot control tables. SQLite remains the execution store. The reverse migration removes the dedicated knowledge tables and should only be run on an explicitly selected disposable schema or a backed-up notebook.

The release tested repeat mirroring, row counts, an exact original receipt and migration reversal on an isolated PostgreSQL 18.6 server. Existing operational PostgreSQL services were outside that test. SQL assets live under dragonhydra/assets.
