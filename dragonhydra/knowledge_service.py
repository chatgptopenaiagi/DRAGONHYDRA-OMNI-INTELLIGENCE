"""Shared bounded commands for the CLI, desktop notebook and local browser worker."""
import json
import math
import re
import sqlite3
from datetime import date
from pathlib import Path

from .knowledge import (ASSETS,CARBON,DOMAINS,FOUNDATION,KTOOLS,RECOVERY,STATES,bounded_text,clock,dashboard,digest,
    entries,export_report,ident,inspect_entry,investigate,object_row,pack,propose,public_claims,save_plan,write_entry)
from .knowledge_memory import builtin_entry,dataset_matches,execute_plan,portable,restore


def import_dataset(db,row):
    if not isinstance(row,dict) or row.get("domain") not in ("sports","climate"):
        raise ValueError("Supported domains for measurement import are sports and climate")
    for key in ("title","url","entity","unit"):bounded_text(row.get(key),key,1000)
    rows=row.get("rows")
    if not isinstance(rows,list) or not 1<=len(rows)<=50000:raise ValueError("Expected 1–50,000 measurements")
    keys=set()
    for r in rows:
        if row["domain"]=="climate":
            if row["unit"]!="ppm" or len(r)!=3 or type(r[0])!=int or not 1700<=r[0]<=2200 or any(type(n) not in (float,int) or not math.isfinite(n) for n in r[1:]) or r[1]<=0 or r[2]<0:
                raise ValueError("Climate imports require annual means and uncertainties in ppm")
            key=r[0]
        else:
            if row["unit"]!="goals" or len(r)!=8 or not all(isinstance(x,str) and 0<len(x)<=160 for x in r[:5]) or r[3]==r[4] or any(type(x)!=int or not 0<=x<=100 for x in r[5:7]) or type(r[7])!=int:
                raise ValueError("Invalid scored fixture")
            date.fromisoformat(r[0]);key=(r[0],r[1],r[3],r[4])
        if key in keys:raise ValueError("Duplicate entity and evaluation time")
        keys.add(key)
    rows=sorted(rows);sha=digest([row["domain"],row["unit"],row["entity"],row["url"],rows])
    uid="import-"+sha
    data={k:row[k] for k in ("domain","title","url","entity","unit")}
    data.update(id=uid,sha256=sha,rows=rows,n=len(rows),collected_at=clock())
    db.execute("INSERT OR IGNORE INTO dataset_versions VALUES(?,?,?,?)",(uid,row["domain"],sha,pack(data)))
    return dict(dataset_id=uid,sha256=sha,n=len(rows))


def list_runs(db,filters):
    params=[];conditions=[]
    for col,key in (("x.state","state"),("x.classification","classification"),("p.entry","entry"),("x.fingerprint","fingerprint")):
        if filters.get(key):conditions.append(col+"=?");params.append(filters[key])
    where=" WHERE "+" AND ".join(conditions) if conditions else ""
    rows=db.execute("SELECT x.id,x.fingerprint,x.state,x.classification,x.created,p.entry FROM experiment_executions x JOIN research_plans p ON p.id=x.plan"+where+" ORDER BY x.created DESC LIMIT 500",params)
    return [dict(zip(("id","fingerprint","state","classification","created","entry"),r)) for r in rows]


def fetch_run(db,key):
    r=object_row(db.execute("SELECT body FROM experiment_executions WHERE id=?",(key,)).fetchone())
    if r is None:raise ValueError("Unknown experiment")
    return r


def quick_summary(db):
    result=dashboard(db);last=result["last"]
    if last:result["last"]={k:last.get(k) for k in ("id","title","classification","created")}
    return result


