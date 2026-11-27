"""Run with playwright installed and a Chromium browser. Scratch data is isolated."""
import argparse
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    entry = ROOT / "docs" / "playground" / "index.html"
    with sqlite3.connect((ROOT / "dragonhydra" / "assets" / "sports.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        matches, goals = db.execute("select count(*),sum(hg+ag) from matches").fetchone()
        expected = db.execute("select count(*) from matches where home=? or away=?", ("Manchester United",) * 2).fetchone()[0]
    url = args.url or entry.as_uri()
    artifacts = Path(args.scratch).resolve()
    artifacts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=artifacts) as scratch, sync_playwright() as pw:
        options = dict(headless=True, viewport={"width": 1440, "height": 960}, accept_downloads=True)
        if args.browser:
            options["executable_path"] = args.browser
        context = pw.chromium.launch_persistent_context(Path(scratch) / "profile", **options)
        errors = []
        p = context.pages[0]
        p.on("pageerror", lambda exc: errors.append(str(exc)))
        p.goto(url)
        expect(p.locator("#page-title")).to_have_text("Research desk")
        expect(p.locator("#metrics")).to_contain_text(f"{matches:,}")
        expect(p.locator("#metrics")).to_contain_text(f"{goals:,}")
        if args.screenshot:
            p.screenshot(path=args.screenshot, full_page=True)
        p.click("#chart-outcomes")
        assert p.locator("#chart button").count() == 3
        p.locator("#chart button").nth(1).click()
        expect(p.locator("#chart-detail")).to_contain_text("Draw")
        p.click('[data-page="results"]')
        p.fill("#search", "Manchester United")
        expect(p.locator("#result-count")).to_contain_text(f"{expected:,} matching")
        p.click("#next")
        expect(p.locator("#pagenum")).to_contain_text("Page 2")
        p.select_option("#team-a", "Manchester United")
        expect(p.locator("#team-stats tbody tr").first.locator("td").nth(1)).to_have_text(str(expected))
        p.locator("#result-rows button").first.click()
        expect(p.locator("#source-detail")).to_contain_text("SHA-256")
        assert p.locator("#source-detail a").get_attribute("href").startswith("https://")
        p.click('[data-page="tools"]')
        p.click("#converter button")
        expect(p.locator("#converted")).to_contain_text("40.00%")
        p.select_option("#odds-format", "fractional")
        p.fill("#odds-value", "3/2")
        p.click("#converter button")
        expect(p.locator("#converted")).to_contain_text("+150")
        p.click("#probability-form button")
        expect(p.locator("#probability-out")).to_contain_text("40.00%")
        for element, price in zip(p.locator(".odds-b").all(), ["2.25", "3.0", "3.5"]):
            element.fill(price)
        p.click("#market-form button")
        expect(p.locator("#market-out")).to_contain_text("Input B overround")
        p.click('[data-page="missions"]')
        ids = [o.get_attribute("value") for o in p.locator("#mission option").all()]
        assert ids == [f"Q{i:02}" for i in range(1, 21)]
        for ident in ids:
            p.select_option("#mission", ident)
            p.click("#run")
            expect(p.locator("#report h3").first).to_contain_text(ident)
            if ident == "Q03":
                expect(p.locator("#report")).to_contain_text("Best decimal odds")
            elif ident == "Q13":
                expect(p.locator("#report")).to_contain_text("League frequencies")
            elif ident == "Q18":
                expect(p.locator("#report")).to_contain_text("No news corpus")
        p.click("#save-report")
        with p.expect_download() as dl:
            p.click("#export-report")
        report = json.loads(dl.value.path().read_text(encoding="utf8"))
        assert report["matches"] == matches and sum(s["matches"] for s in report["source_documents"]) == matches
        assert report["mission"] == "Q20" and report["bookmarked"]
        p.click('[data-page="notebook"]')
        expect(p.locator(".history-item")).to_have_count(20)
        p.check("#only-bookmarks")
        expect(p.locator(".history-item")).to_have_count(1)
        p.reload()
        expect(p.locator(".history-item")).to_have_count(20)
        sample = b'date,league,season,home,away,hg,ag\n2001-01-01,Test,2001,"A, club",B,2,1\n'
        def upload(name, data, result):
            p.locator("#import-file").set_input_files({"name": name, "mimeType": "text/plain", "buffer": data})
            p.click("#import")
            expect(p.locator("#import-status")).to_contain_text(result)
        upload("sample.csv", sample, "1 imported")
        upload("sample.csv", sample, "1 duplicate")
        upload("conflict.csv", sample.replace(b",2,1", b",3,1"), "Conflicting existing fixture")
        extra = dict(date="2001-01-03",league="Test",season="2001",home="B",away="A, club",hg=0,ag=1)
        upload("sample.json", json.dumps([extra]).encode(), "1 imported")
        upload("bad.json", json.dumps([dict(extra,date="2001-02-30")]).encode(), "use a real date")
        p.reload()
        p.select_option("#league", "Test")
        p.click('[data-page="results"]')
        expect(p.locator("#result-count")).to_contain_text("2 matching")
        p.select_option("#league", "")
        p.click('[data-page="overview"]')
        p.locator("#feed-panel summary").click()
        context.set_offline(True)
        p.click("#collect")
        expect(p.locator("#feed-status")).to_contain_text("Matchday unavailable")
        p.click('[data-page="missions"]')
        p.select_option("#mission","Q20")
        p.click("#run")
        expect(p.locator("#report")).to_contain_text("No connected observation")
        context.set_offline(False)
        connected = "Skipped"
        if args.connected:
            p.click('[data-page="overview"]')
            p.click("#collect")
            p.wait_for_function("!document.querySelector('#collect').disabled", timeout=15000)
            connected = p.locator("#feed-status").inner_text()
            assert p.locator(".feed-row").count() > 0, connected
        for width, height in [(390,844),(820,1180),(1440,960)]:
            p.set_viewport_size({"width":width,"height":height})
            for name in ["overview","results","missions","tools","notebook"]:
                p.click('[data-page="'+name+'"]')
                assert p.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), (width,name)
        assert not errors, errors
        context.close()
    print(json.dumps({"entry": url if args.url else "file://", "missions": len(ids), "historical_matches":matches,
                      "archive_goals":goals,"market_conversion":True,"csv_json_import":True,"persistent_reports":True,
                      "source_inspection":True,"offline":True,"viewports":[390,820,1440],"connected":connected}, ensure_ascii=True))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--browser", help="Path to an installed Chromium executable")
    parser.add_argument("--scratch", required=True)
    parser.add_argument("--url")
    parser.add_argument("--screenshot")
    parser.add_argument("--connected", action="store_true")
    run(parser.parse_args())
