"""Community mission dispatch and reproducible research notebooks."""
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
import json

from .market_analysis import calculate_market
from .mission_stats import ratings, summarize, wilson
from .season_models import fit, score
from .network import collect
from .strategy_lab import STRATEGIES
from .strategy_store import run_strategy
from .store import ASSETS, now, sources, status

REGISTRY = json.loads((ASSETS / "missions.json").read_text(encoding="utf-8"))["missions"]
MISSIONS = {row["id"]: row["title"] for row in REGISTRY}


def save_quote(db, event, book, observed, reference, prices):
    if not all(isinstance(v, str) and 0 < len(v.strip()) <= 250 for v in (event, book, reference)):
        raise ValueError("Supply an event identifier, bookmaker and evidence reference")
    stamp = datetime.fromisoformat(observed.replace("Z", "+00:00"))
    if stamp.utcoffset() is None:
        raise ValueError("The quote time must include a timezone")
    from datetime import timezone
    observed = stamp.astimezone(timezone.utc).isoformat()
    market = calculate_market({"market":"1X2","prices":dict(zip(("home","draw","away"),prices,strict=True))})
    db.execute("""CREATE TABLE IF NOT EXISTS quotes(event TEXT,book TEXT,observed TEXT,reference TEXT,
               market TEXT, UNIQUE(event,book,observed))""")
    db.execute("INSERT INTO quotes VALUES(?,?,?,?,?)", (event.strip(),book.strip(),observed,reference.strip(),json.dumps(market)))
    return {"event":event, "book":book, "observed":observed, "overround":market["overround"]}


def quote_study(db, mission):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='quotes'").fetchone():
        return {}, ["Add cited full-time 1X2 price sets using the quotes command or desktop notebook."]
    latest = db.execute("SELECT event FROM quotes ORDER BY observed DESC LIMIT 1").fetchone()
    if latest is None:
        return {}, ["No recorded quotes."]
    rows = [dict(r) for r in db.execute("SELECT * FROM quotes WHERE event=? ORDER BY observed", (latest[0],))]
    for row in rows:
        row["market"] = json.loads(row["market"])
    if mission == "Q07":
        return rows[-1], []
    if mission == "Q06":
        book = rows[-1]["book"]
        series = [r for r in rows if r["book"]==book]
        if len(series)<2:
            return {"last_quote":series[-1]}, ["A second observation for this event and bookmaker is needed."]
        a,b = series[-2:]
        return {"opening_of_pair":a,"closing_of_pair":b, "decimal_price_change":{
            k:str(Decimal(b["market"]["outcomes"][k]["decimal"])-Decimal(a["market"]["outcomes"][k]["decimal"]))
            for k in a["market"]["outcomes"]}}, []
    current = {r["book"]:r for r in rows if r["observed"]==rows[-1]["observed"]}
    return {"event":latest[0],"as_of":rows[-1]["observed"],"books":list(current.values()),
            "highest_decimal":{k:str(max(Decimal(r["market"]["outcomes"][k]["decimal"]) for r in current.values()))
                               for k in ("home","draw","away")}}, ([] if len(current)>1 else ["Comparison requires another book observed at the same instant."])


def league_table(db):
    return [dict(r) for r in db.execute("""SELECT league,count(*) matches,round(avg(hg+ag),4) goals_per_match,
                  round(avg(hg>ag),4) home_win_share, round(avg(hg=ag),4) draw_share,
                  min(date) first_date,max(date) last_date FROM games GROUP BY league ORDER BY league""")]


