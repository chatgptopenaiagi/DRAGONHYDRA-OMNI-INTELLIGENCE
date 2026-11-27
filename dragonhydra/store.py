"""Read-only bundled archive plus a per-user SQLite research notebook."""
import csv
import hashlib
import io
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
COLUMNS = "date league season home away hg ag".split()
MAX_FILE = 5_000_000


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def notebook_path():
    if os.getenv("DRAGONHYDRA_HOME"):
        root = Path(os.environ["DRAGONHYDRA_HOME"])
    elif os.name == "nt":
        root = Path(os.environ["LOCALAPPDATA"]) / "DRAGONHYDRA Community"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "dragonhydra-community"
    return root / "research.sqlite3"


@contextmanager
def connect(path=None):
    target = Path(path or notebook_path())
    target.parent.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(target.resolve().as_uri(), uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("ATTACH DATABASE ? AS archive", ((ASSETS / "sports.sqlite3").resolve().as_uri() + "?mode=ro&immutable=1",))
        db.executescript("""
            CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY, name TEXT, sha256 TEXT UNIQUE, collected_at TEXT);
            CREATE TABLE IF NOT EXISTS results(date TEXT, league TEXT, season TEXT, home TEXT, away TEXT,
                hg INTEGER, ag INTEGER, source_id INTEGER, UNIQUE(date,league,home,away));
            CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, created TEXT, mission TEXT, body TEXT);
            CREATE TEMP VIEW games AS SELECT date,league,season,home,away,hg,ag,source_id FROM archive.matches
                UNION ALL SELECT date,league,season,home,away,hg,ag,-source_id FROM main.results;
        """)
        with db:
            yield db
    finally:
        db.close()


def status(db):
    row = db.execute("SELECT count(*) matches,count(distinct league) leagues,count(distinct season) seasons,min(date) first_date,max(date) last_date FROM games").fetchone()
    return dict(row, saved_reports=db.execute("SELECT count(*) FROM reports").fetchone()[0],
                imported_results=db.execute("SELECT count(*) FROM results").fetchone()[0])


def import_results(db, name, raw):
    if len(raw) > MAX_FILE:
        raise ValueError("Maximum import size is 5 MB")
    digest = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8-sig")
    if name.lower().endswith(".csv"):
        items = csv.DictReader(io.StringIO(text, newline=""))
    elif name.lower().endswith(".json"):
        items = json.loads(text)
        if not isinstance(items, list):
            raise ValueError("Expected a JSON list of match objects")
    else:
        raise ValueError("Choose a UTF-8 CSV or JSON file")
    aliases = {(r[0].casefold(),r[1].casefold()):r[2] for r in db.execute("""
        SELECT DISTINCT m.league,n.source_home,m.home FROM archive.matches m JOIN archive.match_names n ON n.match_id=m.id
        UNION SELECT m.league,n.source_away,m.away FROM archive.matches m JOIN archive.match_names n ON n.match_id=m.id
        UNION SELECT league,home,home FROM archive.matches UNION SELECT league,away,away FROM archive.matches""")}
    leagues = {r[0].casefold():r[0] for r in db.execute("SELECT DISTINCT league FROM games")}
    values = []
    for n, row in enumerate(items, 1):
        if n > 50000 or not isinstance(row, dict) or any(k not in row for k in COLUMNS):
            raise ValueError(f"Invalid match columns or row limit at row {n}")
        labels = [row[k].strip() if isinstance(row[k], str) else "" for k in COLUMNS[:5]]
        labels[1] = leagues.get(labels[1].casefold(),labels[1])
        for i in (3,4):
            labels[i] = aliases.get((labels[1].casefold(),labels[i].casefold()),labels[i])
        if any(not v or len(v) > 128 for v in labels) or labels[3].casefold() == labels[4].casefold():
            raise ValueError(f"Invalid teams or match labels at row {n}")
        if labels[0] != date.fromisoformat(labels[0]).isoformat():
            raise ValueError(f"Expected YYYY-MM-DD at row {n}")
        try:
            scores = [int(str(row[k])) for k in ("hg", "ag")]
        except ValueError:
            raise ValueError(f"Expected integer scores at row {n}") from None
        if any(v < 0 or v > 100 for v in scores):
            raise ValueError(f"Score outside 0–100 at row {n}")
        values.append((*labels, *scores))
    if not values:
        raise ValueError("No match rows found")
    added = 0
    with db:
        db.execute("INSERT OR IGNORE INTO imports(name,sha256,collected_at) VALUES(?,?,?)", (Path(name).name[:160],digest,now()))
        source = db.execute("SELECT id FROM imports WHERE sha256=?", (digest,)).fetchone()[0]
        for day,league,season,home,away,hg,ag in values:
            old = db.execute("SELECT season,hg,ag FROM games WHERE date=? AND league=? AND home=? AND away=? LIMIT 1", (day,league,home,away)).fetchone()
            if old:
                if tuple(old) != (season,hg,ag):
                    raise ValueError(f"Conflicting result for {day}, {home} vs {away}")
                continue
            db.execute("INSERT INTO results VALUES(?,?,?,?,?,?,?,?)", (day,league,season,home,away,hg,ag,source))
            added += 1
    return {"added":added, "duplicates":len(values)-added, "sha256":digest}


def sources(db):
    public = [dict(r) for r in db.execute("SELECT * FROM archive.sources ORDER BY id")]
    private = [dict(r) for r in db.execute("SELECT -id AS id,name AS filename,collected_at,sha256 FROM imports ORDER BY id")]
    return public + private


def history(db, limit=50):
    return [dict(r) for r in db.execute("SELECT id,created,mission FROM reports ORDER BY id DESC LIMIT ?", (limit,))]

