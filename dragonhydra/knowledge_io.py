"""Native scientific memory, scheduled work and explicit PostgreSQL replication."""
import json
import multiprocessing
import shutil
import sqlite3
import tempfile
import time
from contextlib import closing,contextmanager
from datetime import datetime,timedelta,timezone
from pathlib import Path

from .knowledge import ASSETS,TABLES,clock,digest,ident,install,object_row,pack
from .knowledge_memory import execute_plan,make_report,save_execution
from .knowledge_service import command
from .store import connect,notebook_path
from .strategy_store import inputs


@contextmanager
def knowledge_db(path=None):
    target=Path(path or notebook_path().with_name("knowledge.sqlite3"))
    target.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(target.resolve().as_uri(),uri=True,timeout=20)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        install(db)
        if not db.execute("SELECT 1 FROM knowledge_meta WHERE key='seed'").fetchone():
            db.execute("ATTACH DATABASE ? AS public_seed",((ASSETS/"knowledge.sqlite3").resolve().as_uri()+"?mode=ro&immutable=1",))
            for t in TABLES:db.execute(f"INSERT OR IGNORE INTO main.{t} SELECT * FROM public_seed.{t}")
            db.execute("INSERT OR IGNORE INTO knowledge_meta VALUES('seed','mission014-v1')")
        db.commit()
        if any(r[1]=="public_seed" for r in db.execute("PRAGMA database_list")):db.execute("DETACH DATABASE public_seed")
        with db:yield db
    finally:db.close()


def games_for(path=None):
    with connect(path) as db:return inputs(db)[0]


def native(action,request,path=None,games=None):
    if games is None:games=games_for() if action=="run" else []
    with knowledge_db(path) as db:return command(db,games,action,request)


def queue(db,action,body):
    stamp=clock()
    if action=="configure":
        enabled=body["enabled"]
        if type(enabled)!=bool:raise ValueError("Specify a boolean")
        db.execute("UPDATE knowledge_meta SET value=? WHERE key='background'",("enabled" if enabled else "disabled",))
        if not enabled:db.execute("UPDATE knowledge_queue SET state='PAUSED' WHERE state IN ('QUEUED','RUNNING')")
    elif action=="add":
        if db.execute("SELECT count(*) FROM knowledge_queue WHERE state IN ('PAUSED','QUEUED','RUNNING')").fetchone()[0]>=32:
            raise ValueError("Queue capacity is 32 jobs")
        if not db.execute("SELECT 1 FROM research_plans WHERE id=?",(body["plan_id"],)).fetchone():raise ValueError("Unknown plan")
        due=datetime.fromisoformat(body.get("due",stamp).replace("Z","+00:00"))
        if due.tzinfo is None:raise ValueError("Scheduled time requires an offset")
        limit=body.get("timeout_seconds",45)
        if type(limit)!=int or not 1<=limit<=120:raise ValueError("Job timeout must be 1–120 seconds")
        job=ident()
        settings=dict(timeout_seconds=limit,max_rows=50000,network_calls=0,api_expenditure=0,replicate=body.get("replicate") is True)
        db.execute("INSERT INTO knowledge_queue VALUES(?,?,?,?,?,?)",(job,body["plan_id"],"QUEUED",due.astimezone(timezone.utc).isoformat(timespec="microseconds"),stamp,pack(settings)))
    elif action in ("pause","resume","cancel","stop"):
        state={"pause":"PAUSED","resume":"QUEUED","cancel":"CANCELLED","stop":"CANCELLED"}[action]
        allowed={"pause":("QUEUED","RUNNING"),"resume":("PAUSED",),"cancel":("QUEUED","PAUSED","RUNNING"),"stop":("QUEUED","PAUSED","RUNNING")}[action]
        query="UPDATE knowledge_queue SET state=? WHERE state IN ("+",".join("?"*len(allowed))+")"
        args=[state,*allowed]
        if body.get("id"):query+=" AND id=?";args.append(body["id"])
        db.execute(query,args)
        if action=="stop":db.execute("UPDATE knowledge_meta SET value='disabled' WHERE key='background'")
    elif action!="status":raise ValueError("Unknown queue operation")
    return dict(background=db.execute("SELECT value FROM knowledge_meta WHERE key='background'").fetchone()[0],
        jobs=[dict(id=r[0],plan_id=r[1],state=r[2],due=r[3],settings=json.loads(r[4])) for r in db.execute("SELECT id,plan,state,due,body FROM knowledge_queue ORDER BY created DESC LIMIT 100")])


def _worker(path,legacy,pid,force,resultfile):
    # Work on a private in-memory snapshot. Only the supervising process commits an accepted result.
    with closing(sqlite3.connect(":memory:")) as local,closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)) as source:
        source.backup(local)
        games=games_for(legacy)
        if len(games)>50000:raise ValueError("Scheduled row ceiling exceeded")
        out=execute_plan(local,pid,games,force)
        Path(resultfile).write_text(pack(out),encoding="utf-8")


