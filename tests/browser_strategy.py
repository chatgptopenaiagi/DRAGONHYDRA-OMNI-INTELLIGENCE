"""Exercise offline CPython/WebAssembly, local persistence, export and cancellation."""
import argparse
import json
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

def verify(browser,url,out):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=browser,headless=True)
        ctx=b.new_context(accept_downloads=True)
        p=ctx.new_page()
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(url,wait_until="load",timeout=60000)
        expect(p.locator("#instrument option")).to_have_count(25)
        p.click("#execute")
        p.wait_for_function("document.querySelector('#status').textContent==='Research complete.' || (!document.querySelector('#execute').disabled && document.querySelector('#status').textContent.length>0)",timeout=120000)
        assert p.locator("#status").inner_text()=="Research complete.",p.locator("#status").inner_text()
        with p.expect_download() as dl:p.click("#export")
        report=json.loads(dl.value.path().read_text(encoding="utf-8"))
        assert report["findings"]["periods"]["test"]["qualifying"]["successes"]==253,report
        p.reload()
        p.click("#history")
        expect(p.locator("#history-list button")).to_have_count(1)
        p.locator("#history-list button").first.click()
        expect(p.locator("#provenance")).to_contain_text("Saved experiment")
        p.set_viewport_size({"width":390,"height":844})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        p.select_option("#instrument","S02")
        p.click("#execute")
        expect(p.locator("#status")).to_have_text("Research complete.",timeout=90000)
        expect(p.locator("#results")).to_contain_text("break_even")
        p.click("#all");p.click("#stop")
        expect(p.locator("#status")).to_contain_text("stopped")
        assert not errors,errors
        if out:p.screenshot(path=out,full_page=True)
        b.close()
        print(json.dumps(dict(file_protocol=url.startswith("file:"),instruments=25,heldout_successes=253,export=True,history=True,width=390,cancellation=True)))

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--browser");ap.add_argument("--url");ap.add_argument("--screenshot")
    args=ap.parse_args()
    verify(args.browser,args.url or (Path(__file__).resolve().parents[1]/"docs/playground/science.html").as_uri(),args.screenshot)

