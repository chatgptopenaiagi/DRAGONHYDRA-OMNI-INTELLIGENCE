"""Portable scientific dispatch. CPython and the browser worker use the same functions."""
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from itertools import groupby
from pathlib import Path

from .season_models import fit, score
from .strategy_events import documented_changes, goal_market, latest, margins, mean, specialist
from .strategy_goals import DEFAULT, TEST_START, fixture_key, form_models, partition, scores, study
from .strategy_markets import SYNTHETIC, ledger, math_study, number, quotes, series_study, utc

REGISTRY=json.loads((Path(__file__).parent/"assets/strategies.json").read_text(encoding="utf-8"))
STRATEGIES={d["id"]:d for d in REGISTRY["instruments"]}
CLASSIFICATIONS=["SUPPORTED WITHIN TESTED SCOPE","CONTRADICTED WITHIN TESTED SCOPE","INCONCLUSIVE","INSUFFICIENT DATA","NOT IMPLEMENTED"]


def risk_example():
    rng=random.Random(1324)
    start=datetime(2000,1,1,tzinfo=timezone.utc)
    out=[]
    for i in range(80):
        day=start+timedelta(days=i)
        out.append(dict(kind="ledger",basis="simulated",strategy="Fixed virtual unit",p=.49,decimal=2.0,
            estimated=day.isoformat(),kickoff=(day+timedelta(hours=1)).isoformat(),settled=(day+timedelta(hours=3)).isoformat(),
            fixture=f"simulation-{i}",units=1,notes="Seed 1324",reference="Synthetic IID Bernoulli demonstration",
            outcome="win" if rng.random()<.49 else "loss"))
    return out


def benchmark(matches):
    by=defaultdict(list)
    for day,lg,ss,h,a,hg,ag,source in matches:
        by[lg,partition(day)].append((day,h,a,hg,ag,source))
    result={}
    for lg in sorted({r[1] for r in matches}):
        train=by[lg,"train"]
        if not train:
            continue
        model=fit(sorted(train))
        result[lg]={phase:score(by[lg,phase],model,["frequency","poisson","elo"]) for phase in ("validation","test") if by[lg,phase]}
    return result


def congestion(matches,records):
    last={}
    days=defaultdict(list)
    counts=defaultdict(lambda:[1,2])
    cases=[]
    weather={r["fixture"]:r for r in records if r["kind"]=="environment" and utc(r["observed"])<utc(r["kickoff"])}
    for day,group in groupby(sorted(matches),key=lambda r:r[0]):
        batch=list(group)
        ordinal=date.fromisoformat(day).toordinal()
        for r in batch:
            _,league,ss,h,a,hg,ag,_=r
            home,away=(league,h),(league,a)
            if home not in last or away not in last:
                continue
            rests=[ordinal-last[home],ordinal-last[away]]
            dist=(min(rests[0],21)-min(rests[1],21))/7
            y=hg>ag
            prior=counts[league][0]/counts[league][1]
            obs=weather.get(fixture_key(r))
            cases.append((partition(day),prior,dist,y,obs))
            days[min(rests)<=3].append(y)
        for _,league,ss,h,a,hg,ag,_ in batch:
            last[league,h]=last[league,a]=ordinal
            counts[league][0]+=hg>ag
            counts[league][1]+=1
    models={}
    for label,use_rest,use_weather in [("league",False,False),("league_plus_rest",True,False),("rest_plus_temperature",True,True)]:
        sample=[c for c in cases if not use_weather or c[4] and "temperature_c" in c[4]]
        weights=[0.,0.]
        predictions=defaultdict(list)
        for phase,p,dist,y,obs in sample:
            x=(dist if use_rest else 0,number(obs["temperature_c"],-80,65)/20 if use_weather else 0)
            estimate=1/(1+math.exp(-max(-30,min(30,math.log(p/(1-p))+sum(a*b for a,b in zip(x,weights))))))
            predictions[phase].append((estimate,y))
            if phase=="train":
                weights=[w+.005*(y-estimate)*v for w,v in zip(weights,x)]
        models[label]={phase:scores(predictions[phase]) for phase in ("validation","test")}
        if use_weather:
            models["matched_weather_league_baseline"]={phase:scores([(p,y) for split,p,dist,y,obs in sample if split==phase]) for phase in ("validation","test")}
    return dict(n=len(cases),short_rest_count=len(days[True]),home_win_short_rest=mean(days[True]),
                home_win_other=mean(days[False]),models=models,weather_matches=sum(bool(r[4]) for r in cases))


