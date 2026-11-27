"""Build the portable league archive from the release's pinned source manifest."""
import argparse
import hashlib
import json
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
import re
import sqlite3
import statistics
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
FIELDS = "date,league,season,home,away,hg,ag,source_id"
MAX_SOURCE_BYTES = 2_000_000
SCHEMA = """
PRAGMA foreign_keys=ON;
PRAGMA user_version=1;
CREATE TABLE leagues(
    name TEXT PRIMARY KEY, country TEXT NOT NULL, sport TEXT NOT NULL
);
CREATE TABLE sources(
    id INTEGER PRIMARY KEY, url TEXT NOT NULL UNIQUE, collected_at TEXT NOT NULL,
    sha256 TEXT NOT NULL, league TEXT NOT NULL REFERENCES leagues(name),
    season TEXT NOT NULL, raw_rows INTEGER NOT NULL, played INTEGER NOT NULL,
    unique_fixtures INTEGER NOT NULL, teams INTEGER NOT NULL,
    UNIQUE(league,season)
);
CREATE TABLE matches(
    id INTEGER PRIMARY KEY, date TEXT NOT NULL, league TEXT NOT NULL REFERENCES leagues(name),
    season TEXT NOT NULL, home TEXT NOT NULL, away TEXT NOT NULL,
    hg INTEGER NOT NULL CHECK(typeof(hg)='integer' AND hg>=0),
    ag INTEGER NOT NULL CHECK(typeof(ag)='integer' AND ag>=0),
    source_id INTEGER NOT NULL REFERENCES sources(id),
    CHECK(home<>away), UNIQUE(league,season,date,home,away)
);
CREATE INDEX matches_home_date ON matches(home,date DESC);
CREATE INDEX matches_away_date ON matches(away,date DESC);
CREATE INDEX matches_date ON matches(date DESC);
CREATE INDEX matches_source ON matches(source_id);
CREATE TABLE match_names(
    match_id INTEGER PRIMARY KEY REFERENCES matches(id),
    source_home TEXT NOT NULL, source_away TEXT NOT NULL
);
CREATE VIEW teams AS SELECT league,home AS name FROM matches
    UNION SELECT league,away FROM matches;
CREATE VIEW seasons AS SELECT league,season,COUNT(*) AS matches,
    MIN(date) AS first_date, MAX(date) AS last_date,
    SUM(hg) AS home_goals,SUM(ag) AS away_goals
    FROM matches GROUP BY league,season;
"""


def get_bytes(source, revision, cache):
    digest = source["sha256"]
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid source hash")
    path = source["path"]
    if not re.fullmatch(r"\d{4}-\d{2}/[a-z]{2}\.1\.json", path):
        raise ValueError("Unexpected season file path")
    expected = f"https://raw.githubusercontent.com/openfootball/football.json/{revision}/{path}"
    if source["url"] != expected:
        raise ValueError(f"Unexpected source URL for {path}")
    local = cache / f"{digest}.json" if cache else None
    if local and local.is_file():
        with local.open("rb") as stream:
            raw = stream.read(MAX_SOURCE_BYTES + 1)
    else:
        with urlopen(expected, timeout=20) as stream:
            raw = stream.read(MAX_SOURCE_BYTES + 1)
    if (len(raw) > MAX_SOURCE_BYTES or len(raw) != source["bytes"]
            or hashlib.sha256(raw).hexdigest() != digest):
        raise ValueError(f"Size or digest mismatch in {path}")
    if local and not local.exists():
        local.write_bytes(raw)
    return raw


def normalize(raw, source):
    """One row per dated fixture with published full-time goals."""
    games = json.loads(raw)["matches"]
    collected = datetime.fromisoformat(source["collected_at"]).astimezone(timezone.utc).date()
    fixtures = {}
    played = 0
    names = set()
    for game in games:
        score = (game.get("score") or {}).get("ft")
        if score is None:
            continue
        played += 1
        if len(score) != 2 or any(type(n) is not int or n < 0 for n in score):
            raise ValueError(f"Invalid full-time score in {source['path']}")
        home, away = game["team1"], game["team2"]
        if home == away or not all(isinstance(t, str) and t.strip() == t and t for t in (home, away)):
            raise ValueError(f"Invalid team names in {source['path']}")
        names.update((home, away))
        day = date.fromisoformat(game["date"])
        if day > collected:
            raise ValueError(f"Result dated after collection in {source['path']}")
        key = (day.isoformat(), source["league"], source["season"], home, away)
        result = (*score, source["id"])
        if key in fixtures and fixtures[key] != result:
            raise ValueError(f"Conflicting result for {key}")
        fixtures[key] = result
    for column, actual in (("raw_rows", len(games)), ("played", played),
                           ("unique_fixtures", len(fixtures)), ("teams", len(names))):
        if source[column] != actual:
            raise ValueError(f"{column} count differs from manifest for {source['path']}")
    return sorted(key + result for key, result in fixtures.items())


