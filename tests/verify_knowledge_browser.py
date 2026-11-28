"""Exercise the delivered offline knowledge UI with desktop and mobile viewports."""
import argparse
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

def exercise(page,url):
    network=[]
    page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http://","https://")) else None)
    start=time.perf_counter()
    page.goto(url,timeout=90000)
    page.wait_for_function("document.querySelector('#status').textContent!=='Opening the offline scientific notebook…'",timeout=100000)
    state=page.locator("#status")
    assert state.inner_text()=="Notebook ready",state.inner_text()
    seconds=time.perf_counter()-start
    def done():
        page.wait_for_function("!active",timeout=160000)
        assert state.inner_text()=="Notebook ready",state.inner_text()
    assert page.locator("#engines button").count()==5
    page.get_by_role("button",name="K05 · Hypothesis laboratory").click()
    page.click("#propose");done();assert json.loads(page.locator("#plan").inner_text())["method"]=="co2"
    page.click("#execute");done();out=json.loads(page.locator("#result").inner_text())["report"]
    assert out["sample_size"]==40 and out["effect_size"]>60
    page.click("#execute");done();assert json.loads(page.locator("#result").inner_text())["cached"]
    with page.expect_download() as d:page.click("#export")
    assert json.loads(Path(d.value.path()).read_text(encoding="utf-8"))["fingerprint"]==out["fingerprint"]
    page.click("[data-key=K03]");assert "INSUFFICIENT EVIDENCE" in page.locator("#comparison").inner_text()
    page.click("[data-key=K02]");page.click("#evolve");done();assert page.locator("#chart meter").count()>=8
    page.click("[data-key=K04]");page.click("#receipt");done()
    page.reload();page.wait_for_function("document.querySelector('#status').textContent==='Notebook ready'",timeout=100000)
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    if url.startswith("file:"):assert not network,network
    return dict(startup_seconds=seconds,noop_duplicate=True,co2_sample=40,co2_effect=out["effect_size"],evolution=True,export=True,reloaded=True)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--browser");ap.add_argument("--url",default=(Path(__file__).resolve().parents[1]/"docs/playground/knowledge.html").as_uri());args=ap.parse_args()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=args.browser)
        print(json.dumps({size:exercise(b.new_page(viewport={"width":width,"height":830}),args.url) for size,width in [("desktop",1240),("mobile",390)]},indent=2),flush=True)
        b.close()
