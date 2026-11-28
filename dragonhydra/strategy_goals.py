"""Date-batched league features and frozen chronological evaluation boundaries."""
import math
import random
import statistics
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby

from .mission_stats import wilson

TRAIN_END = "2023-07-01"
TEST_START = "2024-07-01"
DEFAULT = dict(min_season=3, season_average=1.0, min_h2h=5, h2h_window=10,
               h2h_frequency=.8, recent_required=4)


def partition(day):
    return "train" if day < TRAIN_END else "validation" if day < TEST_START else "test"


def proportion(k,n):
    return dict(n=n,successes=k,frequency=k/n if n else None,wilson95=list(wilson(k,n)) if n else None)


def fixture_key(row):
    # A tuple encoded as JSON is unambiguous even with punctuation in a club's name.
    import json
    return json.dumps([row[0],row[1],row[3],row[4]],ensure_ascii=False,separators=(",",":"))


def features(matches):
    teams, seasons, pairs = defaultdict(list), defaultdict(lambda:[0,0]), defaultdict(list)
    goal_counts = defaultdict(lambda:[0,0])
    by_day=sorted(matches,key=lambda r:(r[0],r[1],r[3],r[4]))
    for day, group in groupby(by_day,key=lambda r:r[0]):
        batch=list(group)
        for row in batch:
            _, league, season, home, away, hg, ag, source = row
            team_keys=[(league,home),(league,away)]
            past=[teams[t][-5:] for t in team_keys]
            sn=[seasons[season,t].copy() for t in team_keys]
            meetings=pairs[league,tuple(sorted((home,away)))]
            prior=goal_counts[league]
            yield dict(fixture=fixture_key(row),league=league,season=season,cutoff=day,home=home,away=away,
                       result=[hg,ag],source=source,season_counts=[s[1] for s in sn],
                       averages=[s[0]/s[1] if s[1] else None for s in sn],recent=past,
                       recent_scored=[sum(r["gf"]>0 for r in side) for side in past],
                       meetings=list(meetings),prior_goals_probability=(prior[0]+1)/(prior[1]+2))
        for row in batch:
            _,league,season,home,away,hg,ag,source=row
            fid=fixture_key(row)
            for team,gf,ga in ((home,hg,ag),(away,ag,hg)):
                t=(league,team)
                teams[t].append(dict(fixture=fid,date=day,gf=gf,ga=ga,source=source))
                stats=seasons[season,t]
                stats[0]+=gf
                stats[1]+=1
            pairs[league,tuple(sorted((home,away)))].append(dict(fixture=fid,date=day,over=hg+ag>=2,source=source))
            stats=goal_counts[league]
            stats[0]+=hg+ag>=2
            stats[1]+=1


def validate_params(params):
    if set(params)-set(DEFAULT):
        raise ValueError("Unknown S01 parameter")
    p=DEFAULT|params
    for key,low,high in [("min_season",1,100),("min_h2h",2,100),("h2h_window",2,100),("recent_required",1,5)]:
        if type(p[key])!=int or not low<=p[key]<=high:
            raise ValueError(f"Invalid {key}")
    if p["h2h_window"]<p["min_h2h"] or not 0<=p["h2h_frequency"]<=1 or not 0<=p["season_average"]<=20:
        raise ValueError("Invalid threshold or meeting window")
    return p


def grade(known,condition):
    return ("PASS" if condition else "FAIL") if known else "UNKNOWN"


def filters(row,p):
    meetings=row["meetings"][-p["h2h_window"]:]
    rate=sum(r["over"] for r in meetings)/len(meetings) if meetings else None
    a=grade(min(row["season_counts"])>=p["min_season"],all(v is not None and v>=p["season_average"] for v in row["averages"]))
    b=grade(len(meetings)>=p["min_h2h"],rate is not None and rate>=p["h2h_frequency"])
    c=grade(all(len(s)==5 for s in row["recent"]),min(row["recent_scored"])>=p["recent_required"])
    abc="FAIL" if "FAIL" in (a,b,c) else "UNKNOWN" if "UNKNOWN" in (a,b,c) else "PASS"
    return abc,dict(A=a,B=b,C=c),rate,len(meetings)


