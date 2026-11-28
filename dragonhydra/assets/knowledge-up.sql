CREATE TABLE IF NOT EXISTS knowledge_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge_domains (id TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dataset_versions (id TEXT PRIMARY KEY, domain TEXT NOT NULL REFERENCES knowledge_domains(id), digest TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS computational_instruments (id TEXT PRIMARY KEY, version TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge_entries (id TEXT PRIMARY KEY, domain TEXT NOT NULL REFERENCES knowledge_domains(id), created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge_versions (entry TEXT NOT NULL REFERENCES knowledge_entries(id), version INTEGER NOT NULL, created TEXT NOT NULL, status TEXT NOT NULL, source TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(entry,version));
CREATE INDEX IF NOT EXISTS knowledge_filter ON knowledge_versions(status,source);
CREATE TABLE IF NOT EXISTS knowledge_terms (term TEXT NOT NULL, entry TEXT NOT NULL REFERENCES knowledge_entries(id), PRIMARY KEY(term,entry));
CREATE TABLE IF NOT EXISTS research_plans (id TEXT PRIMARY KEY, entry TEXT NOT NULL, version INTEGER NOT NULL, body TEXT NOT NULL, FOREIGN KEY(entry,version) REFERENCES knowledge_versions(entry,version));
CREATE TABLE IF NOT EXISTS experiment_executions (id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, plan TEXT NOT NULL REFERENCES research_plans(id), state TEXT NOT NULL, classification TEXT NOT NULL, created TEXT NOT NULL, body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS knowledge_fingerprint ON experiment_executions(fingerprint,state,created);
CREATE INDEX IF NOT EXISTS knowledge_negative ON experiment_executions(classification,created);
CREATE TABLE IF NOT EXISTS scientific_contradictions (id TEXT PRIMARY KEY, entry TEXT NOT NULL REFERENCES knowledge_entries(id), classification TEXT NOT NULL, resolved INTEGER NOT NULL, created TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scientific_corrections (id TEXT PRIMARY KEY, entry TEXT NOT NULL REFERENCES knowledge_entries(id), prior_execution TEXT REFERENCES experiment_executions(id), created TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge_queue (id TEXT PRIMARY KEY, plan TEXT NOT NULL REFERENCES research_plans(id), state TEXT NOT NULL, due TEXT NOT NULL, created TEXT NOT NULL, body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS knowledge_queue_due ON knowledge_queue(state,due);

