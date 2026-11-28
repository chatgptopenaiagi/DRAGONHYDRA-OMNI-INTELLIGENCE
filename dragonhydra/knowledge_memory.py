"""Scientific run identity, immutable execution history, export and recovery."""
import json
import math
import os
import platform
import re
import sqlite3
import time
from pathlib import Path

from .knowledge import (ASSETS,CARBON,DOMAINS,FOUNDATION,KTOOLS,METHODS,RECOVERY,RELEASE,STATES,TABLES,
    clock,dashboard,digest,ident,inspect_entry,install,investigate,object_row,pack,propose,public_claims,read,save_plan,write_entry)
from .knowledge_methods import climate,evolution,recovery
from .strategy_goals import DEFAULT,study


def builtin_entry(key,title,domain,claim,source,author,formula,tools,status="UNTESTED HYPOTHESIS"):
    return dict(id=key,title=title,domain=domain,claim=claim,hypothesis=claim,author=author,source=source,publication_date=None,
                formula=formula,assumptions=DOMAINS[domain]["limitations"],required_evidence=DOMAINS[domain]["data"],
                datasets={"sports":["league-archive"],"climate":["noaa-mlo-annual"],"general":[]}[domain],
                instruments=tools,status=status)


def dataset_matches(plan,dataset):
    if dataset["domain"]!=plan["domain"]:return False
    if plan["method"]=="co2":
        station=" ".join(dataset.get("entity","").lower().split())
        return station in {"mauna loa","mauna loa observatory","mauna loa observatory series","mlo"} and dataset.get("unit")=="ppm"
    return True


def dataset_record(dataset):
    return dict(id=dataset["id"],domain=dataset["domain"],title=dataset["title"],unit=dataset["unit"],entity=dataset["entity"],
                url=dataset["url"],sha256=dataset["sha256"],collected_at=dataset["collected_at"],n=len(dataset["rows"]))


