"""Rebuild the versioned instrument catalog, implementation digest and SQLite knowledge seed."""
import hashlib
import json
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dragonhydra import connect
from dragonhydra.knowledge import ASSETS,KTOOLS,DOMAINS,pack,read
from dragonhydra.knowledge_memory import populate
from dragonhydra.strategy_store import inputs


def build():
    tools=[]
    for d in read("missions.json")["missions"]:
        tools.append(dict(id=d["id"],purpose=d["title"],method=d["instruction"],required_datasets=d.get("required_capabilities",[]),domains=["sports"],network="Offline or explicit connected collection",limits="20 legacy dispatch methods",inputs={"team":"optional string","league":"optional string","connected":"boolean"},outputs={"mission":"string","findings":"object","evidence":"array"},limitations="Coverage depends on available provider records."))
    for d in read("strategies.json")["instruments"]:
        tools.append(dict(id=d["id"],purpose=d["title"],method=d["method"],required_datasets=[d["required"]],domains=["sports"],network="None",limits="Serialized scientific execution",inputs={"parameters":"validated per instrument","league":"optional string"},outputs={"findings":"object","sample_size":"integer","classification":"enum"},limitations=d["limitation"]))
    for k,p in KTOOLS.items():
        tools.append(dict(id=k,purpose=p,method={"K01":"Versioned term index and relational discovery","K02":"Chronological block-permutation scan","K03":"Compare scope, definitions, methodology and uncertainty","K04":"Content fingerprint, transactional reuse and immutable receipts","K05":"Validated plan-to-method dispatch"}[k],
            required_datasets=["Versioned knowledge and cited evidence"],domains=list(DOMAINS),network="None",limits="One worker, inputs up to 50,000 rows; search up to 500 entries",
            inputs={"action":"registered command","request":"validated JSON object"},outputs={"result":"bounded structured data"},limitations="Text mapping is limited to installed deterministic methods."))
    for t in tools:t.update(version="1",authority="deterministic",resources="CPU, local memory and SQLite or browser worker",evidence="Original source or content digest and explicit clocks")
    (ASSETS/"knowledge-tools.json").write_text(json.dumps(tools,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    paths=sorted(list((ROOT/"dragonhydra").glob("knowledge*.py"))+list((ROOT/"dragonhydra").glob("strategy_*.py"))+[ASSETS/"knowledge-up.sql"])
    hashes={p.name:hashlib.sha256(p.read_text(encoding="utf8").replace("\r\n","\n").encode()).hexdigest() for p in paths}
    (ASSETS/"knowledge-build.json").write_text(json.dumps(dict(method_digest=hashlib.sha256(pack(hashes).encode()).hexdigest(),modules=hashes),indent=2)+"\n",encoding="utf-8")
    with tempfile.TemporaryDirectory(dir=ASSETS) as tmp,connect(Path(tmp)/"notebook.db") as legacy:
        games,*_=inputs(legacy)
        seed=Path(tmp)/"knowledge.sqlite3"
        with closing(sqlite3.connect(seed)) as db:
            populate(db,games)
            assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
        seed.replace(ASSETS/"knowledge.sqlite3")
    print("Created scientific seed and",len(tools),"contracts")

if __name__=="__main__":build()