def command(db,games,action,request):
    if not isinstance(request,dict):raise ValueError("Command requires a JSON object")
    if len(pack(request))>24_000_000:raise ValueError("Knowledge input exceeds 24 MB")
    if action=="dashboard":return quick_summary(db)
    if action=="search":return entries(db,**{k:request[k] for k in ("query","domain","source","status","limit") if k in request})
    if action=="inspect":return inspect_entry(db,request["entry"])
    if action=="save_entry":return write_entry(db,request["entry"],request.get("expected_version",0))
    if action=="propose":return propose(request["question"],request.get("domain",""),request.get("parameters"),request.get("method"))
    if action=="plan":
        plan=propose(request["question"],request.get("domain",""),request.get("parameters"),request.get("method"))
        key=request.get("entry")
        if not key:
            key="question-"+digest([plan["question"],plan["domain"],request.get("source","Operator notebook")])
            if not db.execute("SELECT 1 FROM knowledge_entries WHERE id=?",(key,)).fetchone():
                entry=builtin_entry(key,plan["question"][:250],plan["domain"],plan["question"],request.get("source","Operator notebook"),request.get("author","Operator"),
                              plan["variables"],[plan["instrument"]])
                write_entry(db,entry)
        return dict(plan_id=save_plan(db,key,plan),entry=key,plan=plan)
    if action=="run":
        return execute_plan(db,request["plan_id"],games,force=request.get("replicate") is True)
    if action=="runs":return list_runs(db,request)
    if action=="receipt":return fetch_run(db,request["id"])
    if action=="compare":
        a,b=[fetch_run(db,request[k]) for k in ("left","right")]
        fields=("domain","hypothesis_version","method","dataset_version","parameters","sample_size","baseline","effect_size","uncertainty","classification")
        return dict(left=a["id"],right=b["id"],same_fingerprint=a["fingerprint"]==b["fingerprint"],
             fields={k:[a.get(k),b.get(k)] for k in fields},differences=[k for k in fields if a.get(k)!=b.get(k)])
    if action=="contradict":return investigate(db,request.get("entry",FOUNDATION),request["left"],request["right"])
    if action=="contradictions":return [json.loads(r[0]) for r in db.execute("SELECT body FROM scientific_contradictions ORDER BY created DESC")]
    if action=="correct":
        prior=fetch_run(db,request["prior"]);reason=bounded_text(request["reason"],"correction")
        record=dict(id=ident(),entry=prior["entry"],prior=prior["id"],reason=reason,created=clock())
        db.execute("INSERT INTO scientific_corrections VALUES(?,?,?,?,?)",(record["id"],record["entry"],record["prior"],record["created"],pack(record)))
        return record
    if action=="interpretation":
        prior=fetch_run(db,request["id"]);text=bounded_text(request["text"],"interpretation")
        record=dict(id=ident(),entry=prior["entry"],prior=prior["id"],ai_interpretation=text,
              model=bounded_text(request["model"],"model"),classification="AI interpretation",created=clock())
        db.execute("INSERT INTO scientific_corrections VALUES(?,?,?,?,?)",(record["id"],record["entry"],record["prior"],record["created"],pack(record)))
        return record
    if action=="datasets":
        out=[]
        for row in db.execute("SELECT body FROM dataset_versions ORDER BY id"):
            v=json.loads(row[0]);out.append({k:v[k] for k in ("id","title","unit","sha256","domain","n","url") if k in v})
        return out
    if action=="import_dataset":
        r=import_dataset(db,request["dataset"])
        queued=[]
        enabled=db.execute("SELECT value FROM knowledge_meta WHERE key='background'").fetchone()[0]=="enabled"
        if enabled:
            count=db.execute("SELECT count(*) FROM knowledge_queue WHERE state IN ('QUEUED','RUNNING','PAUSED')").fetchone()[0]
            for key,raw in db.execute("SELECT entry,body FROM research_plans ORDER BY id").fetchall():
                plan=json.loads(raw)
                if plan["method"].startswith("archived-") or plan["method"]=="insufficient" or not dataset_matches(plan,request["dataset"]):continue
                if plan["domain"]!=request["dataset"]["domain"] or count>=32 or plan["parameters"].get("dataset"):continue
                params=plan["parameters"]|{"dataset":r["dataset_id"],"analysis_type":"exploratory"}
                proposal=propose(plan["question"],plan["domain"],params,plan["method"])
                pid=save_plan(db,key,proposal)
                if db.execute("SELECT 1 FROM knowledge_queue WHERE plan=?",(pid,)).fetchone():continue
                uid=ident()
                settings=dict(timeout_seconds=45,max_rows=50000,network_calls=0,api_expenditure=0,replicate=False,trigger="dataset import")
                db.execute("INSERT INTO knowledge_queue VALUES(?,?,?,?,?,?)",(uid,pid,"QUEUED",clock(),clock(),pack(settings)))
                queued.append(uid);count+=1
        return r|{"queued":queued}
    if action=="tools":return [json.loads(r[0]) for r in db.execute("SELECT body FROM computational_instruments ORDER BY id")]
    if action=="domains":return DOMAINS
    if action=="backup":return portable(db)
    if action=="restore":return restore(db,request["archive"])
    if action=="export":
        r=fetch_run(db,request["id"]) if request.get("id") else inspect_entry(db,request["entry"])
        return {"text":export_report(r,request.get("format","json"))}
    raise ValueError("Unknown knowledge command")

