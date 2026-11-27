"""Run against either the source checkout or the installed public wheel."""
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from dragonhydra import MISSIONS, calculate_market, connect, history, import_results, run_mission, save_quote, sources, status
from dragonhydra.mission_stats import poisson, ratings, summarize, wilson
from dragonhydra.network import collect, interpret
from dragonhydra.season_models import fit, predict, score

VECTORS = Path(__file__).with_name("market-vectors.json")


class Community(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"étude spaces"/"memory.db"

    def test_inherited_math_vectors(self):
        for row in json.loads(VECTORS.read_text(encoding="utf-8")):
            with self.subTest(case=row["id"]):
                if row["valid"]:
                    r = calculate_market(row["body"])
                    self.assertAlmostEqual(sum(float(v["normalized"]) for v in r["outcomes"].values()),1)
                else:
                    with self.assertRaises(ValueError):
                        calculate_market(row["body"])
        r = calculate_market({"market":"1X2","prices":{"home":"2","draw":"3","away":"4"}})
        self.assertAlmostEqual(float(r["overround"]),1/12)
        self.assertAlmostEqual(float(r["theoretical_margin"]),1/13)

    def test_deterministic_tools(self):
        # Mission 010 regression cases, including away-team perspective.
        row=("2025-09-08","Home","Away",3,1,{})
        s=summarize([row],"Away")
        self.assertEqual((s["losses"],s["goals_for"],s["both_score"],s["over_2_5"]),(1,1,1,1))
        p=poisson(1.5,1.5)
        self.assertAlmostEqual(sum(p.values()),1,places=12)
        self.assertAlmostEqual(p["home"],p["away"],places=12)
        self.assertEqual(poisson(0,0)["draw"],1)
        self.assertEqual(ratings([row]),{"home":1510.,"away":1490.})
        self.assertLess(wilson(5,10)[0],.5)
        self.assertGreater(wilson(5,10)[1],.5)

    def test_frozen_model_predictions(self):
        data=[("2020-01-01","A","B",2,1,None),("2020-01-08","B","A",0,0,None)]
        model=fit(data)
        values=predict(model,"Unseen","B",["frequency","poisson","elo"])
        for v in values.values():
            self.assertAlmostEqual(sum(v),1)
        measures=score(data,model,["frequency","elo","poisson"])
        self.assertAlmostEqual(measures["uniform"]["brier"],2/3)
        self.assertTrue(all(0<=v["top_label_ece_10_bins"]<=1 for v in measures.values()))
        zero=fit([("2021-01-01","A","B",0,0,None)])
        self.assertEqual(predict(zero,"A","B",["poisson"])["poisson"],[0,1,0])
        self.assertAlmostEqual(sum(poisson(1050,1100).values()),1)

    def test_archive(self):
        with connect(self.path) as db:
            self.assertEqual(db.execute("PRAGMA archive.integrity_check").fetchone()[0],"ok")
            self.assertEqual(status(db)["matches"],12513)
            self.assertEqual(len(sources(db)),35)
            self.assertEqual(tuple(db.execute("SELECT sum(hg+ag),sum(hg>ag),sum(hg=ag),sum(ag>hg) FROM games").fetchone()),(35084,5408,3168,3937))
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("UPDATE archive.matches SET hg=0")

    def test_import_atomic_and_aliases(self):
        with connect(self.path) as db:
            row = dict(db.execute("SELECT m.date,m.league,m.season,n.source_home AS home,n.source_away AS away,m.hg,m.ag FROM archive.matches m JOIN archive.match_names n ON n.match_id=m.id WHERE m.home!=n.source_home LIMIT 1").fetchone())
            self.assertEqual(import_results(db,"r.json",json.dumps([row]).encode())["duplicates"],1)
            data = b"date,league,season,home,away,hg,ag\n2025-07-01,Local,2025,A,B,2,1"
            self.assertEqual(import_results(db,"x.csv",data)["added"],1)
            self.assertEqual(import_results(db,"x.csv",data)["duplicates"],1)
            conflict = data.replace(b"A,B,2,1", b"C,D,1,0\n2025-07-01,Local,2025,A,B,0,0")
            with self.assertRaises(ValueError):
                import_results(db,"other.csv",conflict)
            self.assertEqual(status(db)["imported_results"],1)

    def test_quote_research(self):
        with connect(self.path) as db:
            for book,at,prices in [("A","10:00",["2","3","4"]),("A","11:00",["2.1","3","4"]),("B","11:00",["2","3.3","4"])]:
                save_quote(db,"example",book,"2024-02-03T"+at+":00Z","Synthetic scenario",prices)
            r=run_mission(db,"Q03")
            self.assertEqual(r["findings"]["highest_decimal"]["draw"],"3.3")
            self.assertEqual(run_mission(db,"Q07")["findings"]["market"]["schema"],"dh.market/1")
            # Latest book with more than one price observation.
            save_quote(db,"example","A","2024-02-03T12:00:00Z","Synthetic",["2.2","3","4"])
            self.assertEqual(float(run_mission(db,"Q06")["findings"]["decimal_price_change"]["home"]),.1)

    def test_twenty_missions_persistence_and_scope(self):
        with patch("dragonhydra.network.download",side_effect=AssertionError("unexpected network")),connect(self.path) as db:
            self.assertEqual(len(MISSIONS),20)
            for key in MISSIONS:
                r=run_mission(db,key)
                self.assertEqual(r["mission"],key)
                self.assertTrue(r["evidence"])
            r=run_mission(db,"Q20",league="Bundesliga")
            self.assertEqual([x["league"] for x in r["findings"]["league_comparison"]],["Bundesliga"])
            b=run_mission(db,"Q13",league="Premier League",persist=False)
            fold=b["findings"]["out_of_sample_evaluation"]
            self.assertLess(fold["train_end"],fold["holdout_start"])
            self.assertEqual(len(b["evidence"]),2)
            self.assertEqual(fold["holdout_matches"],380)
        with connect(self.path) as db:
            self.assertEqual(len(history(db)),21)

    def test_provider_gaps(self):
        with patch("dragonhydra.network.download",side_effect=TimeoutError("fixture timeout")):
            self.assertIn("timeout",collect("football")["gap"])
        with patch("dragonhydra.network.download",return_value=b'{"events":[]}'):
            self.assertEqual(collect("basketball")["observations"],[])

    def test_interpretation_protocols(self):
        calls=[]
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                calls.append((self.path,payload["model"]))
                message={"content":"Synthetic interpretation"}
                body={"message":message} if self.path=="/api/chat" else {"choices":[{"message":message}]}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())
        with HTTPServer(("127.0.0.1",0),Receiver) as service:
            thread=Thread(target=service.serve_forever,daemon=True)
            thread.start()
            try:
                for style in ("compatible","ollama"):
                    base=f"http://127.0.0.1:{service.server_port}"+("/v1" if style=="compatible" else "")
                    self.assertEqual(interpret({"scope":"synthetic"},base,"test",style)["classification"],"AI interpretation")
            finally:
                service.shutdown()
                thread.join()
        self.assertEqual(calls,[("/v1/chat/completions","test"),("/api/chat","test")])


if __name__=="__main__":
    unittest.main()