def evaluate(db, league=None):
    if not league:
        league = db.execute("SELECT league FROM games GROUP BY league ORDER BY count(*) DESC,league LIMIT 1").fetchone()[0]
    seasons = db.execute("SELECT season,min(date),max(date) FROM games WHERE league=? GROUP BY season ORDER BY max(date) DESC", (league,)).fetchall()
    if len(seasons)<2:
        return {"gap":"Two non-overlapping seasons are required", "league":league}
    holdout = seasons[0]
    train = next((s for s in seasons[1:] if s[2] < holdout[1]), None)
    if not train:
        return {"gap":"No season ended before the holdout began","league":league}
    def season_rows(season):
        return db.execute("SELECT date,home,away,hg,ag,source_id FROM games WHERE league=? AND season=? ORDER BY date,home,away", (league,season)).fetchall()
    training, test = season_rows(train[0]), season_rows(holdout[0])
    return {"league":league,"source_ids":sorted({r[5] for r in (*training,*test)}),"train_season":train[0],"train_matches":len(training),"train_end":train[2],
            "holdout_season":holdout[0],"holdout_start":holdout[1],"holdout_matches":len(test),
            "metrics":score(test,fit(training),["frequency","elo","poisson"]),
            "basis":"Frozen prior-season training. Uniform, smoothed frequency, Elo and independent Poisson. Lower multiclass Brier and log loss are better."}


