"""Documented football states, matched controls and interval comparisons."""
import math
import statistics
from collections import Counter, defaultdict
from datetime import date, timedelta

from .strategy_goals import fixture_key, partition, proportion, scores
from .strategy_markets import number, utc


def mean(values):
    values=list(values)
    return statistics.mean(values) if values else None


def latest(qs, market, line=None):
    by_fixture=defaultdict(dict)
    for q in qs:
        if (q["phase"]=="prematch" and q["market"]==market and q.get("line")==line
                and q["settlement"]=="regulation" and q.get("status","open")=="open"):
            by_fixture[q["fixture"]][q["provider"],q["source"]]=q
    return by_fixture


def goal_market(matches,qs,btts):
    snapshots=latest(qs,"BTTS" if btts else "total",None if btts else 2.5)
    by_scope=defaultdict(list)
    market=defaultdict(list)
    hist=Counter()
    for row in matches:
        _,lg,ss,h,a,hg,ag,_=row
        hit=min(hg,ag)>0 if btts else hg+ag>=3
        by_scope[lg,ss].append(hit)
        hist[hg+ag]+=1
        for (book,source),q in snapshots.get(fixture_key(row),{}).items():
            market[lg,ss,book,source].append((q["normalized"]["yes" if btts else "over"],hit))
    n=len(matches)
    hs=[r[5] for r in matches]
    aws=[r[6] for r in matches]
    out=dict(n=n,positive=proportion(sum(map(sum,by_scope.values())),n),negative=n-sum(map(sum,by_scope.values())),
             by_league_season=[dict(league=l,season=s,**proportion(sum(v),len(v))) for (l,s),v in sorted(by_scope.items())],
             goal_distribution=dict(sorted(hist.items())),calibration=[dict(league=k[0],season=k[1],provider=k[2],source=k[3],**scores(v)) for k,v in market.items()])
    if btts:
        out.update(home_scored=sum(g>0 for g in hs),away_scored=sum(g>0 for g in aws),
                   home_clean_sheets=aws.count(0),away_clean_sheets=hs.count(0),
                   goal_correlation=statistics.correlation(hs,aws) if len(set(hs))>1 and len(set(aws))>1 else None)
    return out


def state(game,minute,before_index=None):
    # Period plus event order handles first-half stoppage time overlapping second-half clock minutes.
    def prior(ev):
        if before_index is not None:
            return ev[2]<before_index
        return ev[1]==1 and minute>=45 or ev[0]<minute
    return [sum(ev[3]=="goal" and ev[4]==s and prior(ev) for ev in game["events"]) for s in ("home","away")]