def summarize(rows):
    n=len(rows)
    selected=[r for r in rows if r["abc"]=="PASS"]
    passed=len(selected)
    baseline=proportion(sum(r["over"] for r in rows),n)
    outcome=proportion(sum(r["over"] for r in selected),passed)
    return dict(examined=n,qualifying=outcome,baseline=baseline,
                excluded=sum(r["abc"]=="FAIL" for r in rows),unknown=sum(r["abc"]=="UNKNOWN" for r in rows),
                any_unknown=sum("UNKNOWN" in r["filters"].values() for r in rows),
                difference=outcome["frequency"]-baseline["frequency"] if passed else None)


def cluster_interval(rows):
    # Resample whole league-seasons. Correlation between seasons of the same club remains.
    blocks=defaultdict(lambda:[0,0,0,0])
    for row in rows:
        b=blocks[row["league"],row["season"]]
        b[0]+=row["over"]
        b[1]+=1
        if row["abc"]=="PASS":
            b[2]+=row["over"]
            b[3]+=1
    groups=list(blocks.values())
    rng=random.Random(1301)
    rates, diffs=[],[]
    if len(groups)>1:
        for _ in range(2000):
            k,n,h,m=map(sum,zip(*rng.choices(groups,k=len(groups))))
            if m:
                rates.append(h/m)
                diffs.append(h/m-k/n)
    def interval(vals):
        if not vals:
            return None
        vals.sort()
        return [vals[int(.025*(len(vals)-1))],vals[int(.975*(len(vals)-1))]]
    return dict(blocks=len(groups),replicates=len(rates),frequency95=interval(rates),difference95=interval(diffs))


def study(matches,prices,params,keep=False):
    p=validate_params(params)
    rows,observations=[],[]
    variants=[("min_h2h",3),("min_h2h",7),("h2h_frequency",.7),("season_average",1.25),("recent_required",5)]
    grid=defaultdict(list)
    price_counts=Counter()
    qualifying_returns=[]
    for feat in features(matches):
        abc,marks,freq,n=filters(feat,p)
        phase=partition(feat["cutoff"])
        hit=sum(feat["result"])>=2
        base=dict(league=feat["league"],season=feat["season"],abc=abc,over=hit,phase=phase,filters=marks.copy())
        rows.append(base)
        if phase=="validation":
            for key,value in variants:
                q=p|{key:value}
                if q["min_h2h"]<=q["h2h_window"]:
                    grid[f"{key}={value}"].append(base|{"abc":filters(feat,q)[0]})
        price=prices.get(feat["fixture"])
        estimate=feat["prior_goals_probability"]
        marks["D"]=grade(price is not None, price is not None and estimate*price["decimal"]>1)
        price_counts[marks["D"]]+=1
        if abc=="PASS" and marks["D"]=="PASS":
            qualifying_returns.append(price["decimal"]*hit-1)
        if keep:
            observations.append(feat|dict(meetings=feat["meetings"][-p["h2h_window"]:],h2h_n=n,h2h_frequency=freq,
                                          filters=marks,abc=abc,price=price,period=phase,
                                          missing=[k for k,v in marks.items() if v=="UNKNOWN"]))
    def split(label):
        grouped=defaultdict(list)
        for row in rows:
            grouped[row[label]].append(row)
        return {k:summarize(v) for k,v in sorted(grouped.items())}
    test=[r for r in rows if r["phase"]=="test"]
    final=summarize(test)
    ci=final["qualifying"]["wilson95"]
    cluster=cluster_interval(test)
    verdict="INSUFFICIENT DATA" if not ci else "INCONCLUSIVE"
    if ci and cluster["blocks"]>=4 and cluster["frequency95"] and (max(ci[1],cluster["frequency95"][1])<.87 or min(ci[0],cluster["frequency95"][0])>.87):
        verdict="CONTRADICTED WITHIN TESTED SCOPE"
    report=dict(parameters=p,classification=verdict,overall=summarize(rows),by_league=split("league"),
                by_season=split("season"),periods=split("phase"),holdout_cluster=cluster,
                validation_sensitivity={k:summarize(v) for k,v in grid.items()},
                price_coverage=sum(fixture_key(r) in prices for r in matches),filter_d_counts=dict(price_counts),
                qualifying_with_positive_ev=len(qualifying_returns),virtual_unit_net=sum(qualifying_returns) if qualifying_returns else None,
                claim=.87,claim_scope="Exact 0.87 benchmark. Interval overlap is inconclusive.",
                cutoff="Earlier calendar dates only. Same-day fixtures are evaluated together.")
    return report,observations


