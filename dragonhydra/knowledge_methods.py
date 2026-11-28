"""Deterministic shared comparisons, temporal diagnostics and claim-context checks."""
import math
import random
import statistics
from collections import Counter,defaultdict
from datetime import date
from itertools import groupby

from .strategy_goals import DEFAULT,features,filters,partition,proportion,scores,validate_params

STATES=["UNTESTED HYPOTHESIS","INSUFFICIENT EVIDENCE","UNDER INVESTIGATION",
        "SUPPORTED WITHIN TESTED SCOPE","CONTRADICTED WITHIN TESTED SCOPE","INCONCLUSIVE","REPLICATION REQUIRED","SUPERSEDED"]


def interval(values):
    if not values:return None
    v=sorted(values)
    return [v[int(.025*(len(v)-1))],v[int(.975*(len(v)-1))]]


def compare_groups(a,b,seed=1405):
    """Group A minus B. Blocks are the supplied sampling units; both groups share a block draw."""
    blocks=defaultdict(lambda:[0.,0,0.,0])
    for side,rows in enumerate((a,b)):
        for block,value in rows:
            if not math.isfinite(value):raise ValueError("Nonfinite measurement")
            totals=blocks[block]
            totals[2*side]+=value
            totals[2*side+1]+=1
    means=[statistics.mean(v for _,v in rows) if rows else None for rows in (a,b)]
    diffs=[]
    rng=random.Random(seed)
    groups=list(blocks.values())
    if min(len(a),len(b))>=3 and len(groups)>=4:
        for _ in range(1000):
            x,n,y,m=map(sum,zip(*rng.choices(groups,k=len(groups))))
            if n and m:diffs.append(x/n-y/m)
    return dict(n_a=len(a),n_b=len(b),mean_a=means[0],mean_b=means[1],
                effect=means[0]-means[1] if a and b else None,interval95=interval(diffs),blocks=len(groups),
                bootstrap_replicates=len(diffs),seed=seed)


def classify_effect(result,direction):
    bounds=result["interval95"]
    if not bounds:return "INSUFFICIENT EVIDENCE"
    if bounds[0]<=0<=bounds[1]:return "INCONCLUSIVE"
    observed="higher" if bounds[0]>0 else "lower"
    return "SUPPORTED WITHIN TESTED SCOPE" if observed==direction else "CONTRADICTED WITHIN TESTED SCOPE"


def recovery(matches,params):
    a,b=[],[]
    last={}
    home=defaultdict(lambda:[[],[]])
    low,high=params.get("short_days",3),params.get("long_days",5)
    if type(low)!=int or type(high)!=int or not 1<=low<high<=30:
        raise ValueError("Recovery thresholds must be ordered integer days within 1–30")
    missing=middle=0
    for day,group in groupby(sorted(matches),key=lambda g:g[0]):
        group=list(group)
        ordinal=date.fromisoformat(day).toordinal()
        for g in group:
            for team,venue,gf in [(g[3],"home",g[5]),(g[4],"away",g[6])]:
                key=g[1],team
                prev=last.get(key)
                if not params["start"]<=day<=params["end"]:continue
                if prev is None:missing+=1;continue
                rest=ordinal-prev
                # Restrict long recovery to 30 days to exclude inter-season breaks.
                if rest<low:side=0
                elif high<=rest<=30:side=1
                else:middle+=1;continue
                v=(g[1]+"/"+g[2],gf)
                (a,b)[side].append(v)
                home[venue][side].append(v)
        for g in group:
            for team in g[3:5]:last[g[1],team]=ordinal
    result=compare_groups(a,b)
    result.update(by_venue={k:compare_groups(*v) for k,v in home.items()},missing_prior=missing,
                  excluded_middle_or_break=middle,outcome="goals scored per team appearance",unit="goals",
                  classification=classify_effect(result,params.get("direction","lower")))
    return result


