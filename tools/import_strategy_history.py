"""Extract canonical experiment receipts from the verified Mission 013 SQLite distribution."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

def extract(database):
    with sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True) as db:
        docs=[json.loads(r[0]) for r in db.execute("SELECT body FROM strategy_experiments ORDER BY strategy")]
    if [d["mission"] for d in docs]!=[f"S{i:02d}" for i in range(1,26)]:raise ValueError("Expected exactly the released 25 receipts")
    key="mission013-receipts.json"
    out=dict(source_revision="4d64f00d9953ba7ccd09116addde18d94689aaa0",database_sha256=hashlib.sha256(database.read_bytes()).hexdigest(),reports=docs)
    (Path(__file__).resolve().parents[1]/"dragonhydra/assets"/key).write_text(json.dumps(out,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("research_sqlite",type=Path);extract(parser.parse_args().research_sqlite)