def validate_records(records):
    kinds={"quote","ledger","news","manager","rule","environment","system","match_events"}
    ledger_ids={}
    for r in records:
        if not isinstance(r,dict) or r.get("kind") not in kinds or not isinstance(r.get("reference"),str) or not r["reference"].strip():
            raise ValueError("Every observation needs a recognized kind and evidence reference")
        if r["kind"]=="match_events":
            date.fromisoformat(r["date"])
            if not all(isinstance(r.get(k),str) and r[k].strip() for k in ("fixture","competition","season","home","away","stage")):
                raise ValueError("Incomplete event fixture identity")
            if r["fixture"].startswith("statsbomb:") or r["home"]==r["away"] or r.get("complete_regulation") is not True:
                raise ValueError("Supply an independently identified complete regulation sequence")
            previous=-1
            previous_period=0
            totals={"home":0,"away":0}
            seen=set()
            for minute,period,index,kind,side,eid in r["events"]:
                if type(minute)!=int or not 0<=minute<=r["end"] or period not in (1,2) or period<previous_period or type(index)!=int or index<=previous or not eid or eid in seen:
                    raise ValueError("Invalid event order or identity")
                if side not in totals or kind not in ("goal","dismissal","corner"):
                    raise ValueError("Unsupported event side or kind")
                seen.add(eid)
                previous,previous_period=index,period
                totals[side]+=kind=="goal"
            if [r["hg"],r["ag"]]!=list(totals.values()):
                raise ValueError("Event goals disagree with regulation result")
            for key in ("fouls","yellow"):
                if r.get(key) is not None:number(r[key],0,300)
        if r["kind"]=="system":
            if not isinstance(r.get("legs"),list) or type(r.get("system"))!=int or not 1<=r["system"]<=len(r["legs"])<=12:
                raise ValueError("Invalid historical system size")
            from .market_analysis import price
            for leg in r["legs"]:
                if not leg.get("fixture") or utc(leg["observed"])>=utc(leg["kickoff"]) or leg["outcome"] not in ("win","loss","refund"):
                    raise ValueError("Document every system leg, Outcome and pre-match price")
                price(leg["decimal"],"decimal")
        if r["kind"]=="ledger":
            key=(r["basis"],r["strategy"],r.get("entry_id",r["fixture"]))
            if key in ledger_ids and ledger_ids[key]!=r:
                raise ValueError("Conflicting virtual ledger entry")
            ledger_ids[key]=r
            from .market_analysis import price
            if r["basis"] not in ("historical","simulated") or r["outcome"] not in ("win","loss","refund"):
                raise ValueError("Invalid virtual ledger settlement")
            if not utc(r["estimated"])<utc(r["kickoff"])<=utc(r["settled"]):
                raise ValueError("Invalid virtual ledger chronology")
            number(r["p"],0,1)
            number(r["units"],0)
            number(r.get("fee",0),0)
            price(r["decimal"],"decimal")
        if r["kind"]=="news":
            utc(r["announced"])
            if not r.get("fixture"):
                raise ValueError("News requires a fixture identity")
        if r["kind"] in ("manager","rule"):
            date.fromisoformat(r["effective"])
            if not r.get("league") or not r.get("team" if r["kind"]=="manager" else "rule"):
                raise ValueError("Missing competition, team or rule")
        if r["kind"]=="environment":
            if utc(r["observed"])>=utc(r["kickoff"]) or not r.get("fixture"):
                raise ValueError("Environmental observations must precede kickoff")
    return quotes(records)


