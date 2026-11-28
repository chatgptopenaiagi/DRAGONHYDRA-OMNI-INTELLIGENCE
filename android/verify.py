"""Acceptance runner for an explicitly selected, fresh English-language disposable AVD."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import xml.etree.ElementTree as ET

APP = "io.github.chatgptopenaiagi.omnicommunity"
TEST = APP + ".acceptance"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--serial", required=True)
parser.add_argument("--adb-port", type=int, required=True)
parser.add_argument("--apk", type=Path, required=True)
parser.add_argument("--test-apk", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--connected", action="store_true")
args = parser.parse_args()
if not re.fullmatch(r"emulator-\d+", args.serial):
    parser.error("Choose a disposable emulator by its explicit serial")
args.out.mkdir(parents=True, exist_ok=True)


def adb(*parts):
    command = ["adb", "-P", str(args.adb_port), "-s", args.serial, *map(str, parts)]
    return subprocess.check_output(command, encoding="utf-8", errors="replace", timeout=240)


def sh(*parts):
    return adb("shell", *parts)


def stage(name):
    output = sh("am", "instrument", "-w", "-e", "stage", name, TEST + "/.Acceptance")
    (args.out / (name + ".log")).write_text(output, encoding="utf-8")
    match = re.search(r"^INSTRUMENTATION_RESULT: report=(.*)$", output, re.M)
    if not match or "INSTRUMENTATION_CODE: -1" not in output:
        raise RuntimeError(output)
    return json.loads(match[1])


def tree():
    sh("uiautomator", "dump", "/sdcard/omni-qa-window.xml")
    return list(ET.fromstring(sh("cat", "/sdcard/omni-qa-window.xml")).iter("node"))


def find(title, attempts=5):
    last = []
    for _ in range(attempts):
        last = tree()
        labels={node.get("text","") for node in last}
        if "System UI isn't responding" in labels:
            wait=next((node for node in last if node.get("resource-id")=="android:id/aerr_wait"),None)
            if wait is not None:
                x1,y1,x2,y2=map(int,re.findall(r"\d+",wait.get("bounds")))
                sh("input","tap",str((x1+x2)//2),str((y1+y2)//2))
                continue
        for node in last:
            if title.casefold() in [node.get(k, "").casefold() for k in ("text", "content-desc")]:
                return node
        time.sleep(.3)
    labels = [node.get("text") or node.get("content-desc") for node in last]
    raise RuntimeError(f"Missing {title!r} in {list(filter(None, labels))}")


def tap(title):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", find(title).get("bounds")))
    sh("input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))


def screenshot(name):
    path = "/sdcard/omni-qa-" + name + ".png"
    sh("screencap", "-p", path)
    adb("pull", path, args.out / (name + ".png"))


def launch():
    return sh("am", "start", "-W", "-n", APP + "/.MainActivity")


def airplane(enabled):
    sh("cmd", "connectivity", "airplane-mode", "enable" if enabled else "disable")
    sh("svc", "wifi", "disable" if enabled else "enable")
    sh("svc", "data", "disable" if enabled else "enable")
    actual = sh("cmd", "connectivity", "airplane-mode").strip()
    assert actual == ("enabled" if enabled else "disabled"), actual


def documents():
    fixture = "omni-qa-fixtures.csv"
    content = "date,league,season,home,away,hg,ag\n2001-02-03,Document QA,trial,QA Albion,QA United,2,1\n"
    path = args.out / fixture
    path.write_text(content, encoding="utf-8")
    adb("push", path, "/sdcard/Download/" + fixture)
    sh("am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
       "-d", "file:///sdcard/Download/" + fixture)
    launch()
    tap("Explore match results")
    tap("Import match CSV or JSON")
    tap("Show roots")
    tap("Downloads")
    tap(fixture)
    find("Import complete")
    find("1 new matches. Existing identical results were skipped.")
    tap("OK")
    tap("Missions")
    tap("Q01  Global Football Intelligence")
    tap("Open saved report")
    tap("Q01  Global Football Intelligence")
    tap("Export report JSON")
    tap("Save")
    find("Report exported")
    raw = sh("cat", "/sdcard/Download/omni-research.json")
    report = json.loads(raw)
    assert report["mission"] == "Q01" and report["scope"]["matches"] > 500
    return {"csv_imported_via_picker": True, "report_json_exported_via_picker": True}


def main():
    installed = sh("pm", "list", "packages", APP).splitlines()
    if any("package:" + package in installed for package in (APP, TEST)):
        raise RuntimeError("Use a fresh AVD without the app or its acceptance package")
    airplane(True)
    for artifact in [args.apk, args.test_apk]:
        assert "Success" in adb("install", artifact)
    sh("wm", "dismiss-keyguard")
    cold = launch()
    assert "Status: ok" in cold
    find("Average goals by league")
    screenshot("phone")
    memory = sh("dumpsys", "meminfo", "-s", APP)
    result = {
        "apk_bytes": args.apk.stat().st_size,
        "apk_sha256": hashlib.sha256(args.apk.read_bytes()).hexdigest(),
        "api": sh("getprop", "ro.build.version.sdk").strip(),
        "abi": sh("getprop", "ro.product.cpu.abi").strip(),
        "cold_activity_ms": int(re.search(r"TotalTime:\s*(\d+)", cold)[1]),
        "idle_total_pss_kib": int(re.search(r"TOTAL PSS:\s*(\d+)", memory)[1]),
        "phone_size": sh("wm", "size").strip(),
        "phone_density": sh("wm", "density").strip(),
        "offline": stage("offline"),
    }
    result["persistence"] = stage("persist")
    result["documents"] = documents()
    assert "Success" in adb("install", "-r", args.apk)
    result["same_version_update"] = stage("persist")
    sh("wm", "size", "1600x1200")
    sh("wm", "density", "210")
    try:
        result["tablet"] = stage("tablet")
        launch()
        find("Average goals by league")
        screenshot("tablet")
    finally:
        sh("wm", "size", "reset")
        sh("wm", "density", "reset")
    if args.connected:
        airplane(False)
        time.sleep(4)
        result["connected"] = stage("online")
    for package in [TEST, APP]:
        assert "Success" in adb("uninstall", package)
    result["uninstall"] = True
    (args.out / "android-results.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
