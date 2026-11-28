"""Embed the verified SQLite extension, portable seed and notebook source for offline execution."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
WHEEL="sqlite3-1.0.0-cp312-cp312-pyodide_2024_0_wasm32.whl"
CHECKSUM="43061928762b03482676a1e11dcef99a003148e59fe914b6a3e41180c382cfc3"

def build(path):
    binary=path.read_bytes()
    if hashlib.sha256(binary).hexdigest()!=CHECKSUM:raise ValueError("Unexpected Pyodide extension digest")
    package=ROOT/"dragonhydra"
    files=[package/(n+".py") for n in ("knowledge","knowledge_memory","knowledge_methods","knowledge_service")]
    files += [package/"assets"/n for n in ("knowledge-up.sql","knowledge-build.json","noaa-annual.json","foundation-013.json")]
    modules={p.relative_to(package).as_posix():p.read_text(encoding="utf-8") for p in files}
    data={"modules":modules,"wheelName":WHEEL,"wheel":base64.b64encode(binary).decode(),
          "seed":base64.b64encode((package/"assets/knowledge.sqlite3").read_bytes()).decode(),
          "worker":(ROOT/"tools/knowledge_worker.js").read_text(encoding="utf-8")}
    (ROOT/"docs/playground/knowledge-engine.js").write_text("window.KNOWLEDGE="+json.dumps(data,ensure_ascii=True)+";\n",encoding="utf-8")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("wheel",type=Path)
    build(parser.parse_args().wheel)
