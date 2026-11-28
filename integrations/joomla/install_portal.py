"""Add the scientific navigation section to an existing DRAGONHYDRA Joomla component."""
import argparse
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
NAV=b'<nav aria-label="Scientific knowledge"><a href="/joomla6/media/dragonhydra-knowledge-060/knowledge.html">UNIVERSAL KNOWLEDGE EVOLUTION</a></nav>'
ANCHOR=b'<p><a href="index.php?option=com_dragonhydraintelligence&amp;missions=1">AUTONOMOUS INTELLIGENCE MISSIONS</a></p>'

def deploy(site,php,backup):
    template=site/"components/com_dragonhydraintelligence/tmpl/default.php"
    directory=site/"media/dragonhydra-knowledge-060"
    original=template.read_bytes()
    if original.count(ANCHOR)!=1:raise ValueError("Expected the installed intelligence mission navigation")
    content=original if NAV in original else original.replace(ANCHOR,ANCHOR+b"\n"+NAV)
    backup.mkdir(exist_ok=True,parents=True)
    previous=backup/(hashlib.sha256(original).hexdigest()+".php")
    if not previous.exists():previous.write_bytes(original)
    directory.mkdir(exist_ok=True,parents=True)
    for file in sorted((ROOT/"docs/playground").iterdir()):
        if not file.is_file():continue
        target=directory/file.name
        if target.exists():
            if file.read_bytes()!=target.read_bytes():raise ValueError("Existing static asset differs: "+target.name)
        else:
            with target.open("xb") as out:out.write(file.read_bytes())
    if content!=original:
        with tempfile.NamedTemporaryFile(mode="wb",dir=template.parent,suffix=".php",prefix="knowledge014-",delete=False) as f:
            f.write(content);staging=Path(f.name)
        try:
            subprocess.run([str(php),"-l",str(staging)],check=True,stdout=subprocess.DEVNULL)
            if template.read_bytes()!=original:raise ValueError("Portal layout changed concurrently")
            os.replace(staging,template)
        finally:staging.unlink(missing_ok=True)
    return {"menu":"UNIVERSAL KNOWLEDGE EVOLUTION","added":content!=original,"previous_sha256":hashlib.sha256(original).hexdigest(),"installed_sha256":hashlib.sha256(template.read_bytes()).hexdigest(),"asset_files":len(list(directory.iterdir()))}

if __name__=="__main__":
    import json
    ap=argparse.ArgumentParser();ap.add_argument("--site",required=True,type=Path);ap.add_argument("--php",required=True,type=Path)
    ap.add_argument("--backup",required=True,type=Path,help="A private writable directory outside the web root");args=ap.parse_args()
    print(json.dumps(deploy(args.site,args.php,args.backup),indent=2))