def specialist(sid,games,qs,p):
    minute=p.get("minute",75 if sid=="S22" else 60)
    if type(minute)!=int or not 1<=minute<=90:
        raise ValueError("Use a regulation minute between 1 and 90")
    refs=defaultdict(list)
    results=[]
    controls=[g for g in games if not any(e[3]=="dismissal" for e in g["events"])]
    favorites=latest(qs,"1X2")
    strength={}
    team_stats=defaultdict(lambda:[0,0,0])
    from itertools import groupby
    for day,batch in groupby(sorted(games,key=lambda v:v["date"]),key=lambda v:v["date"]):
        group=list(batch)
        for g in group:
            h,a=[team_stats[g[k]] for k in ("home","away")]
            if min(h[2],a[2])>=2:
                rank=lambda t:(t[0]/t[2],t[1]/t[2])
                if rank(h)!=rank(a):
                    strength[g["id"]]="home" if rank(h)>rank(a) else "away"
        for g in group:
            for k,gf,ga in (("home",g["hg"],g["ag"]),("away",g["ag"],g["hg"])):
                s=team_stats[g[k]]
                s[0]+=3 if gf>ga else int(gf==ga)
                s[1]+=gf-ga
                s[2]+=1
    proxies=[]
    for g in games:
        fid=g.get("fixture","statsbomb:"+g["id"])
        if sid in ("S07","S21") and g["id"] in strength:
            side=strength[g["id"]]
            i=int(side=="away")
            sc=state(g,minute)
            if sid=="S21" or "Group" not in g["stage"]:
                proxies.append(dict(fixture=fid,side=side,stage=g["stage"],trailing=sc[i]<sc[1-i],
                    corners=sum(e[3]=="corner" and e[4]==side and e[0]>=minute and (minute<45 or e[1]==2) for e in g["events"]),
                    won=(g["hg"]>g["ag"] if i==0 else g["ag"]>g["hg"])))
        if sid=="S10":
            if g.get("referee") and g.get("yellow") is not None and g.get("fouls") is not None:
                refs[g["referee"]].append(g)
        elif sid in ("S07","S21"):
            for (provider,source),q in favorites.get(fid,{}).items():
                probs=q["normalized"]
                leaders=[k for k,v in probs.items() if v==max(probs.values())]
                if len(leaders)!=1 or leaders[0]=="draw":
                    continue
                side=leaders[0]
                i=int(side=="away")
                if sid=="S07" and "Group" not in g["stage"]:
                    result="draw" if g["hg"]==g["ag"] else "home" if g["hg"]>g["ag"] else "away"
                    results.append(dict(fixture=fid,provider=provider,source=source,stage=g["stage"],p=probs[side],won=result==side))
                elif sid=="S21":
                    score=state(g,minute)
                    results.append(dict(fixture=fid,provider=provider,source=source,trailing=score[i]<score[1-i],
                        corners=sum(e[3]=="corner" and e[4]==side and e[0]>=minute and (minute<45 or e[1]==2) for e in g["events"])))
        elif sid=="S19":
            score=state(g,minute)
            results.append(dict(fixture=fid,minute=minute,score=score,remaining_observed_minutes=max(0,g["end"]-minute),
                          subsequent_goals=g["hg"]+g["ag"]-sum(score)))
        elif sid=="S20":
            for m,period,index,kind,side,event in g["events"]:
                if kind!="dismissal":
                    continue
                i=int(side=="away")
                before=state(g,m,index)
                diff=before[i]-before[1-i]
                net=([g["hg"],g["ag"]][i]-[g["hg"],g["ag"]][1-i])-diff
                comparable=[]
                for c in controls:
                    if c["id"]==g["id"] or c["end"]<m:
                        continue
                    # Within the same period and minute; observations in the dismissal minute are coarsened.
                    at=[sum(e[3]=="goal" and e[4]==s and (e[1]<period or e[1]==period and e[0]<m) for e in c["events"]) for s in ("home","away")]
                    if at[i]-at[1-i]==diff:
                        comparable.append(dict(id=c["id"],net=([c["hg"],c["ag"]][i]-[c["hg"],c["ag"]][1-i])-diff))
                results.append(dict(fixture=fid,event=event,minute=m,score_at_dismissal=before,side=side,subsequent_net=net,
                                    controls=comparable,control_mean=mean(c["net"] for c in comparable)))
    if sid=="S10":
        minimum=p.get("min_games",2)
        if type(minimum)!=int or minimum<1:
            raise ValueError("Minimum referee sample must be positive")
        for name,v in sorted(refs.items()):
            if len(v)>=minimum:
                red=sum(e[3]=="dismissal" for g in v for e in g["events"])
                yellow=sum(g["yellow"] for g in v)
                fouls=sum(g["fouls"] for g in v)
                results.append(dict(referee=name,games=[g["id"] for g in v],n=len(v),dismissals=red,yellow=yellow,fouls=fouls,
                                    cards_per_game=(red+yellow)/len(v),cards_per_foul=(red+yellow)/fouls if fouls else None))
    out=dict(n=len(results),tournament_fixtures=len(games),records=results,
             evidence_ids=sorted({i for g in games for i in g["sources"]}))
    if sid in ("S07","S21"):
        out["strength_proxy"]={"method":"Earlier tournament points per game, goal difference per game tiebreak, minimum two prior games per side. Market favorites require observed prices.",
            "n":len(proxies),"regulation_wins":sum(x["won"] for x in proxies),"records":proxies,
            "mean_corners_trailing":mean(x["corners"] for x in proxies if x["trailing"]),
            "mean_corners_other":mean(x["corners"] for x in proxies if not x["trailing"])}
    if sid=="S07":
        out["calibration"]=scores([(r["p"],r["won"]) for r in results])
    if sid=="S19":
        out["mean_subsequent_goals"]=mean(r["subsequent_goals"] for r in results)
        out["market_states"]=[q for q in qs if q["phase"]=="inplay" and q["fixture"] in {g.get("fixture","statsbomb:"+g["id"]) for g in games}]
    if sid=="S21":
        out["corner_means"]={str(k):mean(r["corners"] for r in results if r["trailing"]==k) for k in (True,False)}
    return out