def populate(db,games):
    """Create the distributable public seed only in a fresh database."""
    install(db)
    if db.execute("SELECT 1 FROM knowledge_entries").fetchone():raise ValueError("Use a new database to build a seed")
    for k,v in DOMAINS.items():db.execute("INSERT INTO knowledge_domains VALUES(?,?)",(k,pack(v)))
    for d in read("knowledge-tools.json"):db.execute("INSERT INTO computational_instruments VALUES(?,?,?)",(d["id"],d["version"],pack(d)))
    f=read("foundation-013.json");cl=read("noaa-annual.json");reg=read("strategies.json")
    manifest=dict(id="league-archive",domain="sports",title="Expanded OpenFootball scores",unit="goals",entity="fixture",
                  n=len(games),sha256=football_hash(games),references=f["report"]["evidence"],prior_release=f["revision"],archive_checksums=f["input_hashes"])
    for d in (manifest,dataset_record(cl)):db.execute("INSERT INTO dataset_versions VALUES(?,?,?,?)",(d["id"],d["domain"],d["sha256"],pack(d)))
    for d in reg["instruments"]:
        key=FOUNDATION if d["id"]=="S01" else d["id"].lower()+"-hypothesis"
        relevant=[s for s in reg["sources"] if s["id"] in d["sources"]]
        old=f["report"] if d["id"]=="S01" else None
        entry=builtin_entry(key,d["title"],"sports",d["hypothesis"],relevant[0]["url"],", ".join(s["creator"] for s in relevant),
                          d["method"],[d["id"]],old["classification"] if old else "UNTESTED HYPOTHESIS")
        entry.update(original_references=relevant,required_evidence=d["required"],assumptions=d["limitation"])
        if old:entry.update(claim="Presenter reports approximately 87% historical success",publication_date=None)
        write_entry(db,entry)
    write_entry(db,builtin_entry(RECOVERY,"Recovery intervals and team goals","sports",
        "Do teams with fewer than three days of recovery score fewer goals than those with at least five days of recovery?",
        "Mission 014 operator research specification","Operator","Mean goals(short) − mean goals(long)",["K05","S12"]))
    write_entry(db,builtin_entry(CARBON,"Atmospheric CO₂ across two time periods","climate",
        "Was annual mean carbon dioxide at Mauna Loa higher in 2000–2019 than in 1960–1979?",cl["url"],
        "NOAA Global Monitoring Laboratory and Scripps Institution of Oceanography","Mean annual ppm(later) − mean annual ppm(earlier)",["K05"]))
    plan=propose("Replicate the S01 Over 1.5 goals claim",params={"analysis_type":"replication"})
    pid=save_plan(db,FOUNDATION,plan)
    inherited=make_report(FOUNDATION,1,plan,f["report"]["findings"],manifest["sha256"],0)
    inherited.update(id="mission013-primary",software_version="0.5.0b1",source_revision=f["revision"],created=f["report"]["evidence"][0]["collected_at"],
        execution_date=None,classification=f["primary_decision"],replication_status="Imported from the verified release. Individual execution clock was not included in the published aggregate.",
        sample_size=f["report"]["sample_size"],baseline=f["report"]["findings"]["overall"]["baseline"],effect_size=f["report"]["findings"]["overall"]["difference"],
        evidence=f["report"]["evidence"],uncertainty=f["report"]["findings"]["holdout_cluster"],missing_information=f["report"]["missing"],
        conclusion="1,526/1,893 overall. The held-out exact-benchmark decision used Wilson and league-cluster intervals.")
    # Preserve the unknown original runtime clock and distinguish the import timestamp.
    previous=read("mission013-receipts.json")
    first=previous["reports"][0]
    inherited.update(created=first["created"],execution_date=first["created"],prior_experiment=first["experiment"],
        replication_status="Imported released historical experiment",prior_database_sha256=previous["database_sha256"])
    inherited["fingerprint"]=digest([f["revision"],manifest["sha256"],plan,f["report"]["findings"]])
    save_execution(db,pid,inherited)
    revised=inherited.copy()
    revised.update(id="mission013-club-sensitivity",created=clock(),method="Dyadic sandwich variance for fixtures sharing either club",
        classification="INCONCLUSIVE",result=f["dyadic_sensitivity"],uncertainty=f["dyadic_sensitivity"]["test"]["normal95"],
        conclusion=f["sensitivity_conclusion"],replication_of=inherited["id"],fingerprint=digest([inherited["fingerprint"],f["dyadic_sensitivity"]]))
    save_execution(db,pid,revised)
    correction=dict(id="club-sensitivity-013",entry=FOUNDATION,prior=inherited["id"],next=revised["id"],reason=f["sensitivity_conclusion"])
    db.execute("INSERT INTO scientific_corrections VALUES(?,?,?,?,?)",(correction["id"],FOUNDATION,inherited["id"],clock(),pack(correction)))
    write_entry(db,inspect_entry(db,FOUNDATION)["entry"]|{"status":"REPLICATION REQUIRED","assumptions":f["sensitivity_conclusion"]},expected=1)
    investigate(db,FOUNDATION,*public_claims())
    for previous_report in previous["reports"][1:]:
        sid=previous_report["mission"];key=sid.lower()+"-hypothesis"
        status=previous_report["classification"].replace("INSUFFICIENT DATA","INSUFFICIENT EVIDENCE")
        plan=propose(previous_report["hypothesis"],"sports",method="insufficient")
        plan.update(method="archived-"+sid,instrument=sid,decision="ARCHIVED",variables=previous_report["method"])
        pid=save_plan(db,key,plan)
        r=make_report(key,1,plan,previous_report["findings"],previous["database_sha256"],0)
        r.update(id=previous_report["experiment"],created=previous_report["created"],execution_date=previous_report["created"],
                 source_revision=previous["source_revision"],software_version="0.5.0b1",classification=status,sample_size=previous_report["sample_size"],
                 math_method=previous_report["method"],statistics=previous_report["uncertainty"],evidence=previous_report["evidence"],
                 missing_information=previous_report["missing"],limitations=previous_report["limitations"],basis=previous_report["basis"],
                 conclusion=previous_report["classification"],uncertainty=previous_report["uncertainty"],
                 replication_status="Imported verified Mission 013 result",fingerprint=digest([previous["source_revision"],previous_report]))
        save_execution(db,pid,r)
        entry=inspect_entry(db,key)["entry"];write_entry(db,entry|{"status":status},expected=1)
    for key,plan in [(RECOVERY,propose(inspect_entry(db,RECOVERY)["entry"]["claim"])),(CARBON,propose(inspect_entry(db,CARBON)["entry"]["claim"],"climate",{"early":[1960,1979],"late":[2000,2019]})),
                     (FOUNDATION,propose("Seasonal evolution of the S01 Over 1.5 strategy")),(FOUNDATION,propose("Replicate the S01 Over 1.5 research",params={"analysis_type":"replication"}))]:
        pid=save_plan(db,key,plan)
        out=execute_plan(db,pid,games)
        if out["report"]["state"]!="COMPLETED":raise ValueError(out["report"]["conclusion"])
    for key in (RECOVERY,CARBON):
        entry=inspect_entry(db,key)
        status=entry["experiments"][-1]["classification"]
        write_entry(db,entry["entry"]|{"status":status},entry["entry"]["version"])
    db.commit()


