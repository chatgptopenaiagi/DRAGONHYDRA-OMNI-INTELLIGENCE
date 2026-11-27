"""Build the x64 standalone, portable ZIP, self-contained server and per-user setup."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "DRAGONHYDRA-OMNI"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def archive(folder, destination):
    with zipfile.ZipFile(destination,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(folder.rglob("*")):
            if file.is_file():
                z.write(file,file.relative_to(folder.parent))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(exist_ok=True,parents=True)
    out.mkdir(exist_ok=True,parents=True)
    def freeze(name, src, data):
        command = [sys.executable,"-m","PyInstaller","--clean","--noconfirm","--onefile","--windowed",
                   "--paths",str(ROOT),"--name",name,"--distpath",str(out),"--workpath",str(work/"build"),
                   "--specpath",str(work),"--noupx"]
        for folder,target in data:
            command.extend(["--add-data",str(folder)+";"+target])
        subprocess.run(command+[str(src)],cwd=ROOT,check=True)
    freeze(NAME,ROOT/"tools/windows_entry.py",[(ROOT/"dragonhydra/assets","dragonhydra/assets"),
           (ROOT/"dragonhydra/ui","dragonhydra/ui"),(ROOT/"docs/playground","dragonhydra/playground")])
    folder = work/"portable"/NAME
    folder.mkdir(exist_ok=True,parents=True)
    shutil.copy2(out/(NAME+".exe"),folder)
    shutil.copy2(ROOT/"WINDOWS-GUIDE.md",folder)
    shutil.copy2(Path(sys.base_prefix)/"LICENSE.txt",folder/"PYTHON-LICENSE.txt")
    # The bootloader is distributed under the PyInstaller exception.
    from importlib.metadata import distribution
    pkg = distribution("pyinstaller")
    license_file = next(f for f in pkg.files if f.name=="COPYING.txt")
    shutil.copy2(pkg.locate_file(license_file),folder/"PYINSTALLER-COPYING.txt")
    hashes={f.name:digest(f) for f in folder.iterdir() if f.is_file() and f.name!="FILES-SHA256.json"}
    (folder/"FILES-SHA256.json").write_text(json.dumps(hashes,indent=2))
    portable = out/(NAME+"-Windows-Portable.zip")
    archive(folder,portable)
    payload=work/"installer_payload"
    payload.mkdir(exist_ok=True)
    shutil.copy2(portable,payload/"portable.zip")
    (payload/"portable.sha256").write_text(digest(portable))
    freeze(NAME+"-Setup",ROOT/"tools/installer.py",[(payload,"installer_payload")])
    web = work/"web"/(NAME+"-WebServer")
    web.mkdir(exist_ok=True,parents=True)
    shutil.copy2(out/(NAME+".exe"),web/"START-DRAGONHYDRA-WEB.exe")
    shutil.copy2(ROOT/"WEB-SERVER-GUIDE.md",web)
    for f in folder.glob("*txt"):
        shutil.copy2(f,web)
    archive(web,out/(NAME+"-WebServer-Portable.zip"))


if __name__=="__main__":
    main()

