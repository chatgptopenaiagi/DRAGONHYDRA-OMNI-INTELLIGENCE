CREATE TABLE IF NOT EXISTS strategy_schema (version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS research_sources (id TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS strategy_versions (strategy TEXT NOT NULL, version INTEGER NOT NULL, body TEXT NOT NULL, PRIMARY KEY(strategy,version));
CREATE TABLE IF NOT EXISTS strategy_inputs (digest TEXT PRIMARY KEY, kind TEXT NOT NULL, reference TEXT NOT NULL, collected_at TEXT NOT NULL, body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS strategy_inputs_kind ON strategy_inputs(kind);
CREATE TABLE IF NOT EXISTS strategy_experiments (id TEXT PRIMARY KEY, strategy TEXT NOT NULL, version INTEGER NOT NULL, created TEXT NOT NULL, body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS strategy_experiments_history ON strategy_experiments(strategy,created);
CREATE TABLE IF NOT EXISTS strategy_observations (experiment TEXT NOT NULL REFERENCES strategy_experiments(id), fixture TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(experiment,fixture));
INSERT INTO strategy_schema(version) VALUES(1) ON CONFLICT(version) DO NOTHING;