def scores(predictions):
    if not predictions:
        return dict(n=0)
    bins=defaultdict(list)
    losses=[]
    brier=[]
    for p,y in predictions:
        p=max(1e-12,min(1-1e-12,p))
        losses.append(-math.log(p if y else 1-p))
        brier.append((p-y)**2)
        bins[min(9,int(10*p))].append((p,y))
    return dict(n=len(brier),brier=statistics.mean(brier),log_loss=statistics.mean(losses),
                calibration=[dict(bin=b,n=len(v),estimate=statistics.mean(p for p,y in v),observed=statistics.mean(y for p,y in v)) for b,v in sorted(bins.items())])


def form_models(matches):
    """Walk-forward logistic home-win forecasts using Elo, home advantage and long- and short-window goal differential."""
    elo=defaultdict(lambda:1500.)
    history=defaultdict(list)
    counts=defaultdict(lambda:[1,2])
    cases=[]
    for day,group in groupby(sorted(matches),key=lambda r:r[0]):
        group=list(group)
        for _,league,season,h,a,hg,ag,source in group:
            home,away=(league,h),(league,a)
            baseline=counts[league][0]/counts[league][1]
            def mean(key,n):
                values=history[key][-n:]
                return sum(values)/(len(values)+3)
            cases.append((partition(day),hg>ag,baseline,[(elo[home]-elo[away])/400,
                mean(home,38)-mean(away,38),mean(home,5)-mean(away,5)],league))
        deltas=Counter()
        for _,league,season,h,a,hg,ag,source in group:
            home,away=(league,h),(league,a)
            delta=20*((1 if hg>ag else .5 if hg==ag else 0)-1/(1+10**((elo[away]-elo[home])/400)))
            deltas[home]+=delta
            deltas[away]-=delta
            history[home].append(hg-ag)
            history[away].append(ag-hg)
            counts[league][0]+=hg>ag
            counts[league][1]+=1
        for k,d in deltas.items():
            elo[k]+=d
    out={}
    for label,num in [("strength",2),("strength_plus_last_five",3)]:
        weights=[0.]*(num+1)
        def prob(x):
            logit=sum(a*b for a,b in zip(weights,[1]+x[:num]))
            return 1/(1+math.exp(-max(-30,min(30,logit))))
        # Fixed epochs, steps and feature definitions. Only training labels enter fitting.
        for epoch in range(5):
            for phase,y,baseline,x,lg in cases:
                if phase!="train":
                    continue
                err=y-prob(x)
                for i,value in enumerate([1]+x[:num]):
                    weights[i]+=.004/(epoch+1)*err*value
        out[label]={phase:scores([(prob(x),y) for split,y,baseline,x,lg in cases if split==phase]) for phase in ("train","validation","test")}
    out["league_frequency"]={phase:scores([(baseline,y) for split,y,baseline,x,lg in cases if split==phase]) for phase in ("train","validation","test")}
    return out

