"""Acquire pinned public documents and project the scientific supplement."""
import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

from build_knowledge import get_bytes, normalize

ROOT = Path(__file__).resolve().parents[1]
SB = "https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/"
CODES = {"de":"Bundesliga","en":"Premier League","es":"La Liga","fr":"Ligue 1","it":"Serie A"}


def build(cache):
    core = json.loads((ROOT/"data/sources.json").read_text(encoding="utf-8"))
    aliases = json.loads((ROOT/"data/team-aliases.json").read_text(encoding="utf-8"))
    manifest_path = ROOT/"data/strategy-sources.json"
    prior = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    by_url = {s["url"]: s for s in prior}
    documents, matches, intervals, tournaments = [], [], [], []
    cache.mkdir(exist_ok=True, parents=True)

    def read(url, source_id):
        previous = by_url.get(url)
        path = cache/(previous["sha256"]+".json") if previous else None
        if path and path.exists():
            raw = path.read_bytes()
        else:
            with urlopen(url, timeout=45) as stream:
                raw = stream.read(12_000_001)
        if len(raw)>12_000_000:
            raise ValueError("Source exceeds acquisition limit")
        digest = hashlib.sha256(raw).hexdigest()
        if previous and previous["sha256"] != digest:
            raise ValueError("Pinned document changed")
        doc = previous or dict(id=source_id,url=url,sha256=digest,bytes=len(raw),
                               collected_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        (cache/(digest+".json")).write_bytes(raw)
        documents.append(doc)
        return raw, doc

    for i, year in enumerate(range(2015, 2018)):
        season = f"{year}-{(year+1)%100:02}"
        for j,(code,league) in enumerate(CODES.items()):
            path = f"{season}/{code}.1.json"
            url = f"https://raw.githubusercontent.com/openfootball/football.json/{core['revision']}/{path}"
            raw, doc = read(url, 36+5*i+j)
            games = json.loads(raw)["matches"]
            played = [g for g in games if (g.get("score") or {}).get("ft") is not None]
            doc.update(path=path,league=league,season=season,raw_rows=len(games),played=len(played),
                       unique_fixtures=len({(g["date"],g["team1"],g["team2"]) for g in played}),
                       teams=len({g[k] for g in played for k in ("team1","team2")}))
            for day,lg,ss,h,a,hg,ag,s in normalize(raw,doc):
                names = aliases.get(lg,{})
                matches.append([day,lg,ss,names.get(h,h),names.get(a,a),hg,ag,s])
    for doc in core["sources"] + documents.copy():
        raw = get_bytes(doc,core["revision"],cache)
        for g in json.loads(raw)["matches"]:
            ht = (g.get("score") or {}).get("ht")
            if ht is not None and (g.get("score") or {}).get("ft") is not None:
                names = aliases.get(doc["league"],{})
                intervals.append([doc["id"],g["date"],names.get(g["team1"],g["team1"]),names.get(g["team2"],g["team2"]),*ht])

    raw, directory = read(SB+"matches/72/30.json",1000)
    for match in sorted(json.loads(raw),key=lambda r:r["match_id"]):
        mid = match["match_id"]
        raw, doc = read(SB+f"events/{mid}.json",10000+mid)
        home,away = match["home_team"]["home_team_name"],match["away_team"]["away_team_name"]
        counts = Counter()
        timeline = []
        end = 0
        starting_lineups={}
        for ev in sorted(json.loads(raw),key=lambda e:e["index"]):
            if ev["period"]>2:
                continue
            name,side = ev["type"]["name"],ev["team"]["name"]
            if side not in (home,away):
                raise ValueError("Unknown team")
            minute = ev["minute"]
            if name=="Starting XI":
                starting_lineups[side]=[v["player"]["name"] for v in ev["tactics"]["lineup"]]
            end = max(end,minute)
            foul = ev.get("foul_committed",{})
            card = (foul.get("card") or ev.get("bad_behaviour",{}).get("card") or {}).get("name")
            category = None
            if card in ("Red Card","Second Yellow"):
                category = "dismissal"
            if card in ("Yellow Card","Second Yellow"):
                counts["yellow"] += 1
            if name=="Foul Committed":
                counts["fouls"] += 1
            if name=="Shot":
                counts["xg_"+("home" if side==home else "away")] += ev["shot"].get("statsbomb_xg",0)
            if name=="Shot" and ev["shot"]["outcome"]["name"]=="Goal" or name=="Own Goal For":
                category="goal"
            if ev.get("pass",{}).get("type",{}).get("name")=="Corner":
                category="corner"
            if category:
                timeline.append([minute,ev["period"],ev["index"],category,"home" if side==home else "away",ev["id"]])
        scores = [sum(row[3:5]==["goal",side] for row in timeline) for side in ("home","away")]
        if match["match_status"]!="available" or (match.get("match_status_360")=="invalid"):
            raise ValueError("Unexpected status")
        tournaments.append(dict(id=str(mid),date=match["match_date"],competition=match["competition"]["competition_name"],
            season=match["season"]["season_name"],stage=match["competition_stage"]["name"],home=home,away=away,
            referee=(match.get("referee") or {}).get("name"),hg=scores[0],ag=scores[1],events=timeline,
            stadium=(match.get("stadium") or {}).get("name"),kickoff_local=match["kick_off"],starting_lineups=starting_lineups,
            end=end,yellow=counts["yellow"],fouls=counts["fouls"],xg_home=counts["xg_home"],xg_away=counts["xg_away"],
            sources=[directory["id"],doc["id"]]))
    manifest_path.write_text(json.dumps(documents,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    data = dict(matches=sorted(matches),intervals=intervals,tournament=tournaments,sources=documents)
    packed = json.dumps(data,ensure_ascii=False,separators=(",",":"))
    (ROOT/"docs/playground/supplement.js").write_text("window.SUPPLEMENT="+packed+";\n",encoding="utf-8")
    path=ROOT/"dragonhydra/assets/strategy.sqlite3"
    temp=path.with_suffix(".tmp")
    if temp.exists():
        raise FileExistsError(temp)
    db=sqlite3.connect(temp)
    try:
        db.executescript("""PRAGMA user_version=1;
            CREATE TABLE sources(id INTEGER PRIMARY KEY, url TEXT UNIQUE NOT NULL,sha256 TEXT NOT NULL,body TEXT NOT NULL);
            CREATE TABLE matches(date TEXT,league TEXT,season TEXT,home TEXT,away TEXT,hg INTEGER,ag INTEGER,source_id INTEGER REFERENCES sources,PRIMARY KEY(date,league,home,away));
            CREATE INDEX strategy_home_date ON matches(league,home,date);
            CREATE TABLE half_times(source_id INTEGER,date TEXT,home TEXT,away TEXT,hg INTEGER,ag INTEGER,PRIMARY KEY(source_id,date,home,away));
            CREATE TABLE tournament(id TEXT PRIMARY KEY,body TEXT NOT NULL);""")
        db.executemany("INSERT INTO sources VALUES(?,?,?,?)",[(s["id"],s["url"],s["sha256"],json.dumps(s)) for s in documents])
        db.executemany("INSERT INTO matches VALUES(?,?,?,?,?,?,?,?)",matches)
        db.executemany("INSERT INTO half_times VALUES(?,?,?,?,?,?)",intervals)
        db.executemany("INSERT INTO tournament VALUES(?,?)",[(g["id"],json.dumps(g)) for g in tournaments])
        db.commit()
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    finally:
        db.close()
    temp.replace(path)
    print(len(matches), "additional league fixtures;",len(intervals),"half-time scores;",len(tournaments),"tournament fixtures;",len(documents),"additional documents")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--cache",type=Path,required=True)
    build(ap.parse_args().cache)

