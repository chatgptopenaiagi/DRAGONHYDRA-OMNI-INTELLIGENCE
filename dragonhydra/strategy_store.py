"""Append-only strategy records in a notebook, with an optional PostgreSQL mirror."""
import hashlib
import json
import uuid

from .store import ASSETS, now, sources
from .strategy_lab import REGISTRY, STRATEGIES, execute, validate_records


def encoded(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)


def initialize(db):
    for statement in (ASSETS/"strategy-up.sql").read_text().split(";"):
        if statement.strip():
            db.execute(statement)
    versions=[r[0] for r in db.execute("SELECT version FROM strategy_schema")]
    if versions!=[1]:
        raise ValueError("Unsupported strategy schema version")
    db.executemany("INSERT OR IGNORE INTO research_sources VALUES(?,?)",[(r["id"],encoded(r)) for r in REGISTRY["sources"]])
    db.executemany("INSERT OR IGNORE INTO strategy_versions VALUES(?,?,?)",[(k,r["version"],encoded(r)) for k,r in STRATEGIES.items()])
    if "scientific" not in [r[1] for r in db.execute("PRAGMA database_list")]:
        db.execute("ATTACH DATABASE ? AS scientific",((ASSETS/"strategy.sqlite3").resolve().as_uri()+"?mode=ro&immutable=1",))


def import_observations(db,rows):
    if not isinstance(rows,list) or len(rows)>100000:
        raise ValueError("Expected an array of at most 100,000 observations")
    initialize(db)
    # Validate the combined sequence under a writer lock before accepting a batch.
    db.execute("SAVEPOINT science_import")
    try:
        db.execute("UPDATE strategy_schema SET version=version WHERE version=1")
        known=[json.loads(r[0]) for r in db.execute("SELECT body FROM strategy_inputs")]
        validate_records(known+rows)
        added=0
        for row in rows:
            raw=encoded(row)
            digest=hashlib.sha256(raw.encode()).hexdigest()
            added+=db.execute("INSERT OR IGNORE INTO strategy_inputs VALUES(?,?,?,?,?)",(digest,row["kind"],row["reference"],now(),raw)).rowcount
        db.execute("RELEASE science_import")
    except BaseException:
        db.execute("ROLLBACK TO science_import")
        db.execute("RELEASE science_import")
        raise
    return dict(added=added,duplicates=len(rows)-added)


def inputs(db,league=None):
    initialize(db)
    # Check private imports against earlier scientific results as well as the core archive.
    combined={}
    for r in db.execute("SELECT * FROM scientific.matches UNION ALL SELECT * FROM games ORDER BY date,league,home,away"):
        if league and r[1]!=league:
            continue
        key=r[0],r[1],r[3],r[4]
        if key in combined and tuple(r)[2:7]!=combined[key][2:7]:
            raise ValueError("Imported fixture conflicts with the scientific archive")
        combined.setdefault(key,tuple(r))
    cup=[json.loads(r[0]) for r in db.execute("SELECT body FROM scientific.tournament ORDER BY id")]
    if league:
        cup=[g for g in cup if g["competition"]==league]
    records=[json.loads(r[0]) for r in db.execute("SELECT body FROM strategy_inputs ORDER BY digest")]
    documented=json.loads((ASSETS/"documented-events.json").read_text(encoding="utf-8"))
    records+=documented["records"]
    evidence=sources(db)+documented["sources"]+[json.loads(r[0]) for r in db.execute("SELECT body FROM scientific.sources ORDER BY id")]
    return list(combined.values()),cup,records,evidence


def run_strategy(db,sid,*,params=None,league=None,persist=True,details=False):
    games,cup,records,evidence=inputs(db,league)
    report,observations=execute(sid,games,cup,records,params,details or (persist and sid=="S01"))
    report.update(created=now(),experiment=str(uuid.uuid4()),league=league,evidence=[r for r in evidence if r["id"] in report["source_ids"]])
    if persist:
        db.execute("SAVEPOINT science_report")
        try:
            row=db.execute("INSERT INTO reports(created,mission,body) VALUES(?,?,?)",(report["created"],sid,encoded(report)))
            report["report_id"]=row.lastrowid
            db.execute("INSERT INTO strategy_experiments VALUES(?,?,?,?,?)",(report["experiment"],sid,report["version"],report["created"],encoded(report)))
            db.executemany("INSERT INTO strategy_observations VALUES(?,?,?)",((report["experiment"],r["fixture"],encoded(r)) for r in observations))
            db.execute("RELEASE science_report")
        except BaseException:
            db.execute("ROLLBACK TO science_report")
            db.execute("RELEASE science_report")
            raise
    if details:
        report["observations"]=observations
    return report


def mirror_postgres(db,pg):
    """Copy a notebook into a dedicated schema on an operator-supplied psycopg connection."""
    initialize(db)
    tables=["research_sources","strategy_versions","strategy_inputs","strategy_experiments","strategy_observations"]
    with pg.transaction():
        pg.execute("CREATE SCHEMA IF NOT EXISTS dragonhydra_science_v1")
        pg.execute("SET LOCAL search_path TO dragonhydra_science_v1")
        for sql in (ASSETS/"strategy-up.sql").read_text().split(";"):
            if sql.strip():
                pg.execute(sql)
        for table in tables:
            rows=db.execute("SELECT * FROM "+table)
            values=",".join(["%s"]*len(rows.description))
            with pg.cursor() as cursor:
                cursor.executemany(f"INSERT INTO {table} VALUES({values}) ON CONFLICT DO NOTHING",rows)
    return tables

