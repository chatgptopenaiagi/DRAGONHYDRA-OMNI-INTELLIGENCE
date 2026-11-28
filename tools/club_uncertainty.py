"""Compute a dyadic-cluster sensitivity interval from a populated S01 SQLite notebook."""
import argparse
import json
import math
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path


def estimate(rows):
    n=len(rows)
    if not n:
        return {"n":0,"normal95":None}
    p=sum(hit for home,away,hit in rows)/n
    clubs=defaultdict(float)
    pairs=defaultdict(float)
    for home,away,hit in rows:
        residual=hit-p
        clubs[home]+=residual
        clubs[away]+=residual
        pairs[tuple(sorted((home,away)))]+=residual
    variance=(sum(x*x for x in clubs.values())-sum(x*x for x in pairs.values()))/n**2
    se=math.sqrt(variance) if variance>=0 else None
    return dict(n=n,successes=sum(r[2] for r in rows),clubs=len(clubs),dyads=len(pairs),frequency=p,
                se=se,normal95=[max(0,p-1.95996398454*se),min(1,p+1.95996398454*se)] if se is not None else None)


def analyze(db,experiment):
    rows=db.execute("""SELECT json_extract(body,'$.league'),json_extract(body,'$.home'),json_extract(body,'$.away'),
            json_extract(body,'$.result[0]')+json_extract(body,'$.result[1]')>=2,json_extract(body,'$.period')
            FROM strategy_observations WHERE experiment=? AND json_extract(body,'$.abc')='PASS'""",(experiment,)).fetchall()
    return {phase:estimate([((l,h),(l,a),y) for l,h,a,y,s in rows if s==phase or phase=="overall"]) for phase in ("overall","test")}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("notebook",type=Path)
    parser.add_argument("--experiment",help="S01 run UUID. Defaults to the latest S01 experiment.")
    args=parser.parse_args()
    with closing(sqlite3.connect(args.notebook.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        exp=args.experiment or db.execute("SELECT id FROM strategy_experiments WHERE strategy='S01' ORDER BY created DESC,id DESC LIMIT 1").fetchone()[0]
        print(json.dumps(analyze(db,exp),indent=2))

