"""Exercise actual release files. Use a new writable acceptance directory per run."""
import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from urllib.request import Request,urlopen
import zipfile


def serve(exe, root):
    root.mkdir(parents=True,exist_ok=True)
    ready=root/"ready"
    tmp=root/"temp"
    tmp.mkdir(exist_ok=True)
    env=dict(os.environ,DRAGONHYDRA_HOME=str(root/"research"),TEMP=str(tmp),TMP=str(tmp))
    started=time.monotonic()
    proc=subprocess.Popen([str(exe),"dashboard","--no-browser","--port","0","--ready-file",str(ready)],cwd=root,env=env)
    try:
        for _ in range(300):
            if ready.is_file() and ready.stat().st_size: break
            if proc.poll() is not None: raise RuntimeError("Application exited at startup")
            time.sleep(.1)
        elapsed=round((time.monotonic()-started)*1000)
        url=ready.read_text()
        def get(path):
            with urlopen(url+path,timeout=15) as res:return res.read()
        token=re.search(rb'name="session" content="([^"]+)"',get("")).group(1).decode()
        def post(path,body):
            req=Request(url+"api/"+path,json.dumps(body).encode(),{"X-DH-Session":token,"Content-Type":"application/json"})
            with urlopen(req,timeout=30) as response:return json.load(response)
        assert json.loads(get("api/state"))["status"]["matches"]==12513
        assert b"DRAGONHYDRA" in get("lab/")
        assert len(get("lab/data.js"))>900000
        data=b"date,league,season,home,away,hg,ag\n2025-01-01,Synthetic,2025,A,B,1,0"
        assert post("import",{"name":"test.csv","data":base64.b64encode(data).decode()})["added"]==1
        report=post("run",{"mission":"Q20"})
        assert report["historical_matches"]==12514
        assert json.loads(get("api/report/"+str(report["report_id"])))["mission"]=="Q20"
        assert len(json.loads(get("api/state"))["missions"])==50
        assert b"Scientific Strategy Laboratory" in get("lab/science.html")
        scientific=post("run",{"mission":"S09"})
        assert scientific["sample_size"]==17992
        assert scientific["findings"]["home_clean_sheets"]>=1
        assert b"Universal Knowledge Evolution" in get("lab/knowledge.html")
        assert post("run",{"mission":"K04"})["findings"]["instruments"]==50
        post("stop",{})
        assert proc.wait(timeout=20)==0
        return {"started":True,"startup_ms":elapsed,"original_matches":12513,"added":1,"saved_and_loaded":"Q20","scientific_run":"S09","scientific_memory":"K04","stopped":True}
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(timeout=10)


def verify(assets, root, normal_registration=False):
    root.mkdir(exist_ok=False,parents=True)
    result={}
    for name, pattern in [("portable","Windows-Portable"),("web","WebServer-Portable")]:
        with zipfile.ZipFile(assets/("DRAGONHYDRA-OMNI-"+pattern+".zip")) as z:
            z.extractall(root/name)
        result[name]=serve(next((root/name).rglob("*.exe")),root/(name+" user é"))
    result["standalone"]=serve(assets/"DRAGONHYDRA-OMNI.exe",root/"standalone user")
    target=root/"Applications été"/"Research Notebook"
    installer=assets/"DRAGONHYDRA-OMNI-Setup.exe"
    import ctypes
    import winreg
    is_admin=bool(ctypes.windll.shell32.IsUserAnAdmin())
    key=r"Software\Microsoft\Windows\CurrentVersion\Uninstall\DRAGONHYDRA-OMNI-Community"
    args=[str(installer),"--silent","--target",str(target)]
    if normal_registration:
        if is_admin:
            raise RuntimeError("Use a disposable standard account for normal registration acceptance")
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key):
                raise RuntimeError("A current-user product registration already exists")
        except FileNotFoundError:
            pass
    else:
        args.append("--isolated-registration")
    receipt=root/"receipt.json"
    subprocess.run(args+["--receipt",str(receipt)],check=True,timeout=90)
    install=json.loads(receipt.read_text())["result"]
    assert install["status"]=="INSTALLED"
    shortcut=Path(install["shortcut"])
    assert shortcut.is_file()
    shell=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    command="$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:DH_QA_LINK);[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);Write-Output $s.TargetPath"
    dest=subprocess.check_output([str(shell),"-NoProfile","-Command",command],env=dict(os.environ,DH_QA_LINK=str(shortcut)),encoding="utf-8").strip()
    assert Path(dest).resolve()==(target/"DRAGONHYDRA-OMNI.exe").resolve(), "Start-menu shortcut points to a different path"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,install["registration_key"]) as registration:
        assert Path(winreg.QueryValueEx(registration,"InstallLocation")[0]).resolve()==target.resolve()
    result["installed"]=serve(target/"DRAGONHYDRA-OMNI.exe",root/"installed user")
    keep=target/"my-notes.txt"
    keep.write_text("preserve")
    subprocess.run(args+["--uninstall","--receipt",str(receipt)],check=True,timeout=90)
    assert json.loads(receipt.read_text())["result"]["status"]=="UNINSTALLED"
    assert keep.read_text()=="preserve" and not (target/"DRAGONHYDRA-OMNI.exe").exists()
    assert not shortcut.exists()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,install["registration_key"]):
            raise AssertionError("Uninstall left a registry entry")
    except FileNotFoundError:
        pass
    result["uninstall"]="removed registered program and preserved unrelated file"
    result["administrator_token"]=is_admin
    result["normal_registration"]=normal_registration
    result["shortcut_and_hkcu_install_uninstall_verified"]=True
    result["assets"]={}
    for name in ("DRAGONHYDRA-OMNI.exe","DRAGONHYDRA-OMNI-Setup.exe","DRAGONHYDRA-OMNI-Windows-Portable.zip","DRAGONHYDRA-OMNI-WebServer-Portable.zip"):
        path=assets/name
        with path.open("rb") as f:
            result["assets"][name]={"bytes":path.stat().st_size,"sha256":hashlib.file_digest(f,"sha256").hexdigest()}
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("assets",type=Path)
    p.add_argument("work",type=Path)
    p.add_argument("--normal-registration",action="store_true",help="Verify the actual HKCU product key in a disposable standard account")
    a=p.parse_args()
    print(json.dumps(verify(a.assets.resolve(),a.work.resolve(),a.normal_registration),indent=2))

