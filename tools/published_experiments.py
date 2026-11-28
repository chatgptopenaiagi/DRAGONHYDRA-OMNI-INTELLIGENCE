"""Reproduce the bundled scientific reports without private imports."""
import json
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dragonhydra import STRATEGIES,connect
from dragonhydra.strategy_goals import DEFAULT
from dragonhydra.strategy_lab import execute
from dragonhydra.strategy_markets import SYNTHETIC
from dragonhydra.strategy_store import inputs

def build():
    with tempfile.TemporaryDirectory() as tmp, connect(Path(tmp)/"research.db") as db:
        games,cup,records,sources=inputs(db)
        reports={}
        for k in STRATEGIES:
            r,_=execute(k,games,cup,records)
            r["evidence"]=[s for s in sources if s["id"] in r["source_ids"]]
            reports[k]=r
        base=[r for r in games if 0<r[7]<=35]
        reports["S01"]["findings"]["previous_release_archive"]=execute("S01",base,[])[0]["findings"]["overall"]
    blob={"documented":json.loads((ROOT/"dragonhydra/assets/documented-events.json").read_text()),"reports":reports,"defaults":{"S01":DEFAULT,**SYNTHETIC}}
    (ROOT/"docs/playground/published.js").write_text("window.PUBLISHED="+json.dumps(blob,ensure_ascii=False,separators=(",",":"))+";\n",encoding="utf-8")
    return blob

if __name__=="__main__":
    build()