def execute(sid,matches,tournament,records=(),params=None,details=False):
    if sid not in STRATEGIES:
        raise ValueError("Unknown strategy identifier")
    params=dict(params or {})
    records=list({json.dumps(r,sort_keys=True):r for r in records}.values())
    qs=validate_records(records)
    extra=[r|{"id":r["fixture"],"sources":[]} for r in records if r["kind"]=="match_events"]
    if len({r["id"] for r in extra})!=len(extra):
        raise ValueError("Conflicting event histories for the same fixture")
    tournament=list(tournament)+extra
    fixture_dates={fixture_key(r):r[0] for r in matches}
    fixture_dates.update({g.get("fixture","statsbomb:"+g["id"]):g["date"] for g in tournament})
    for q in qs:
        if q["fixture"] in fixture_dates and abs((utc(q["kickoff"]).date()-date.fromisoformat(fixture_dates[q["fixture"]])).days)>1:
            raise ValueError("Archived kickoff disagrees with documented fixture date")
    definition=STRATEGIES[sid]
    findings={}
    observations=[]
    gaps=[]
    basis="historical"
    verdict="INCONCLUSIVE"
    if sid=="S01":
        prices={}
        for fid,bookset in latest(qs,"total",1.5).items():
            q=max(bookset.values(),key=lambda v:(v["observed"],v["provider"],v["source"]))
            prices[fid]=dict(decimal=q["decimal"]["over"],observed=q["observed"],reference=q["reference"],provider=q["provider"])
        findings,observations=study(matches,prices,params,details)
        n=len(matches)
        verdict=findings["classification"]
        if not findings["price_coverage"]:
            gaps.append("No eligible pre-match Over 1.5 prices. Filter D is unknown.")
    elif sid in SYNTHETIC:
        findings=math_study(sid,params)
        basis="operator scenario" if params else "synthetic example"
        n=0
        verdict="SUPPORTED WITHIN TESTED SCOPE" if sid in ("S13","S14") else "INCONCLUSIVE"
        if sid=="S02":
            historical=[]
            by_league=defaultdict(list)
            for g in matches:
                by_league[g[1]].append(g)
            market=latest(qs,"total",2.5)
            for lg,games in sorted(by_league.items()):
                prior=[g for g in games if g[0]<TEST_START]
                test=[g for g in games if g[0]>=TEST_START]
                if not prior or not test:
                    continue
                p=(1+sum(g[5]+g[6]>2 for g in prior))/(2+len(prior))
                paired=[p*q["decimal"]["over"]-1 for g in test for q in market.get(fixture_key(g),{}).values()]
                historical.append(dict(league=lg,training_n=len(prior),heldout_n=len(test),estimate=p,
                    observed=mean(g[5]+g[6]>2 for g in test),fair_decimal=1/p,paired_quotes=len(paired),mean_theoretical_ev=mean(paired)))
            findings["historical_over_2_5"]=historical
            n=sum(r["heldout_n"] for r in historical)
            basis="synthetic price example and held-out historical probability estimates" if not params else "operator scenario and held-out historical probability estimates"
        if sid=="S16":
            findings["historical_systems"]=[]
            for r in records:
                if r["kind"]!="system":
                    continue
                legs=r["legs"]
                k=r["system"]
                if type(k)!=int or not 1<=k<=len(legs)<=12:
                    raise ValueError("Invalid historical system")
                import itertools
                from .market_analysis import price
                payouts=[]
                for leg in legs:
                    if utc(leg["observed"])>=utc(leg["kickoff"]) or leg["outcome"] not in ("win","loss","refund"):
                        raise ValueError("Invalid system leg chronology or settlement")
                    d=float(price(leg["decimal"],"decimal"))
                    payouts.append({"win":d,"loss":0,"refund":1}[leg["outcome"]])
                combinations=list(itertools.combinations(payouts,k))
                findings["historical_systems"].append(dict(reference=r["reference"],legs=legs,system=k,
                    combinations=len(combinations),unit_net=mean(math.prod(v) for v in combinations)-1))
    elif sid in ("S03","S04","S17","S18"):
        findings=series_study(qs,sid,records)
        if sid=="S04":
            by_fixture={fixture_key(g):(g[5],g[6]) for g in matches}
            by_fixture.update({g.get("fixture","statsbomb:"+g["id"]):(g["hg"],g["ag"]) for g in tournament})
            paired=[]
            for comparison in findings["comparisons"]:
                q=comparison["closing"]
                goals=by_fixture.get(q["fixture"])
                if goals is None or q["settlement"]!="regulation":
                    continue
                h,a=goals
                if q["market"]=="1X2":
                    winner="home" if h>a else "away" if a>h else "draw"
                elif q["market"]=="BTTS":
                    winner="yes" if min(h,a)>0 else "no"
                elif h+a!=q["line"]:
                    winner="over" if h+a>q["line"] else "under"
                else:
                    continue
                comparison["outcome"]=int(winner==comparison["selection"])
                paired.append(comparison)
            findings["positive_clv_win_rate"]=mean(c["outcome"] for c in paired if c["price_clv"]>0)
            findings["other_clv_win_rate"]=mean(c["outcome"] for c in paired if c["price_clv"]<=0)
        n=findings["n"]
    elif sid=="S05":
        findings=form_models(matches)
        market=latest(qs,"1X2")
        by_book=defaultdict(list)
        for g in matches:
            if partition(g[0])=="test":
                for key,q in market.get(fixture_key(g),{}).items():
                    by_book[key].append((q["normalized"]["home"],g[5]>g[6]))
        findings["archived_market"]=[dict(provider=k[0],source=k[1],**scores(v)) for k,v in by_book.items()]
        n=findings["strength"]["test"]["n"]
        gaps+=["League xG is unavailable. Historical price coverage is reported by provider."]
    elif sid in ("S06","S11"):
        findings=documented_changes(sid,matches,records,number(params.get("window_days",120),1,730))
        n=findings["n"]
    elif sid in ("S08","S09"):
        findings=goal_market(matches,qs,sid=="S09")
        n=len(matches)
        if not findings["calibration"]:
            gaps.append("Score frequencies measured. Market calibration requires equivalent prices.")
            verdict="INSUFFICIENT DATA"
    elif sid=="S12":
        findings=congestion(matches,records)
        n=findings["n"]
        if not findings["weather_matches"]:
            gaps.append("No matching documented pre-match weather observations or travel distances.")
    elif sid in ("S07","S10","S19","S20","S21"):
        findings=specialist(sid,tournament,qs,params)
        n=findings["n"]
        if sid=="S19" and not findings["market_states"]:
            gaps.append("No timestamped in-play market snapshots for these tournament fixtures.")
    elif sid=="S22":
        findings=margins(qs,number(params.get("minute",75),31,90))
        n=findings["n"]
    elif sid=="S24":
        entries=[r for r in records if r["kind"]=="ledger"]
        findings={"ledgers":ledger(entries or risk_example())}
        basis="virtual ledger" if entries else "synthetic example"
        n=sum(r["n"] for r in findings["ledgers"])
    else:
        summaries=[]
        for k in STRATEGIES:
            if k==sid:
                continue
            child,_=execute(k,matches,[g for g in tournament if "fixture" not in g],records,params.get(k,{}))
            summaries.append({field:child[field] for field in ("mission","title","classification","basis","sample_size","missing","uncertainty")})
        findings=dict(instruments=summaries,by_classification=dict(Counter(c["classification"] for c in summaries)),
                      frozen_1x2=benchmark(matches),contradictions=[c["mission"] for c in summaries if c["classification"]==CLASSIFICATIONS[1]])
        n=len(matches)+len(tournament)
    if not n and basis=="historical":
        verdict="INSUFFICIENT DATA"
        gaps.append("No eligible comparisons with the required inputs: "+definition["required"])
    used={r[7] for r in matches} if sid in ("S01","S02","S05","S06","S08","S09","S11","S12","S25") else set()
    if sid in ("S07","S10","S19","S20","S21","S25"):
        used.update(i for g in tournament for i in g["sources"])
    for r in records:
        if sid=="S25" or r["kind"]=={"S06":"manager","S11":"rule"}.get(sid):
            used.update(r.get("source_ids",[]))
    uncertainty={"S01":"Wilson 95% and league-season block bootstrap; repeated clubs can span blocks.",
                 "S05":"Held-out Brier, log loss and calibration bins; differences are descriptive.",
                 "S08":"Wilson 95% for the observed frequency.","S09":"Wilson 95% for the observed frequency.",
                 "S24":"500 seeded resamples within each strategy and evidence class."}.get(sid,
                 "Conditional on specified inputs." if sid in SYNTHETIC else "Descriptive sample; independent replication is pending.")
    return dict(mission=sid,title=definition["title"],version=1,hypothesis=definition["hypothesis"],method=definition["method"],
                classification=verdict,basis=basis,sample_size=n,parameters=params,findings=findings,missing=gaps,
                uncertainty=uncertainty,limitations=[definition["limitation"]],research_sources=definition["sources"],
                source_ids=sorted(used),operator_references=sorted({r["reference"] for r in records if r["kind"] in {"S01":["quote"],"S02":["quote"],"S03":["quote"],"S04":["quote"],"S05":["quote"],"S06":["manager"],"S07":["quote"],"S08":["quote"],"S09":["quote"],"S11":["rule"],"S12":["environment"],"S16":["system"],"S17":["quote"],"S18":["quote","news"],"S19":["quote"],"S20":["quote"],"S21":["quote"],"S22":["quote"],"S24":["ledger"]}.get(sid,[]) or sid=="S25" or r["kind"]=="match_events" and sid in ("S07","S10","S19","S20","S21")}),
                replication="Chronological validation and held-out periods reported where applicable. External replication pending."),observations

