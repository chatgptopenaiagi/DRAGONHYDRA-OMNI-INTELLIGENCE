"""Market identity, pre-match chronology, simulation and virtual accounting."""
import itertools
import math
import random
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from .market_analysis import calculate_market, price
from .strategy_goals import scores

OUTCOMES={"1X2":{"home","draw","away"},"total":{"over","under"},"BTTS":{"yes","no"}}
SYNTHETIC={"S02":{"odds":[2.1,1.8],"format":"decimal","p":.51,"interval":[.47,.55]},
           "S13":{"side":"home","decimal":2,"probabilities":[.45,.27,.28]},
           "S14":{"side":"away","decimal":1.65,"probabilities":[.45,.27,.28]},
           "S15":{"stake":1,"decimal":3.0,"remaining_p":.40,"offer":1.08,"commission":.02,"fee":.01},
           "S16":{"odds":[1.8,2.1,1.6],"probabilities":[.57,.49,.64],"independent":True,"system":2},
           "S23":{"nominal":50,"eligible":True,"expired":False,"turnover":3,"expected_cost_per_unit":.04,
                  "completion_probability":.65,"max_benefit":40,"withdrawal_fee":1,
                  "terms":"Synthetic credit convertible after turnover. One eligible participant."}}


def number(x,lo=-1e100,hi=1e100):
    if isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x) or not lo<=x<=hi:
        raise ValueError(f"Expected a finite number from {lo} to {hi}")
    return x


def prob(x):
    return number(x,0,1)


def utc(s):
    if not isinstance(s,str) or "T" not in s:
        raise ValueError("A timestamp with date, time and UTC offset is required")
    t=datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.utcoffset() is None:
        raise ValueError("Missing timezone")
    return t.astimezone(timezone.utc)


def quotes(records):
    normalized={}
    for r in records:
        if r["kind"]!="quote":
            continue
        market=r["market"]
        status=r.get("status","open")
        if status not in ("open","suspended","delayed","unavailable"):
            raise ValueError("Unknown market status")
        if market not in OUTCOMES or (status=="open" or r.get("prices")) and set(r.get("prices",{}))!=OUTCOMES[market]:
            raise ValueError("Supply an exhaustive 1X2, total, or BTTS snapshot")
        if not all(isinstance(r.get(k),str) and r[k].strip() for k in ("fixture","provider","source","settlement","reference")):
            raise ValueError("Missing quote identity or provenance")
        line=number(r["line"],0,50) if market=="total" else None
        if market!="total" and r.get("line") is not None:
            raise ValueError("Unexpected market line")
        t,kick,coll=map(utc,(r["observed"],r["kickoff"],r["collected"]))
        if coll<t or r["phase"] not in ("prematch","inplay") or r["phase"]=="prematch" and t>=kick or r["phase"]=="inplay" and t<kick:
            raise ValueError("Quote clocks disagree with phase")
        identity=(r["fixture"],r["settlement"],market,line,kick.isoformat(),r["phase"])
        prices={k:float(price(v,r.get("format","decimal"))) for k,v in r.get("prices",{}).items()}
        mass=sum(1/v for v in prices.values())
        row=r|dict(identity=identity,observed=t.isoformat(),collected=coll.isoformat(),decimal=prices,
                   overround=mass-1,normalized={k:1/v/mass for k,v in prices.items()})
        key=identity,r["provider"],r["source"],row["observed"]
        if key in normalized and normalized[key]!=row:
            raise ValueError("Conflicting market snapshots")
        normalized[key]=row
    return sorted(normalized.values(),key=lambda r:r["observed"])