def generate(manifest, aliases, db_path, js_path, cache):
    revision = manifest["revision"]
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("A full Git commit is required")
    sources = manifest["sources"]
    source_fields = ("id", "url", "collected_at", "sha256", "league", "season",
                     "raw_rows", "played", "unique_fixtures", "teams")
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript(SCHEMA)
        for source in sources:
            db.execute("INSERT OR IGNORE INTO leagues VALUES(?,?,?)",
                       (source["league"], source["country"], manifest["sport"]))
            db.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?,?,?,?)",
                       [source[k] for k in source_fields])
            rows = normalize(get_bytes(source, revision, cache), source)
            mappings = aliases.get(source["league"], {})
            source_names = {name for row in rows for name in row[3:5]}
            canonical_names = {mappings.get(name, name) for name in source_names}
            if len(source_names) != len(canonical_names):
                raise ValueError(f"Ambiguous club identity within {source['path']}")
            for day, league, season, home, away, hg, ag, source_id in rows:
                cursor = db.execute(f"INSERT INTO matches ({FIELDS}) VALUES(?,?,?,?,?,?,?,?)",
                                    (day, league, season, mappings.get(home, home),
                                     mappings.get(away, away), hg, ag, source_id))
                db.execute("INSERT INTO match_names VALUES(?,?,?)", (cursor.lastrowid, home, away))
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Database integrity check failed")
        order = "ORDER BY date,league,home,away"
        data = {"matches": list(db.execute(f"SELECT {FIELDS} FROM matches {order}")),
                "sources": [{k: s[k] for k in source_fields} for s in sources]}
        if len(data["matches"]) != sum(s["unique_fixtures"] for s in sources):
            raise ValueError("Database and manifest totals differ")
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    js_path.write_text("window.DH_DATA=" + encoded.replace("<", "\\u003c") + ";\n",
                       encoding="utf-8", newline="\n")
    return len(data["matches"])


def verify_archive(db_path, js_path, sources):
    """Check the shipped outputs using a read-only SQLite connection."""
    raw = js_path.read_text(encoding="utf-8")
    prefix = "window.DH_DATA="
    if not raw.startswith(prefix) or not raw.endswith(";\n"):
        raise ValueError("Invalid browser archive wrapper")
    web = json.loads(raw[len(prefix):-2])
    with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Invalid foreign key")
        database_sources = [dict(r) for r in db.execute("SELECT * FROM sources ORDER BY id")]
        expected_sources = [{k: s[k] for k in database_sources[0]} for s in sources]
        if database_sources != expected_sources or database_sources != web["sources"]:
            raise ValueError("Evidence records differ between manifest and release formats")
        browser_rows = [list(r) for r in db.execute(
            f"SELECT {FIELDS} FROM matches ORDER BY date,league,home,away")]
        if web["matches"] != browser_rows:
            raise ValueError("Browser and SQLite match records differ")
        raw_labels = db.execute("SELECT COUNT(*) FROM match_names").fetchone()[0]
        if len(browser_rows) != sum(s["unique_fixtures"] for s in sources) or raw_labels != len(browser_rows):
            raise ValueError("Row counts differ from manifest or evidence names")
        summaries = [dict(r) for r in db.execute("""
            SELECT m.league, COUNT(*) AS matches, SUM(hg+ag) AS goals,
                SUM(hg>ag) AS home_wins, SUM(hg=ag) AS draws, SUM(hg<ag) AS away_wins
            FROM matches m GROUP BY m.league ORDER BY m.league
        """)]
        team = db.execute("SELECT name FROM teams ORDER BY name LIMIT 1").fetchone()[0]
        search = "SELECT id FROM matches WHERE home=? OR away=? ORDER BY date DESC LIMIT 20"
        plans = [r[3] for r in db.execute("EXPLAIN QUERY PLAN " + search, (team, team))]
        if not all(any(index in plan for plan in plans) for index in ("matches_home_date", "matches_away_date")):
            raise ValueError("Expected home and away team search indexes")
        durations = []
        for _ in range(101):
            start = perf_counter_ns()
            result = db.execute(search, (team, team)).fetchall()
            durations.append((perf_counter_ns() - start) / 1_000_000)
        if len(result) != 20:
            raise ValueError("Unexpected team search result count")
        span = list(db.execute("SELECT MIN(date),MAX(date) FROM matches").fetchone())
        return {
            "integrity": "ok", "browser_rows_verified": len(browser_rows),
            "source_hash_entries": len(sources), "date_range": span,
            "canonical_teams": db.execute("SELECT COUNT(*) FROM teams").fetchone()[0],
            "unscored_source_rows": sum(s["raw_rows"] - s["played"] for s in sources),
            "duplicate_scored_rows": sum(s["played"] - s["unique_fixtures"] for s in sources),
            "leagues": summaries, "team_query": {"name": team, "rows": len(result),
                "warm_runs": 100, "median_ms": round(statistics.median(durations[1:]), 3),
                "plan": plans}, "sqlite_version": sqlite3.sqlite_version,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "sources.json")
    parser.add_argument("--aliases", type=Path, default=ROOT / "data" / "team-aliases.json")
    parser.add_argument("--output-root", type=Path, default=ROOT)
    parser.add_argument("--cache", type=Path, help="Optional directory of checked source documents")
    parser.add_argument("--verify-only", action="store_true", help="Read and validate both delivered formats offline")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    aliases = json.loads(args.aliases.read_text(encoding="utf-8"))
    db = args.output_root / "dragonhydra" / "assets" / "sports.sqlite3"
    js = args.output_root / "docs" / "playground" / "data.js"
    if args.verify_only:
        print(json.dumps(verify_archive(db, js, manifest["sources"]), indent=2))
        return
    for path in (db.parent, js.parent, args.cache):
        if path is not None:
            path.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output_root) as temp:
        db_tmp, js_tmp = Path(temp) / db.name, Path(temp) / js.name
        count = generate(manifest, aliases, db_tmp, js_tmp, args.cache)
        db_tmp.replace(db)
        js_tmp.replace(js)
    print(f"{count:,} historical results from {len(manifest['sources'])} league-season files")


if __name__ == "__main__":
    main()
