"""Package the shared Python engine into an offline, cancellable browser worker."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/"docs/playground"
MODULES="mission_stats season_models market_signals market_analysis strategy_goals strategy_markets strategy_events strategy_lab".split()


def build(archive):
    with tarfile.open(archive) as t:
        def member(k):
            return t.extractfile("package/"+k).read()
        scripts=[member(k).decode() for k in ("pyodide.asm.js","pyodide.js")]
        binary={k:base64.b64encode(member(k)).decode() for k in ("pyodide.asm.wasm","python_stdlib.zip","pyodide-lock.json")}
    loader="""
const embedded = BINARIES;
self.fetch = async function(request) {
    const name=String(request.url || request).split('/').pop();
    if (!(name in embedded)) throw Error('Unavailable offline resource '+name);
    const bytes=Uint8Array.from(atob(embedded[name]),c=>c.charCodeAt(0));
    return new Response(bytes,{headers:{'Content-Type':name.endsWith('.wasm')?'application/wasm':'application/octet-stream'}});
};
""".replace("BINARIES",json.dumps(binary,separators=(",",":")))
    # The blob worker also works when the HTML is opened directly from disk.
    source=loader+"\n"+"\n".join(scripts)+"\n"
    (WEB/"python-runtime.js").write_text("window.PYTHON_WORKER="+json.dumps(source,ensure_ascii=True)+";\n",encoding="utf-8")
    files={"__init__.py":"",**{k+".py":(ROOT/"dragonhydra"/(k+".py")).read_text(encoding="utf-8") for k in MODULES}}
    files["assets/strategies.json"]=(ROOT/"dragonhydra/assets/strategies.json").read_text(encoding="utf-8")
    code=(ROOT/"tools/science_worker.js").read_text(encoding="utf-8")
    (WEB/"science-engine.js").write_text("window.SCIENCE_CODE="+json.dumps(code)+";\nwindow.SCIENCE_MODULES="+json.dumps(files)+";\n",encoding="utf-8")
    print("Pyodide 0.27.7 npm tarball SHA-256",hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("archive",type=Path)
    build(ap.parse_args().archive)