def series_study(qs,sid,records):
    groups=defaultdict(list)
    for q in qs:
        if q["phase"]=="prematch" and q.get("status","open")=="open":
            key=tuple(q["identity"])
            key+=(q["observed"],) if sid=="S03" else (q["provider"],q["source"])
            groups[key].append(q)
    result=[]
    for key,group in groups.items():
        if sid=="S03":
            if len({q["provider"] for q in group})<2:
                continue
            result.append(dict(identity=key,providers=sorted({q["provider"] for q in group}),
                               sources=sorted({q["source"] for q in group}),observations=group,
                               best={k:max(q["decimal"][k] for q in group) for k in group[0]["decimal"]}))
            continue
        first,last=group[0],group[-1]
        if len(group)<2:
            continue
        if sid=="S04":
            if not last.get("closing_reference") or last.get("role")!="closing":
                continue
            for k,d in first["decimal"].items():
                result.append(dict(identity=key,selection=k,recorded=first,closing=last,
                    price_clv=d/last["decimal"][k]-1,no_margin_probability_change=last["normalized"][k]-first["normalized"][k]))
        elif sid=="S17":
            result.append(dict(identity=key,sequence=group,
                documented_open=first.get("role")=="opening" and bool(first.get("opening_reference")),
                documented_close=last.get("role")=="closing" and bool(last.get("closing_reference")),
                intervals_seconds=[(utc(b["observed"])-utc(a["observed"])).total_seconds() for a,b in zip(group,group[1:])],
                changes=sum(a["decimal"]!=b["decimal"] for a,b in zip(group,group[1:])),
                volatility={k:statistics.pstdev(math.log(q["decimal"][k]) for q in group) for k in first["decimal"]}))
        elif sid=="S18":
            for news in records:
                if news["kind"]!="news" or news["fixture"]!=first["fixture"]:
                    continue
                stamp=utc(news["announced"])
                for a,b in zip(group,group[1:]):
                    if utc(a["observed"])<=stamp<=utc(b["observed"]) and a["decimal"]!=b["decimal"]:
                        result.append(dict(reference=news["reference"],before=a,after=b,
                            seconds_to_observed_change=(utc(b["observed"])-stamp).total_seconds()))
    return dict(n=len(result),comparisons=result,provider_count=len({q["provider"] for q in qs}),
                source_count=len({q["source"] for q in qs}))


def math_study(sid,params):
    x=SYNTHETIC[sid]|params
    if sid=="S02":
        p=prob(x["p"])
        lo,hi=map(prob,x["interval"])
        if not lo<=p<=hi:
            raise ValueError("Probability estimate outside interval")
        result=calculate_market(dict(market="two-way",format=x["format"],prices=dict(zip(("first","second"),x["odds"],strict=True)),
                      assumption=dict(outcome="first",probability=p,basis="Operator probability assumption")))
        d=float(result["outcomes"]["first"]["decimal"])
        return dict(market=result,fair_decimal=1/p if p else None,break_even=1/d,ev=p*d-1,ev_interval=[lo*d-1,hi*d-1])
    if sid in ("S13","S14"):
        d=float(price(x["decimal"],"decimal"))
        w,draw,l=map(prob,x["probabilities"])
        if not math.isclose(w+draw+l,1) or x["side"] not in ("home","away"):
            raise ValueError("Supply home, draw and away probabilities and a home or away selection")
        states={s:("win" if s==x["side"] else ("refund" if sid=="S13" else "win") if s=="draw" else "loss") for s in ("home","draw","away")}
        returns={"win":d-1,"refund":0,"loss":-1}
        masses=Counter()
        for (s,state),probability in zip(states.items(),(w,draw,l)):
            masses[state]+=probability
        return dict(regulation_time_states=states,probabilities=dict(masses),unit_net_by_state=returns,
                    expected_net=sum(masses[k]*v for k,v in returns.items()),
                    equivalent="DNB = AH 0" if sid=="S13" else "Selected side or draw = selected side AH +0.5")
    if sid=="S15":
        stake=number(x["stake"],0)
        payout=stake*float(price(x["decimal"],"decimal"))
        win=payout-(payout-stake)*prob(x["commission"])
        hold=prob(x["remaining_p"])*win
        offer=number(x["offer"],0)-number(x["fee"],0)
        return dict(hold_value=hold,cashout_after_cost=offer,difference=offer-hold,
                    win_payout=win,loss_payout=0,break_even_remaining_p=offer/win if win else None)
    if sid=="S23":
        amount=min(number(x["nominal"],0),number(x["max_benefit"],0))
        turnover=number(x["turnover"],0)*number(x["nominal"],0)
        cost=turnover*prob(x["expected_cost_per_unit"])
        conversion=max(0,amount-number(x["withdrawal_fee"],0))
        if type(x["eligible"])!=bool or type(x["expired"])!=bool:
            raise ValueError("Specify documented eligibility and expiration")
        return dict(terms=x["terms"],eligibility=x["eligible"],expired=x["expired"],cap=amount,
                    sensitivity_completion_0_to_1=[-cost,conversion-cost] if x["eligible"] and not x["expired"] else [0,0],required_turnover=turnover,gross_convertible=conversion,
                    modeled_cost=cost,expected_net=(prob(x["completion_probability"])*conversion-cost)
                    if x["eligible"] and not x["expired"] else 0,assumption="Turnover cost incurred on every eligible attempt")
    odds=[float(price(d,"decimal")) for d in x["odds"]]
    ps=list(map(prob,x["probabilities"]))
    n=len(ps)
    if len(odds)!=n or not 1<=n<=12 or type(x["system"])!=int or not 1<=x["system"]<=n:
        raise ValueError("Supply 1–12 legs and a valid system size")
    states=x.get("state_probabilities")
    masks=list(itertools.product((0,1),repeat=n))
    if x["independent"] is True:
        masses=[math.prod(p if flag else 1-p for p,flag in zip(ps,mask)) for mask in masks]
    else:
        if not isinstance(states,list) or len(states)!=2**n:
            raise ValueError("Dependent legs require the full joint probability table in binary-mask order")
        masses=list(map(prob,states))
        if not math.isclose(sum(masses),1) or any(not math.isclose(sum(w*m[i] for w,m in zip(masses,masks)),p,abs_tol=1e-9) for i,p in enumerate(ps)):
            raise ValueError("Joint probabilities disagree with supplied marginals")
    combos=list(itertools.combinations(range(n),x["system"]))
    # Dynamic programming sums the products of every winning k-subset.
    distribution=Counter()
    for mask,mass in zip(masks,masses):
        if not mass:
            continue
        ways=[1.]+[0.]*x["system"]
        for i,flag in enumerate(mask):
            if flag:
                for j in range(x["system"],0,-1):
                    ways[j]+=ways[j-1]*odds[i]
        distribution[round(ways[-1]/len(combos)-1,12)]+=mass
    ev=sum(net*p for net,p in distribution.items())
    return dict(combined_decimal=math.prod(odds),joint_probability=masses[-1],system_combinations=len(combos),
                all_legs_expected_net=math.prod(odds)*masses[-1]-1,compounded_expected_cost=1-math.prod(odds)*masses[-1],system_expected_net=ev,
                variance=sum(p*(net-ev)**2 for net,p in distribution.items()),distribution=sorted(distribution.items()))