def tick(path=None,legacy=None):
    path=Path(path or notebook_path().with_name("knowledge.sqlite3"))
    with knowledge_db(path) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT value FROM knowledge_meta WHERE key='background'").fetchone()[0]!="enabled":return {"state":"DISABLED"}
        for jid,settings in db.execute("SELECT id,body FROM knowledge_queue WHERE state='RUNNING'"):
            if json.loads(settings).get("lease_until","")<clock():db.execute("UPDATE knowledge_queue SET state='QUEUED' WHERE id=?",(jid,))
        if db.execute("SELECT 1 FROM knowledge_queue WHERE state='RUNNING'").fetchone():return {"state":"BUSY"}
        job=db.execute("SELECT id,plan,body FROM knowledge_queue WHERE state='QUEUED' AND due<=? ORDER BY due,created LIMIT 1",(clock(),)).fetchone()
        if not job:return {"state":"IDLE"}
        jid,pid,raw=job;settings=json.loads(raw);lease=ident()
        settings.update(lease=lease,lease_until=(datetime.now(timezone.utc)+timedelta(seconds=settings["timeout_seconds"]+20)).isoformat())
        db.execute("UPDATE knowledge_queue SET state='RUNNING',body=? WHERE id=?",(pack(settings),jid))
    state="FAILED";completed=None;error=None
    with tempfile.TemporaryDirectory() as tmp:
        resultfile=Path(tmp)/"result.json"
        child=multiprocessing.get_context("spawn").Process(target=_worker,args=(path,legacy,pid,settings["replicate"],resultfile))
        child.start();start=time.monotonic()
        try:
            while child.is_alive():
                child.join(.15)
                with closing(sqlite3.connect(path)) as poll:
                    r=poll.execute("SELECT state,body FROM knowledge_queue WHERE id=?",(jid,)).fetchone()
                if r[0]!="RUNNING" or json.loads(r[1])["lease"]!=lease:return {"state":r[0]}
                if time.monotonic()-start>=settings["timeout_seconds"]:state="TIMED_OUT";break
            if not child.is_alive() and child.exitcode==0 and resultfile.is_file():
                completed=json.loads(resultfile.read_text(encoding="utf-8"));state=completed["report"]["state"]
        finally:
            if child.is_alive():child.terminate()
            child.join()
    with knowledge_db(path) as db:
        db.execute("BEGIN IMMEDIATE")
        prior=db.execute("SELECT state,body FROM knowledge_queue WHERE id=?",(jid,)).fetchone()
        if prior[0]!="RUNNING" or json.loads(prior[1])["lease"]!=lease:return {"state":prior[0]}
        if completed:
            r=completed["report"]
            duplicate=db.execute("SELECT id FROM experiment_executions WHERE fingerprint=? AND state='COMPLETED' ORDER BY created LIMIT 1",(r["fingerprint"],)).fetchone()
            if duplicate and not settings["replicate"]:settings["experiment"]=duplicate[0]
            else:
                if not db.execute("SELECT 1 FROM experiment_executions WHERE id=?",(r["id"],)).fetchone():save_execution(db,pid,r)
                settings["experiment"]=r["id"]
        elif state in ("FAILED","TIMED_OUT"):
            key,version,raw=db.execute("SELECT entry,version,body FROM research_plans WHERE id=?",(pid,)).fetchone()
            plan=json.loads(raw)
            r=make_report(key,version,plan,{},None,time.monotonic()-start)
            r.update(state="FAILED",conclusion="Bounded queue execution "+state.lower(),fingerprint=digest([pid,jid,state]),
                     missing_information=["Worker did not return a verified scientific result"])
            save_execution(db,pid,r);settings["experiment"]=r["id"]
        settings["finished"]=clock()
        db.execute("UPDATE knowledge_queue SET state=?,body=? WHERE id=?",(state,pack(settings),jid))
        return dict(id=jid,state=state,settings=settings)


def mirror(db,pg):
    """Explicit snapshot replication into a schema dedicated to the universal laboratory."""
    with pg.transaction():
        pg.execute("CREATE SCHEMA IF NOT EXISTS dragonhydra_knowledge_v1")
        pg.execute("SET LOCAL search_path TO dragonhydra_knowledge_v1")
        for sql in (ASSETS/"knowledge-up.sql").read_text().split(";"):
            if sql.strip():pg.execute(sql)
        for table in TABLES:
            rows=db.execute("SELECT * FROM "+table)
            placeholders=",".join(["%s"]*len(rows.description))
            with pg.cursor() as cursor:
                # Control state and search terms are derived snapshot tables. Scientific history is append-only.
                if table in ("knowledge_meta","knowledge_terms","knowledge_queue"):
                    cursor.execute(f"DELETE FROM {table}")
                keys=[c[1] for c in sorted(db.execute("PRAGMA table_info("+table+")"),key=lambda c:c[5]) if c[5]]
                names=[col[0] for col in rows.description]
                positions=[names.index(k) for k in keys]
                for record in rows:
                    cursor.execute(f"INSERT INTO {table} VALUES({placeholders}) ON CONFLICT DO NOTHING",record)
                    if cursor.rowcount==0:
                        cursor.execute("SELECT * FROM "+table+" WHERE "+" AND ".join(k+"=%s" for k in keys),[record[i] for i in positions])
                        if tuple(cursor.fetchone())!=tuple(record):raise ValueError("Divergent scientific history in "+table)
    return {"schema":"dragonhydra_knowledge_v1","tables":len(TABLES)}