def run_mission(db, mission="Q20", *, team=None, league=None, connected=False, persist=True):
    key = mission.upper()
    from .knowledge import KTOOLS,FOUNDATION,public_claims
    if key in KTOOLS:
        from .knowledge_io import knowledge_db
        from .knowledge_service import command
        from .strategy_store import inputs
        games=inputs(db)[0]
        with knowledge_db() as library:
            if key=="K02" or key=="K05":
                from .knowledge import RECOVERY
                subject=FOUNDATION if key=="K02" else RECOVERY
                question="Seasonal evolution of S01 Over 1.5" if key=="K02" else command(library,games,"inspect",{"entry":subject})["entry"]["claim"]
                p=command(library,games,"plan",{"entry":subject,"question":question})
                data=command(library,games,"run",{"plan_id":p["plan_id"]})
            else:
                action={"K01":"search","K03":"contradictions","K04":"dashboard"}[key]
                data=command(library,games,action,{})
        report={"mission":key,"title":KTOOLS[key],"created":now(),"findings":data,"evidence":["Versioned local knowledge database"]}
        if persist:
            report["report_id"]=db.execute("INSERT INTO reports(created,mission,body) VALUES(?,?,?)",(report["created"],key,json.dumps(report))).lastrowid
        return report
    if key in STRATEGIES:
        return run_strategy(db,key,league=league,persist=persist)
    if key not in MISSIONS:
        raise ValueError("Choose a mission Q01 through Q20")
    if league and not db.execute("SELECT 1 FROM games WHERE league=? LIMIT 1",(league,)).fetchone():
        raise ValueError("Unknown league")
    games = db.execute("SELECT date,home,away,hg,ag,source_id FROM games WHERE (? IS NULL OR league=?) ORDER BY date,home,away", (league,league)).fetchall()
    all_sources = sources(db)
    ids = {r[5] for r in games}
    report = {"mission":key, "title":MISSIONS[key],"created":now(),"mode":"connected" if connected else "offline",
              "classification":"Historical observations and deterministic calculations", "scope":{"league":league,"team":team},
              "historical_matches":len(games),"findings":{}, "evidence":[s for s in all_sources if s["id"] in ids],
              "online":[], "gaps":[]}
    f = report["findings"]
    gaps = report["gaps"]
    if key in ("Q03","Q06","Q07"):
        report["findings"],report["gaps"] = quote_study(db,key)
    elif key in ("Q13","Q17"):
        f["out_of_sample_evaluation"] = evaluate(db,league)
        ids = set(f["out_of_sample_evaluation"].get("source_ids",[]))
        report["evidence"] = [s for s in all_sources if s["id"] in ids]
        if key=="Q17":
            f["validation_method"] = "Predictions use only the completed training season; probability bias is reported per outcome in home/draw/away order."
            archived = json.loads((ASSETS/"backtest.json").read_text(encoding="utf-8"))
            f["original_frozen_benchmark"] = {"cutoff":archived["training_snapshot_date"],"folds":[
                {"league":name,"training_source":group["train"]["url"],"holdout":fold["source"],"uniform":fold["uniform"],"frequency":fold["frequency"]}
                for name,group in archived["leagues"].items() for fold in group["holdouts"]]}
    elif key=="Q14" or key=="Q15":
        f["source_inventory"] = all_sources
        f["coverage"] = status(db)
    elif key=="Q16":
        f["leagues"] = [r for r in league_table(db) if not league or r["league"]==league]
    elif key in ("Q04","Q12"):
        counts = Counter(name for r in games for name in (r[1],r[2]))
        selected = team or (counts.most_common(1)[0][0] if counts else None)
        subset = [r for r in games if selected and selected.casefold() in (r[1].casefold(),r[2].casefold())]
        if not subset:
            gaps.append("No historical matches for this team in scope.")
        else:
            selected = next(name for name in subset[-1][1:3] if name.casefold()==selected.casefold())
            if key=="Q04":
                ids = {r[5] for r in subset}
                report["evidence"] = [s for s in all_sources if s["id"] in ids]
            f.update(team=selected, full_period=summarize(subset, selected), recent_five=summarize(subset[-5:], selected),
                     most_recent=[dict(r) for r in reversed(subset[-5:])])
            if key=="Q12":
                f["leading_elo"] = sorted(ratings(games).items(),key=lambda pair:-pair[1])[:10]
    elif games and key in ("Q05","Q08","Q10"):
        summary = summarize(games)
        if key=="Q05":
            f.update(home_wins=summary["wins"],home_win_share=summary["win_share"],
                     wilson_95=wilson(summary["wins"],len(games)), basis="Historical home wins; Wilson binomial interval assumes independent matches.")
        elif key=="Q08":
            f.update(summary)
            f["total_goal_distribution"] = dict(sorted(Counter(r[3]+r[4] for r in games).items()))
        else:
            f["frequent_scorelines"] = Counter(f"{r[3]}–{r[4]}" for r in games).most_common(12)
            f["basis"] = "Observed frequencies in this historical sample."
    else:
        f.update(archive=status(db),latest_historical_results=[dict(r) for r in reversed(games[-5:])])
        if key in ("Q01","Q19","Q20"):
            f["historical_goal_statistics"] = summarize(games)
        if key=="Q20":
            f["league_comparison"] = [r for r in league_table(db) if not league or r["league"]==league]
    providers = {"Q01":["football","openliga"],"Q02":["football","basketball"],"Q09":["football"],"Q11":["football","basketball"],
                 "Q15":["openliga","news"],"Q18":["news","football"],"Q19":["football","news"],"Q20":["openliga","football","basketball","news"]}.get(key,[])
    if connected:
        report["online"] = [collect(p,tomorrow=(key=="Q01")) for p in providers]
        if key=="Q18":
            headlines = [x["headline"] for p in report["online"] if p["provider"]=="news" for x in p.get("observations",[]) if x.get("headline")]
            fixtures = [x["event"] for p in report["online"] if p["provider"]=="football" for x in p.get("observations",[])]
            f["literal_name_matches"] = [{"fixture":event,"headline":h} for event in fixtures for h in headlines
                if any(len(name.strip())>2 and name.strip().casefold() in h.casefold() for name in event.split(" at "))]
            if not f["literal_name_matches"]:
                gaps.append("No explicit fixture-team name matched the collected headlines.")
    elif providers:
        gaps.append("Enable connected mode for current provider observations.")
    if key in ("Q01","Q02","Q09","Q11","Q19","Q20"):
        gaps.append("Coverage depends on the selected feeds. The bundled historical archive covers association football.")
    if persist:
        cur = db.execute("INSERT INTO reports(created,mission,body) VALUES(?,?,?)",(report["created"],key,json.dumps(report,ensure_ascii=False)))
        report["report_id"] = cur.lastrowid
    return report