def margins(qs,minute):
    groups=defaultdict(lambda:defaultdict(list))
    for q in qs:
        if q["phase"]=="inplay" and q.get("status","open")=="open":
            m=number(q["minute"],0,150)
            segment="early" if m<30 else "middle" if m<minute else "late"
            key=tuple(q["identity"])+(q["provider"],q["source"])
            groups[key][segment].append(q)
    out=[]
    for key,b in groups.items():
        if b["early"] and b["late"]:
            av={s:mean(q["overround"] for q in rows) for s,rows in b.items()}
            out.append(dict(identity=key,average=av,late_minus_early=av["late"]-av["early"],snapshots=b))
    return dict(n=len(out),comparisons=out,suspended=sum(q.get("status")=="suspended" for q in qs))


def documented_changes(sid,matches,records,window):
    result=[]
    for r in records:
        if r["kind"]!=("manager" if sid=="S06" else "rule"):
            continue
        start=date.fromisoformat(r["effective"])
        league=[g for g in matches if g[1]==r["league"]]
        if sid=="S11":
            def series(sign):
                return [g[5]+g[6] for g in league if 0<=sign*(date.fromisoformat(g[0])-start).days-(sign==-1)<window]
            pre,post=series(-1),series(1)
            if pre and post:
                result.append(dict(evidence=r,before=proportion(sum(v>=2 for v in pre),len(pre)),after=proportion(sum(v>=2 for v in post),len(post)),
                                   goals_before=mean(pre),goals_after=mean(post),change=mean(post)-mean(pre)))
        else:
            by_team=defaultdict(lambda:[[],[]])
            # Pregame opponent strength uses earlier dates only, including at the matching boundary.
            opponent={}
            points=defaultdict(lambda:[3,2])
            from itertools import groupby
            for _,batch in groupby(sorted(league),key=lambda g:g[0]):
                batch=list(batch)
                for g in batch:
                    for team,other in ((g[3],g[4]),(g[4],g[3])):
                        opponent[fixture_key(g),team]=points[other][0]/points[other][1]
                for g in batch:
                    for team,gf,ga in ((g[3],g[5],g[6]),(g[4],g[6],g[5])):
                        points[team][0]+=3 if gf>ga else int(gf==ga)
                        points[team][1]+=1
            for g in league:
                days=(date.fromisoformat(g[0])-start).days
                if -window<=days<window and days!=0:
                    for team,gf,ga in ((g[3],g[5],g[6]),(g[4],g[6],g[5])):
                        by_team[team][int(days>0)].append((3 if gf>ga else int(gf==ga),gf-ga,opponent[fixture_key(g),team],int(g[3]==team)))
            target=r["team"]
            eligible={t:v for t,v in by_team.items() if min(map(len,v))>=3}
            if target not in eligible or len(eligible)<2:
                continue
            def avg(t,period,metric):
                return mean(x[metric] for x in eligible[t][period])
            control=min((t for t in eligible if t!=target),key=lambda t:(abs(avg(t,0,0)-avg(target,0,0))+abs(avg(t,0,1)-avg(target,0,1))+abs(avg(t,0,2)-avg(target,0,2))+abs(avg(t,0,3)-avg(target,0,3)),t))
            delta=lambda t:avg(t,1,0)-avg(t,0,0)
            result.append(dict(evidence=r,control=control,prior_ppg=avg(target,0,0),after_ppg=avg(target,1,0),
                               before_matches=len(eligible[target][0]),after_matches=len(eligible[target][1]),prior_opponent_ppg=avg(target,0,2),after_opponent_ppg=avg(target,1,2),control_change=delta(control),difference_in_differences=delta(target)-delta(control)))
    return dict(n=len(result),comparisons=result)

