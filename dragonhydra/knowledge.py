"""Versioned scientific library, run receipts and a bounded research plan dispatcher."""
import hashlib
import html
import json
import math
import platform
import re
import sqlite3
import sys
import time
import uuid
from datetime import date,datetime,timezone
from pathlib import Path

from .knowledge_methods import STATES,climate,contradiction,evolution,recovery
from .strategy_goals import DEFAULT,study
from .strategy_lab import STRATEGIES

ASSETS=Path(__file__).parent/"assets"
RELEASE="v0.6.0-beta.1"
KTOOLS={"K01":"Strategy Knowledge Library","K02":"Strategy Evolution Engine","K03":"Scientific Contradiction Engine",
        "K04":"Persistent Scientific Memory","K05":"Universal Hypothesis Laboratory"}
FOUNDATION="over-15-foundation"
RECOVERY="recovery-goals"
CARBON="mauna-loa-co2"
TABLES=["knowledge_meta","knowledge_domains","dataset_versions","computational_instruments","knowledge_entries","knowledge_versions",
        "knowledge_terms","research_plans","experiment_executions","scientific_contradictions","scientific_corrections","knowledge_queue"]
METHODS={"over15":"sports","evolution":"sports","recovery":"sports","co2":"climate","insufficient":"general"}
DOMAINS={
 "sports":dict(entity="fixture and team appearance",units=["goals","fraction","days"],data="Dated scored fixtures and cited events",time="Earlier calendar dates only",methods=["over15","evolution","recovery"],validation="Unique teams, nonnegative full-time goals, ISO date, source ID",limitations="League-only schedules omit other competitions."),
 "climate":dict(entity="observation station and calendar year",units=["ppm"],data="Annual station means with uncertainty",time="Annual means grouped in five-year blocks",methods=["co2"],validation="Unique year, positive finite mean and nonnegative measurement uncertainty",limitations="Single station series and temporal dependence."),
 "general":dict(entity="claim and evidence record",units=["defined per entry"],data="Versioned text or mathematical claim",time="Explicit source and collection clocks",methods=["insufficient"],validation="Named source, definition, population and units",limitations="Numerical execution requires an installed domain adapter.")}
CONFIG={"short_days","long_days","early","late","start","end","filters","league","analysis_type","seed","dataset","direction"}
WORD=re.compile(r"[^\W_]+",re.UNICODE)