def climate(rows,params):
    early=params.get("early",[1960,1979]);late=params.get("late",[2000,2019])
    if not len(early)==len(late)==2 or not all(type(y)==int for y in [*early,*late]) or not early[0]<=early[1]<late[0]<=late[1]:
        raise ValueError("Use ordered nonoverlapping calendar year ranges")
    def blocks(window):
        return [(str(y//5),ppm) for y,ppm,error in rows if window[0]<=y<=window[1] and params["start"]<=f"{y}-12-31"<=params["end"]]
    result=compare_groups(blocks(late),blocks(early))
    result.update(early=early,late=late,unit="ppm",outcome="annual mean dry-air carbon dioxide mole fraction",
                  classification=classify_effect(result,params.get("direction","higher")))
    return result


def change_test(values,seed=1402,block=8):
    """Maximum absolute centered CUSUM with a block-permutation null over all eligible splits."""
    n=len(values)
    if n<4*block:return dict(n=n,classification="INSUFFICIENT NEW EVIDENCE",p=None)
    def scan(x):
        avg=statistics.mean(x);running=best=0.;loc=None
        for i,v in enumerate(x,1):
            running+=v-avg
            if block<=i<=len(x)-block and abs(running)>best:best,loc=abs(running),i
        return best,loc
    peak,idx=scan(values);chunks=[values[i:i+block] for i in range(0,n,block)]
    rng=random.Random(seed);ge=0
    for _ in range(499):
        shuffled=chunks[:];rng.shuffle(shuffled)
        ge+=scan([v for c in shuffled for v in c])[0]>=peak-1e-12
    p=(ge+1)/500
    return dict(n=n,max_cusum=peak,split=idx,p=p,alpha=.01,block=block,permutations=499,
                classification="STRUCTURAL CHANGE DETECTED" if p<.01 else "STABLE WITHIN TESTED PERIODS")


def evolution(matches,params):
    p=validate_params(params.get("filters",{}))
    modified=p!=DEFAULT
    grouped=defaultdict(lambda:[0,0,0,0])
    seq=[];pred=[];previous=[1,2]
    for f in features(matches):
        day=f["cutoff"]
        if not params["start"]<=day<=params["end"] or modified and partition(day)=="test":continue
        selected=filters(f,p)[0]=="PASS"
        hit=int(sum(f["result"])>=2)
        for kind,key in (("league",f["league"]),("season",f["season"]),("month",day[:7]),("year",day[:4]),("period",partition(day))):
            v=grouped[kind,key];v[0]+=hit;v[1]+=1;v[2]+=hit*selected;v[3]+=selected
        if selected:seq.append((day,hit,f["prior_goals_probability"]))
    windows=[]
    for i in range(100,len(seq)+1,50):
        chunk=seq[i-100:i]
        windows.append(dict(end=chunk[-1][0],n=100,frequency=sum(r[1] for r in chunk)/100,
                      expanding_frequency=sum(r[1] for r in seq[:i])/i,
                      walk_forward=scores([(r[2],r[1]) for r in chunk])))
    counts=[dict(group=k,key=g,qualifying=proportion(h,m),baseline=proportion(a,n),selection_rate=m/n) for (k,g),(a,n,h,m) in sorted(grouped.items())]
    change=change_test([r[1]-r[2] for r in seq])
    train=[r for r in seq if partition(r[0])=="train"]
    final=[r for r in seq if partition(r[0])=="test"]
    # PSI and empirical CDF distance describe changes in forecast distribution.
    def bins(v):
        c=Counter(min(9,int(p*10)) for _,_,p in v)
        return [(c[i]+.5)/(len(v)+5) for i in range(10)]
    drift_metrics={}
    if train and final:
        a,b=bins(train),bins(final)
        drift_metrics["population_stability_index"]=sum((y-x)*math.log(y/x) for x,y in zip(a,b))
        import bisect
        x,y=sorted(r[2] for r in train),sorted(r[2] for r in final)
        drift_metrics["ks_distance"]=max(abs(bisect.bisect_right(x,v)/len(x)-bisect.bisect_right(y,v)/len(y)) for v in set(x+y))
        drift_metrics["calibration_by_period"]={k:scores([(p,h) for _,h,p in z]) for k,z in (("train",train),("test",final))}
        difference=compare_groups([(r[0][:7],r[1]) for r in final],[(r[0][:7],r[1]) for r in train])
        drift_metrics["final_minus_train"]=difference
        ci=difference["interval95"]
        drift_metrics["direction"]="IMPROVING" if ci and ci[0]>0 else "WEAKENING" if ci and ci[1]<0 else "INCONCLUSIVE"
    return dict(n=len(seq),groups=counts,windows=windows,drift=change,distribution=drift_metrics,classification=change["classification"],
                modified_filters=modified,final_holdout_excluded=modified,
                interpretation="The CUSUM test uses residuals against prior league frequency. Failure to detect drift is limited by sample size, repeated clubs and block selection.",
                newest_evidence="Reanalysis of the versioned archive. No newly observed future season in this dataset.")


def formula_value(formula,variables):
    """Evaluate a small rational-arithmetic grammar with an explicit numerical witness."""
    import ast
    from fractions import Fraction
    if not isinstance(formula,str) or len(formula)>160 or len(variables)>12:raise ValueError("Formula exceeds bounds")
    tree=ast.parse(formula,mode="eval")
    if sum(1 for _ in ast.walk(tree))>40:raise ValueError("Expression too complex")
    def value(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int):return Fraction(str(n.value))
        if isinstance(n,ast.Name) and n.id in variables:
            raw=variables[n.id]
            if type(raw) not in (float,int) or not math.isfinite(raw) or abs(raw)>1e10:raise ValueError("Invalid formula input")
            return Fraction(str(raw))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):return -value(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=value(n.left),value(n.right)
            if isinstance(n.op,ast.Add):return a+b
            if isinstance(n.op,ast.Sub):return a-b
            if isinstance(n.op,ast.Mult):return a*b
            if isinstance(n.op,ast.Div) and b:return a/b
        raise ValueError("Use only named numerical variables, constants and elementary arithmetic")
    return str(value(tree.body))


def contradiction(left,right):
    """Compare explicit claim fields. Unknown context remains an open investigation."""
    fields=("definition","unit","population","dataset","period","method","assumptions")
    reasons={k:[left.get(k),right.get(k)] for k in fields if left.get(k)!=right.get(k)}
    missing=[k for k in fields if left.get(k) is None or right.get(k) is None]
    lc,rc=left.get("interval"),right.get("interval")
    for v in (left,right):
        ci=v.get("interval")
        if ci is not None and (len(ci)!=2 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in ci) or ci[0]>ci[1]):
            raise ValueError("Claim intervals must contain ordered finite bounds")
    flags=[]
    for key,category in (("unit","DIFFERENT DEFINITION"),("definition","DIFFERENT DEFINITION"),("population","DIFFERENT POPULATION"),
                         ("dataset","DIFFERENT DATASET"),("period","DIFFERENT TIME PERIOD"),("method","DIFFERENT METHODOLOGY"),("assumptions","DIFFERENT METHODOLOGY")):
        if key in reasons and key not in missing:flags.append(category)
    witness=None
    if left.get("formula") and right.get("formula") and left.get("variables")==right.get("variables"):
        variables=left.get("variables",{})
        witness={"inputs":variables,"left":formula_value(left["formula"],variables),"right":formula_value(right["formula"],variables)}
    if flags:
        category="APPARENT CONTRADICTION RESOLVED BY CONTEXT";resolved=True
    elif witness and witness["left"]!=witness["right"] and not missing:
        category="MATHEMATICAL INCONSISTENCY";resolved=False
    elif missing:
        category="INSUFFICIENT EVIDENCE";resolved=False
    elif left.get("type")==right.get("type")=="identity" and left.get("value")!=right.get("value"):
        category="MATHEMATICAL INCONSISTENCY";resolved=False
    elif lc and rc:
        separate=lc[1]<rc[0] or rc[1]<lc[0]
        category="STATISTICAL DISAGREEMENT" if separate else "INCONCLUSIVE"
        resolved=False
    elif left.get("type")==right.get("type")=="fact" and left.get("value")!=right.get("value"):
        category="DIRECT FACTUAL CONTRADICTION";resolved=False
    else:category="UNRESOLVED CONTRADICTION";resolved=False
    if left.get("causal") or right.get("causal"):flags.append("Causal identification requires a documented design")
    return dict(left=left,right=right,classification=category,resolved=resolved,context_differences=reasons,missing_context=missing,
                witness=witness,contextual_classifications=flags,uncertainty_intervals=[lc,rc],explanation="Compared source, definitions, units, population, periods, method, assumptions and uncertainty. Missing original selection records constrain replication.")

