"""Independent SQLite check of the primary cohort, without the feature-engine code."""
import json
import sqlite3
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def verify():
    core=ROOT/"dragonhydra/assets/sports.sqlite3"
    with sqlite3.connect(":memory:",uri=True) as db:
        db.execute("ATTACH DATABASE ? AS base",(core.resolve().as_uri()+"?mode=ro",))
        db.execute("ATTACH DATABASE ? AS ext",((core.parent/"strategy.sqlite3").resolve().as_uri()+"?mode=ro",))
        db.executescript("""
        CREATE TABLE fixtures AS SELECT date,league,season,home,away,hg,ag,source_id FROM base.matches UNION ALL SELECT * FROM ext.matches;
        CREATE TABLE sides AS SELECT rowid AS game,date,league,season,home AS team,hg AS gf FROM fixtures
                              UNION ALL SELECT rowid,date,league,season,away,ag FROM fixtures;
        CREATE INDEX teamdates ON sides(league,team,date DESC);
        CREATE TABLE pairs AS SELECT rowid AS game,date,league,min(home,away) AS a,max(home,away) AS b,hg+ag>=2 AS hit FROM fixtures;
        CREATE INDEX pairdates ON pairs(league,a,b,date DESC);
        CREATE TABLE side_pass AS SELECT s.game,s.team,
            (SELECT count(*)>=3 AND avg(gf)>=1 FROM sides p WHERE p.league=s.league AND p.season=s.season AND p.team=s.team AND p.date<s.date)
            AND (SELECT count(*)=5 AND sum(gf>0)>=4 FROM (SELECT gf FROM sides p WHERE p.league=s.league AND p.team=s.team AND p.date<s.date ORDER BY date DESC LIMIT 5)) AS pass FROM sides s;
        CREATE TABLE eligible AS SELECT p.game FROM pairs p WHERE
            (SELECT count(*)>=5 AND avg(hit)>=0.8 FROM (SELECT hit FROM pairs h WHERE h.league=p.league AND h.a=p.a AND h.b=p.b AND h.date<p.date ORDER BY date DESC LIMIT 10))
            AND p.game IN (SELECT game FROM side_pass GROUP BY game HAVING sum(pass)=2);
        """)
        def counts(cutoff):
            return db.execute("SELECT count(*),sum(hg+ag>=2) FROM fixtures WHERE rowid IN (SELECT game FROM eligible) AND date>=?",(cutoff,)).fetchone()
        published=json.loads((ROOT/"docs/playground/published.js").read_text(encoding="utf-8").removeprefix("window.PUBLISHED=").strip().removesuffix(";"))["reports"]["S01"]["findings"]
        for cutoff,key in [("0001","overall"),("2024-07-01","test")]:
            values=(published["overall"] if key=="overall" else published["periods"][key])["qualifying"]
            assert counts(cutoff)==(values["n"],values["successes"])
        return dict(method="Independent correlated SQL subqueries with strict prior-day cutoffs",overall=counts("0001"),heldout=counts("2024-07-01"))

if __name__=="__main__":
    print(json.dumps(verify()))