def football_hash(games):
    # Row IDs alone do not distinguish revised scores or changed identities.
    references={r["id"]:r["sha256"] for r in read("foundation-013.json")["report"]["evidence"]}
    return digest([references,sorted(tuple(g) for g in games)])


def make_report(key,version,plan,findings,dataset,seconds):
    p=plan["parameters"];method=plan["method"]
    classification=findings.get("classification","INSUFFICIENT EVIDENCE")
    if method=="evolution":classification="INCONCLUSIVE"
    return dict(id=ident(),entry=key,hypothesis_version=version,title=plan["question"],original_question=plan["question"],hypothesis=plan["question"],
        domain=plan["domain"],method=method,methodology=plan,parameters=p,data_sources=[plan["required_dataset"]] if plan["required_dataset"] else [],
        dataset_version=dataset,sample_size=findings.get("n",findings.get("n_a",0)+findings.get("n_b",0)),result=findings,
        baseline=findings.get("mean_b"),effect_size=findings.get("effect"),uncertainty=findings.get("interval95"),
        evidence=[],contradictory_evidence=[],replication_of=None,replication_status=p["analysis_type"],
        missing_information=[],limitations=[plan["limitations"],plan["confounders"]],classification=classification,ai_interpretation=None,
        math_method={"co2":"Difference in means","recovery":"Difference in means","over15":"Season, H2H and scoring filters","evolution":"Centered cumulative residual sums"}.get(method),
        statistics={"co2":"Five-year block bootstrap","recovery":"Paired league-season block bootstrap","over15":"Wilson and block bootstrap","evolution":"Block permutation scan with fixed alpha 0.01"}.get(method),
        software_version=RELEASE,source_revision=RELEASE,created=clock(),execution_date=clock(),seconds=seconds,
        environment={"python":platform.python_version(),"platform":sys_platform()},state="COMPLETED",
        conclusion={"co2":"Difference of later and earlier mean annual concentrations.","recovery":"Difference in goals per team appearance between short and long observed league rest.",
                "evolution":findings.get("classification"),"over15":"Historical replication of the specified filters."}.get(method,"The registered methods cannot answer the question."))


def sys_platform():
    import sys
    return sys.platform


def save_execution(db,pid,report):
    db.execute("INSERT INTO experiment_executions VALUES(?,?,?,?,?,?,?)",
        (report["id"],report["fingerprint"],pid,report["state"],report["classification"],report["created"],pack(report)))