def pack(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def digest(obj):return hashlib.sha256(pack(obj).encode()).hexdigest()
def clock():return datetime.now(timezone.utc).isoformat(timespec="microseconds")
def ident():return str(uuid.uuid4())
def read(name):return json.loads((ASSETS/name).read_text(encoding="utf-8"))
def tokens(s):return sorted({w.casefold() for w in WORD.findall(s) if len(w)>1})
def object_row(row):return json.loads(row[0]) if row else None


def install(db):
    db.execute("PRAGMA foreign_keys=ON")
    for sql in (ASSETS/"knowledge-up.sql").read_text().split(";"):
        if sql.strip():db.execute(sql)
    for table in ("knowledge_versions","experiment_executions","scientific_contradictions","scientific_corrections"):
        for operation in ("UPDATE","DELETE"):
            db.execute(f"CREATE TRIGGER IF NOT EXISTS preserve_{table}_{operation} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'Scientific history is append-only'); END")
    v=db.execute("SELECT value FROM knowledge_meta WHERE key='schema'").fetchone()
    if v and v[0]!="1":raise ValueError("Unsupported knowledge schema")
    db.execute("INSERT OR IGNORE INTO knowledge_meta VALUES('schema','1')")
    db.execute("INSERT OR IGNORE INTO knowledge_meta VALUES('background','disabled')")


def bounded_text(value,label,maximum=20000):
    if not isinstance(value,str) or not 1<=len(value.strip())<=maximum:raise ValueError("Invalid "+label)
    return value.strip()


def write_entry(db,entry,expected=0):
    entry=dict(entry)
    title=bounded_text(entry.get("title"),"title",250)
    for k in ("claim","hypothesis","author","source","formula","assumptions","required_evidence"):
        bounded_text(entry.get(k),k)
    if entry.get("domain") not in DOMAINS or entry.get("status") not in STATES:raise ValueError("Unknown domain or status")
    key=entry.get("id") or ident()
    bounded_text(key,"knowledge identity",128)
    stamp=clock()
    db.execute("SAVEPOINT knowledge_entry")
    try:
        db.execute("INSERT OR IGNORE INTO knowledge_entries VALUES(?,?,?)",(key,entry["domain"],stamp))
        stored=db.execute("SELECT domain FROM knowledge_entries WHERE id=?",(key,)).fetchone()
        prev=db.execute("SELECT coalesce(max(version),0) FROM knowledge_versions WHERE entry=?",(key,)).fetchone()[0]
        if prev!=expected or stored[0]!=entry["domain"]:raise ValueError("Entry version or domain conflict")
        entry.update(id=key,title=title,version=prev+1,modified=stamp)
        db.execute("INSERT INTO knowledge_versions VALUES(?,?,?,?,?,?,?)",(key,prev+1,stamp,entry["status"],entry["source"],title,pack(entry)))
        db.execute("DELETE FROM knowledge_terms WHERE entry=?",(key,))
        terms=tokens(" ".join(str(entry.get(k,"")) for k in ("title","hypothesis","claim","author","formula","source","assumptions","required_evidence","domain")))
        db.executemany("INSERT INTO knowledge_terms VALUES(?,?)",[(t,key) for t in terms])
        db.execute("RELEASE knowledge_entry")
    except BaseException:
        db.execute("ROLLBACK TO knowledge_entry");db.execute("RELEASE knowledge_entry");raise
    return entry


def entries(db,query="",domain="",status="",source="",limit=100):
    if type(limit)!=int or not 1<=limit<=500:raise ValueError("Search limit is 1–500")
    conditions=["v.version=(SELECT max(w.version) FROM knowledge_versions w WHERE w.entry=v.entry)"]
    args=[]
    for col,value in (("e.domain",domain),("v.status",status),("v.source",source)):
        if value:conditions.append(col+"=?");args.append(value)
    for term in tokens(query)[:16]:
        conditions.append("EXISTS(SELECT 1 FROM knowledge_terms t WHERE t.entry=e.id AND t.term=?)");args.append(term)
    sql="SELECT v.body FROM knowledge_versions v JOIN knowledge_entries e ON e.id=v.entry WHERE "+" AND ".join(conditions)+" ORDER BY v.title LIMIT ?"
    return [json.loads(row[0]) for row in db.execute(sql,(*args,limit))]


def inspect_entry(db,key):
    versions=[json.loads(r[0]) for r in db.execute("SELECT body FROM knowledge_versions WHERE entry=? ORDER BY version",(key,))]
    if not versions:raise ValueError("Unknown knowledge entry")
    experiments=[dict(id=r[0],created=r[1],state=r[2],classification=r[3],fingerprint=r[4]) for r in db.execute(
        "SELECT x.id,x.created,x.state,x.classification,x.fingerprint FROM experiment_executions x JOIN research_plans p ON p.id=x.plan WHERE p.entry=? ORDER BY x.created",(key,))]
    related=[r[0] for r in db.execute("SELECT b.entry FROM knowledge_terms a JOIN knowledge_terms b ON b.term=a.term WHERE a.entry=? AND b.entry<>? GROUP BY b.entry ORDER BY count(*) DESC,b.entry LIMIT 5",(key,key))]
    return dict(entry=versions[-1],versions=versions,experiments=experiments,related=related,
        contradictions=[json.loads(r[0]) for r in db.execute("SELECT body FROM scientific_contradictions WHERE entry=?",(key,))],
        corrections=[json.loads(r[0]) for r in db.execute("SELECT body FROM scientific_corrections WHERE entry=?",(key,))])


def propose(question,domain="",params=None,method=None):
    question=bounded_text(question,"research question",3000)
    q=question.casefold();p=dict(params or {})
    if set(p)-CONFIG:raise ValueError("Unknown research parameter")
    # Identify an estimand before binding the question to a numerical method.
    carbon=any(w in q for w in ("co2","co₂","carbon dioxide"))
    named_station="mauna loa" in q
    rest=any(w in q for w in ("rest","recovery","recover")) and any(w in q for w in ("score","goal"))
    over=any(w in q for w in ("over 1.5","over 1,5","s01"))
    unsupported=bool(re.search(r"\b(?:conced\w*|cards?|corners?|injur\w*|temperature|weather|rain|wind|methane|global|forecast\w*|profit\w*|odds|wager\w*)\b",q))
    if method is None:
        if carbon and named_station:method="co2"
        elif rest:method="recovery"
        elif over:method="evolution" if any(w in q for w in ("change","drift","evol","stability","seasonal")) else "over15"
        else:method="insufficient"
    if unsupported or method=="co2" and not (carbon and named_station) or method=="recovery" and not rest or method in ("over15","evolution") and not over:
        method="insufficient"
    if method not in METHODS:raise ValueError("Unregistered method")
    selected=domain or METHODS[method]
    if selected not in DOMAINS:raise ValueError("Unregistered domain")
    if method!="insufficient" and METHODS[method]!=selected:method="insufficient"
    p.setdefault("start","1900-01-01");p.setdefault("end","2100-12-31")
    if date.fromisoformat(p["start"])>date.fromisoformat(p["end"]):raise ValueError("End precedes start")
    p.setdefault("analysis_type","exploratory")
    if p["analysis_type"] not in ("exploratory","replication","confirmatory"):raise ValueError("Invalid analysis class")
    if p.get("seed",1405)!=1405:raise ValueError("This protocol fixes bootstrap seed 1405")
    if method=="recovery":
        words={"two":"2","three":"3","four":"4","five":"5","six":"6","seven":"7"}
        norm=" ".join(words.get(w,w) for w in q.split())
        for key,pattern,default in [("short_days",r"(?:fewer than|less than|under)\s+(\d+)\s+days?",3),("long_days",r"(?:at least|minimum of)\s+(\d+)\s+days?",5)]:
            match=re.search(pattern,norm);p.setdefault(key,int(match[1]) if match else default)
    if method=="co2":
        years=[int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b",q)]
        years=sorted(years)
        p.setdefault("early",years[:2] if len(years)==4 else [1960,1979]);p.setdefault("late",years[2:] if len(years)==4 else [2000,2019])
    if method in ("co2","recovery"):
        default="higher" if method=="co2" else "lower"
        if method=="co2" and re.search(r"lower|decreas",q):default="lower"
        if method=="recovery" and re.search(r"score more|higher scor",q):default="higher"
        p.setdefault("direction",default)
        if p["direction"] not in ("higher","lower"):raise ValueError("Select a direction")
    # The historical S01 final season is reserved for exact replication only.
    if method in ("over15","evolution") and (p.get("filters") and DEFAULT|p["filters"]!=DEFAULT):
        if p["analysis_type"]=="confirmatory":raise ValueError("A modified S01 requires a new independent confirmation period")
        p["end"]=min(p["end"],"2024-06-30");p["analysis_type"]="exploratory"
    if p["analysis_type"]=="confirmatory" and method!="insufficient" and p["start"]<="2025-05-25" and selected=="sports":
        raise ValueError("Historical archive has been explored. Use replication or a genuinely new confirmatory period")
    spec={
      "recovery":("team appearance","recovery days and goals scored","Mean goals are equal across recovery groups","venue, team strength, fixture congestion and missing cups","S12"),
      "co2":("Mauna Loa annual station means","calendar year and dry-air ppm","The two period means are equal","station coverage, recalibration and serial dependence","K05"),
      "over15":("archived league fixtures","prior scoring, meetings, outcomes","Selected frequency equals 0.87","club repetition, selection and source coverage","S01"),
      "evolution":("chronological S01 qualifiers","time, binary outcome and prior league probability","Residual distribution is stable across the observed period","club composition, missing fixtures, repeated tests","K02"),
      "insufficient":("unspecified population","unmapped variables","Requires operational definitions","unknown confounding","K05")}[method]
    return dict(question=question,domain=selected,method=method,parameters=p,population=spec[0],variables=spec[1],null_hypothesis=spec[2],
         confounders=spec[3],instrument=spec[4],required_dataset={"sports":"league-archive","climate":"noaa-mlo-annual"}.get(selected),
         limitations=DOMAINS[selected]["limitations"],decision="INSUFFICIENT EVIDENCE" if method=="insufficient" else "READY")


def save_plan(db,key,plan):
    entry=inspect_entry(db,key)["entry"]
    if entry["domain"]!=plan["domain"]:raise ValueError("Plan domain differs from entry")
    pid=digest([key,entry["version"],plan])
    db.execute("INSERT OR IGNORE INTO research_plans VALUES(?,?,?,?)",(pid,key,entry["version"],pack(plan)))
    return pid


def public_claims():
    f=read("foundation-013.json")
    claim=dict(type="estimate",text="Approximately 87% of the originally selected fixtures succeed",source=f["research_source"]["url"],value=.87,
               unit="proportion",definition="Over 1.5 full-time goals",population=None,period=None,method=None,dataset=None,assumptions=None,n=None)
    measured=claim|dict(text="Held-out S01 qualifiers",source="v0.5.0-beta.1 / OVER-1.5-VALIDATION.md",value=253/306,n=306,
          interval=f["dyadic_sensitivity"]["test"]["normal95"],population="five European leagues",period="2024–25",dataset="OpenFootball 50 league-season documents",
          method="S01 default A–C; D unavailable",assumptions="Earlier dates, five H2Hs minimum, ten meeting window")
    return claim,measured


def investigate(db,key,left,right):
    for v in (left,right):
        bounded_text(v.get("text"),"claim");bounded_text(v.get("source"),"claim source")
    out=contradiction(left,right)
    uid=digest([key,left,right,1]);out.update(id=uid,entry=key)
    db.execute("INSERT OR IGNORE INTO scientific_contradictions VALUES(?,?,?,?,?,?)",(uid,key,out["classification"],int(out["resolved"]),clock(),pack(out)))
    return out


def dashboard(db):
    def count(sql):return db.execute(sql).fetchone()[0]
    return dict(entries=count("SELECT count(*) FROM knowledge_entries"),hypotheses=count("SELECT count(*) FROM knowledge_entries"),
        domains=count("SELECT count(*) FROM knowledge_domains"),instruments=count("SELECT count(*) FROM computational_instruments"),
        dataset_versions=count("SELECT count(*) FROM dataset_versions"),executions=count("SELECT count(*) FROM experiment_executions"),
        completed=count("SELECT count(*) FROM experiment_executions WHERE state='COMPLETED'"),failed=count("SELECT count(*) FROM experiment_executions WHERE state='FAILED'"),
        negative=count("SELECT count(*) FROM experiment_executions WHERE classification='CONTRADICTED WITHIN TESTED SCOPE'"),
        statuses=dict(db.execute("SELECT classification,count(*) FROM experiment_executions GROUP BY classification")),
        contradictions=count("SELECT count(*) FROM scientific_contradictions"),resolved=count("SELECT count(*) FROM scientific_contradictions WHERE resolved=1"),
        unresolved=count("SELECT count(*) FROM scientific_contradictions WHERE resolved=0"),
        replications=count("SELECT count(*) FROM experiment_executions WHERE json_extract(body,'$.replication_of') IS NOT NULL"),
        last=object_row(db.execute("SELECT body FROM experiment_executions ORDER BY created DESC LIMIT 1").fetchone()))


def markdown(r):
    return "# "+str(r.get("title",r.get("question","Scientific investigation")))+"\n\n"+"\n\n".join("**"+k.replace("_"," ").capitalize()+"**\n\n"+(v if isinstance(v,str) else json.dumps(v,indent=2,ensure_ascii=False)) for k,v in r.items() if k!="title")


def export_report(r,fmt):
    if fmt=="json":return json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False)
    if fmt=="md":return markdown(r)
    if fmt=="html":return '<!doctype html><html lang="en"><meta charset="utf-8"><title>Scientific investigation</title><main><pre style="white-space:pre-wrap">'+html.escape(markdown(r))+'</pre></main></html>'
    raise ValueError("Choose json, md or html")