def ledger(rows):
    by_account=defaultdict(list)
    for r in rows:
        if r["kind"]=="ledger":
            if r["basis"] not in ("historical","simulated") or r["outcome"] not in ("win","loss","refund"):
                raise ValueError("Invalid ledger classification")
            if utc(r["estimated"])>=utc(r["kickoff"]) or utc(r["settled"])<utc(r["kickoff"]):
                raise ValueError("Ledger timestamps are out of sequence")
            prob(r["p"])
            by_account[r["basis"],r["strategy"]].append(r)
    totals=[]
    for (basis,strategy),group in sorted(by_account.items()):
        balance=peak=drawdown=streak=longest=0
        monthly=Counter()
        curve=[]
        for r in sorted(group,key=lambda v:(utc(v["settled"]),v["fixture"])):
            d=float(price(r["decimal"],"decimal"))
            exposure=number(r["units"],0)
            net=exposure*{"win":d-1,"loss":-1,"refund":0}[r["outcome"]]-number(r.get("fee",0),0)
            balance+=net
            peak=max(peak,balance)
            drawdown=max(drawdown,peak-balance)
            streak=streak+1 if net<0 else 0
            longest=max(longest,streak)
            monthly[utc(r["settled"]).strftime("%Y-%m")]+=net
            curve.append(dict(record=r,net=net,cumulative=balance,drawdown=peak-balance,exposure=exposure))
        nets=[v["net"] for v in curve]
        rng=random.Random(1324)
        boot=sorted(sum(rng.choices(nets,k=len(nets))) for _ in range(500))
        totals.append(dict(basis=basis,strategy=strategy,n=len(group),total=balance,variance=statistics.pvariance(nets),
                           max_drawdown=drawdown,longest_losing_sequence=longest,monthly=dict(monthly),curve=curve,
                           bootstrap_total95=[boot[12],boot[487]],assumption="IID resampling within this virtual ledger"))
    return totals