def execute_plan(db,pid,games,force=False,climate_data=None):
    row=db.execute("SELECT entry,version,body FROM research_plans WHERE id=?",(pid,)).fetchone()
    if not row:raise ValueError("Unknown research plan")
    key,version,raw=row;plan=json.loads(raw);p=plan["parameters"];method=plan["method"]
    cl=climate_data or read("noaa-annual.json")
    imported=None
    source_error=None
    incompatible_population=False
    if p.get("dataset") in ("league-archive","noaa-mlo-annual") and p["dataset"]!=plan.get("required_dataset"):
        source_error="Dataset domain does not match the registered method"
    if p.get("dataset") not in (None,"league-archive","noaa-mlo-annual"):
        imported=object_row(db.execute("SELECT body FROM dataset_versions WHERE id=?",(p["dataset"],)).fetchone())
        if not imported or imported["domain"]!=plan["domain"] or "rows" not in imported:
            imported=None;source_error="Unavailable dataset version"
        elif not dataset_matches(plan,imported):incompatible_population=True
        elif imported["domain"]=="sports":games=imported["rows"]
        else:cl=imported
    source=dataset_record(cl) if plan["domain"]=="climate" else {"id":"league-archive","sha256":football_hash(games),"domain":"sports","n":len(games)}
    if source_error:source=dict(id=p["dataset"],domain=plan["domain"],sha256=digest(["unavailable",p["dataset"]]),n=0)
    if imported:source={k:v for k,v in imported.items() if k!="rows"}
    if plan["domain"]=="general":source=dict(id="no-matched-dataset",domain="general",sha256=digest([]),n=0)
    code=read("knowledge-build.json")["method_digest"]
    fingerprint=digest(dict(entry=key,version=version,plan=plan,dataset=source["sha256"],release=RELEASE,implementation=code))
    t=time.perf_counter()
    db.execute("SAVEPOINT knowledge_execution")
    try:
        db.execute("UPDATE knowledge_meta SET value=value WHERE key='schema'")
        prior=object_row(db.execute("SELECT body FROM experiment_executions WHERE fingerprint=? AND state='COMPLETED' ORDER BY created DESC LIMIT 1",(fingerprint,)).fetchone())
        if prior and not force:
            db.execute("RELEASE knowledge_execution")
            return dict(cached=True,report=prior)
        dataset_id=source["id"]+"@"+source["sha256"][:12]
        if not source_error and not db.execute("SELECT 1 FROM dataset_versions WHERE digest=? AND domain=?",(source["sha256"],source["domain"])).fetchone():
            db.execute("INSERT OR IGNORE INTO dataset_versions VALUES(?,?,?,?)",(dataset_id,source["domain"],source["sha256"],pack(source)))
        try:
            if source_error:raise ValueError(source_error)
            selected=[g for g in games if not p.get("league") or g[1]==p["league"]]
            if incompatible_population:
                result={"n":0,"classification":"INSUFFICIENT EVIDENCE","missing":"Dataset entity does not match the plan population"}
            elif method=="co2":
                result=climate(cl["rows"],p)
            elif method=="recovery":
                result=recovery(selected,p)
            elif method=="evolution":
                result=evolution(selected,p)
            elif method=="over15":
                # Earlier history stays available even when the evaluation period starts later.
                from .strategy_goals import features,filters,summarize,validate_params,partition,cluster_interval
                settings=validate_params(p.get("filters",{}));rows=[]
                for f in features(selected):
                    if p["start"]<=f["cutoff"]<=p["end"]:
                        abc,marks,_,_=filters(f,settings)
                        rows.append(dict(league=f["league"],season=f["season"],abc=abc,filters=marks,over=sum(f["result"])>=2,phase=partition(f["cutoff"])))
                test=[r for r in rows if r["phase"]=="test"]
                result=dict(n=len(rows),overall=summarize(rows),heldout=summarize(test),cluster=cluster_interval(test),classification="INCONCLUSIVE" if rows else "INSUFFICIENT EVIDENCE")
            else:result={"n":0,"classification":"INSUFFICIENT EVIDENCE","missing":"No operationalized method for the supplied question."}
            report=make_report(key,version,plan,result,source["sha256"],time.perf_counter()-t)
            if method=="over15":
                report.update(baseline=result["overall"]["baseline"],effect_size=result["overall"]["difference"],uncertainty=result["cluster"],
                    missing_information=["No archived eligible Over 1.5 prices."],replication_of="mission013-primary" if not p.get("filters") and not p.get("league") and p["start"]<="2015-01-01" and p["end"]>="2025-05-25" and source["sha256"]==db.execute("SELECT digest FROM dataset_versions WHERE id='league-archive'").fetchone()[0] else None)
            if method=="insufficient" or incompatible_population:
                report.update(missing_information=[result["missing"]],conclusion=result["missing"])
            if imported:report["data_sources"]=[imported["id"]]
        except (ValueError,TypeError,KeyError,ArithmeticError,IndexError) as exc:
            report=make_report(key,version,plan,{},source["sha256"],time.perf_counter()-t)
            report.update(state="FAILED",classification="INSUFFICIENT EVIDENCE",conclusion=str(exc),missing_information=["The recorded plan could not be executed"])
        report.update(fingerprint=fingerprint,implementation_digest=code,evidence=[source],random_seeds={"group_bootstrap":1405,"change_scan":1402,"league_bootstrap":1301})
        if prior:report["replication_of"]=prior["id"]
        save_execution(db,pid,report)
        db.execute("RELEASE knowledge_execution")
        return dict(cached=False,report=report)
    except BaseException:
        db.execute("ROLLBACK TO knowledge_execution");db.execute("RELEASE knowledge_execution");raise


def portable(db):
    tables={}
    for t in TABLES:
        rows=db.execute("SELECT * FROM "+t)
        tables[t]=[list(row) for row in rows]
    return {"format":"dragonhydra.knowledge/1","tables":tables,"sha256":digest(tables)}


def restore(db,archive):
    if archive.get("format")!="dragonhydra.knowledge/1" or set(archive["tables"])!=set(TABLES) or digest(archive["tables"])!=archive["sha256"]:
        raise ValueError("Invalid knowledge backup or content checksum")
    install(db)
    db.execute("SAVEPOINT knowledge_restore")
    try:
        for table in TABLES:
            columns=db.execute("PRAGMA table_info("+table+")").fetchall()
            pk=[i for i,c in sorted(enumerate(columns),key=lambda t:t[1][5]) if c[5]]
            for row in archive["tables"][table]:
                if not isinstance(row,list) or len(row)!=len(columns):raise ValueError("Invalid backup row shape")
                if table=="knowledge_terms":continue
                if table=="knowledge_meta" and row[0]=="background":continue
                if table=="knowledge_queue" and row[2] in ("RUNNING","QUEUED"):row=row[:2]+["PAUSED"]+row[3:]
                old=db.execute("SELECT * FROM "+table+" WHERE "+" AND ".join(columns[i][1]+"=?" for i in pk),[row[i] for i in pk]).fetchone()
                if old:
                    if list(old)!=row:raise ValueError("Conflicting existing scientific memory: "+table)
                else:db.execute("INSERT INTO "+table+" VALUES("+",".join("?"*len(row))+")",row)
        from .knowledge import tokens
        db.execute("DELETE FROM knowledge_terms")
        for raw, in db.execute("SELECT body FROM knowledge_versions v WHERE version=(SELECT max(version) FROM knowledge_versions WHERE entry=v.entry)"):
            current=json.loads(raw)
            words=tokens(" ".join(str(current.get(k,"")) for k in ("title","hypothesis","claim","author","formula","source","assumptions","required_evidence","domain")))
            db.executemany("INSERT INTO knowledge_terms VALUES(?,?)",[(w,current["id"]) for w in words])
        if db.execute("PRAGMA foreign_key_check").fetchone():raise ValueError("Broken scientific reference")
        db.execute("RELEASE knowledge_restore")
    except BaseException:
        db.execute("ROLLBACK TO knowledge_restore");db.execute("RELEASE knowledge_restore");raise
    return dashboard(db)

