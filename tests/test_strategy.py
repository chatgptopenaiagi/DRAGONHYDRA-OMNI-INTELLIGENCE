"""Acceptance contracts. Historical archive experiments and synthetic vectors stay distinct."""
import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dragonhydra import INSTRUMENTS,STRATEGIES,connect,import_observations,run_strategy
from dragonhydra.strategy_goals import DEFAULT,features,filters,fixture_key,study
from dragonhydra.strategy_lab import execute
from dragonhydra.strategy_store import inputs,initialize
from dragonhydra.strategy_markets import math_study,quotes
from dragonhydra.strategy_lab import risk_example

def quote(fid="fixture",time="09:00",book="A",market="1X2",prices=None,**extra):
    return dict(kind="quote",fixture=fid,provider=book,source="One aggregator",reference="Synthetic archive entry",
                observed="2024-08-01T"+time+":00Z",collected="2024-08-03T00:00:00Z",kickoff="2024-08-01T12:00:00Z",
                settlement="regulation",market=market,prices=prices or {"home":2,"draw":3,"away":4},phase="prematch")|extra


class Scientific(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.ctx=connect(Path(cls.tmp.name)/"notebook.db")
        cls.db=cls.ctx.__enter__()
        cls.games,cls.cup,_,cls.evidence=inputs(cls.db)
    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None,None,None)
        cls.tmp.cleanup()
    def run_id(self,sid,records=(),params=None):
        return execute(sid,self.games,self.cup,records,params)[0]
    def test_S01(self):
        rows=[(f"2023-01-{i:02d}","L","2023","A","B",1,1,1) for i in range(1,7)]
        rows.append(("2023-01-06","L","2023","A","C",8,0,1))
        f=list(features(rows))
        self.assertEqual(f[-1]["season_counts"][0],5)
        self.assertEqual(filters(f[1],DEFAULT)[1]["B"],"UNKNOWN")
        self.assertEqual(filters(f[-2],DEFAULT)[0],"PASS")
        self.assertTrue(all(r["date"]<f[-2]["cutoff"] for r in f[-2]["recent"][0]))
        a,observations=study(rows,{}, {},True)
        self.assertEqual(observations[-2]["filters"]["D"],"UNKNOWN")
        self.assertEqual(observations[-2]["recent"][0][0]["gf"],1)
        self.assertEqual(a["overall"]["qualifying"]["successes"],1)
        with self.assertRaises(ValueError):study(rows,{},{"min_h2h":1})
    def test_S02(self):
        for fmt,ds in [("decimal",[2,3]),("american",["+100","+200"]),("fractional",["1/1","2/1"])]:
            f=math_study("S02",dict(format=fmt,odds=ds,p=.5,interval=[.4,.6]))
            self.assertEqual(f["ev"],0)
            self.assertAlmostEqual(sum(float(x["normalized"]) for x in f["market"]["outcomes"].values()),1)
    def test_S03(self):
        records=[quote(),quote(book="B"),quote(book="C",settlement="qualification")]
        f=self.run_id("S03",records)["findings"]
        self.assertEqual(f["n"],1);self.assertEqual(f["source_count"],1)
        self.assertEqual(f["comparisons"][0]["providers"],["A","B"])
        with self.assertRaises(ValueError):quotes([quote(time="12:00")])
    def test_S04(self):
        first=quote(prices=dict(home=2.2,draw=3,away=4))
        self.assertEqual(self.run_id("S04",[first,quote(time="11:00")])["sample_size"],0)
        f=self.run_id("S04",[first,quote(time="11:00",role="closing",closing_reference="Final market bulletin")])["findings"]
        self.assertAlmostEqual(next(x for x in f["comparisons"] if x["selection"]=="home")["price_clv"],.1)
    def test_S05(self):
        f=self.run_id("S05")["findings"]
        self.assertEqual(f["strength"]["test"]["n"],1732)
        self.assertLess(f["strength_plus_last_five"]["test"]["brier"],.26)
    def test_S06(self):
        r=self.run_id("S06",[dict(kind="manager",reference="Synthetic appointment",team="Arsenal FC",league="Premier League",effective="2023-11-01")])
        if r["sample_size"]==0:
            r=self.run_id("S06",[dict(kind="manager",reference="Synthetic appointment",team="Manchester United",league="Premier League",effective="2023-11-01")])
        self.assertEqual(r["sample_size"],1)
        self.assertIn("difference_in_differences",r["findings"]["comparisons"][0])
    def test_S07(self):
        g=next(g for g in self.cup if "Group" not in g["stage"])
        q=quote("statsbomb:"+g["id"],observed=g["date"]+"T01:00:00Z",kickoff=g["date"]+"T12:00:00Z")
        self.assertEqual(self.run_id("S07",[q])["sample_size"],1)
    def test_S08(self):
        row=self.games[-1];q=quote(fixture_key(row),market="total",prices={"over":2,"under":2},line=2.5,observed=row[0]+"T09:00:00Z",kickoff=row[0]+"T12:00:00Z",collected="2026-01-01T00:00:00Z")
        f=self.run_id("S08",[q])["findings"]
        self.assertEqual(f["calibration"][0]["brier"],.25)
        self.assertEqual(f["positive"]["n"],17991)
    def test_S09(self):
        f=self.run_id("S09")["findings"]
        self.assertEqual(f["home_clean_sheets"]+f["away_scored"],len(self.games))
        self.assertTrue(-1<=f["goal_correlation"]<=1)
    def test_S10(self):
        f=self.run_id("S10")["findings"]
        self.assertTrue(f["records"])
        self.assertTrue(all(r["n"]>=2 and r["fouls"]>0 for r in f["records"]))
    def test_S11(self):
        r=self.run_id("S11",[dict(kind="rule",rule="Synthetic date boundary",league="Ligue 1",effective="2022-10-01",reference="Synthetic")])
        self.assertEqual(r["sample_size"],1)
        self.assertGreater(r["findings"]["comparisons"][0]["after"]["n"],0)
    def test_S12(self):
        f=self.run_id("S12")["findings"]
        self.assertGreater(f["short_rest_count"],0);self.assertEqual(f["weather_matches"],0)
        self.assertGreater(f["models"]["league_plus_rest"]["test"]["n"],1000)
    def test_S13(self):
        for side in ("home","away"):
            f=math_study("S13",{"side":side})
            self.assertEqual(f["regulation_time_states"],{side:"win","draw":"refund",("home" if side=="away" else "away"):"loss"})
    def test_S14(self):
        for side in ("home","away"):
            f=math_study("S14",{"side":side})
            self.assertEqual(f["regulation_time_states"],{side:"win","draw":"win",("home" if side=="away" else "away"):"loss"})
        with self.assertRaises(ValueError):math_study("S14",{"side":"home or away"})
    def test_S15(self):
        f=math_study("S15",{})
        self.assertAlmostEqual(f["hold_value"],.4*2.96);self.assertAlmostEqual(f["cashout_after_cost"],1.07)
    def test_S16(self):
        params=dict(odds=[2,2],probabilities=[.5,.5],system=2,independent=False)
        with self.assertRaises(ValueError):math_study("S16",params)
        f=math_study("S16",params|dict(state_probabilities=[.5,0,0,.5]))
        self.assertAlmostEqual(f["joint_probability"],.5);self.assertEqual(f["variance"],4)
    def test_S17(self):
        f=self.run_id("S17",[quote(),quote(time="10:00")])["findings"]["comparisons"][0]
        self.assertEqual(f["intervals_seconds"],[3600]);self.assertFalse(f["documented_close"])
    def test_S18(self):
        f=self.run_id("S18",[quote(),quote(time="10:00",prices=dict(home=2.2,draw=3,away=4)),
                dict(kind="news",fixture="fixture",reference="Synthetic bulletin",announced="2024-08-01T09:30:00Z")])["findings"]
        self.assertEqual(f["comparisons"][0]["seconds_to_observed_change"],1800)
    def test_S19(self):
        f=self.run_id("S19")["findings"]
        self.assertEqual(f["n"],52);self.assertTrue(all(r["subsequent_goals"]>=0 for r in f["records"]))
    def test_S20(self):
        f=self.run_id("S20")["findings"]
        self.assertTrue(any(r["controls"] for r in f["records"]))
        self.assertTrue(all(c["id"]!=r["fixture"].split(":")[1] for r in f["records"] for c in r["controls"]))
    def test_S21(self):
        g=self.cup[0]
        f=self.run_id("S21",[quote("statsbomb:"+g["id"],observed=g["date"]+"T01:00:00Z",kickoff=g["date"]+"T12:00:00Z")],{"minute":65})["findings"]
        self.assertEqual(f["n"],1)
    def test_S22(self):
        qs=[quote(time="12:10",phase="inplay",minute=10),quote(time="13:23",phase="inplay",minute=80,prices={"home":1.5,"draw":3,"away":4})]
        f=self.run_id("S22",qs)["findings"]
        self.assertAlmostEqual(f["comparisons"][0]["late_minus_early"],1/6)
    def test_S23(self):
        self.assertEqual(math_study("S23",{"expired":True})["expected_net"],0)
        self.assertAlmostEqual(math_study("S23",{})["expected_net"],39*.65-6)
    def test_S24(self):
        rows=risk_example()[:3]
        for e,y in zip(rows,["loss","loss","win"]):e["outcome"]=y
        rows.append(rows[0]|{"basis":"historical","reference":"Synthetic test of separation"})
        f=self.run_id("S24",rows)["findings"]["ledgers"]
        self.assertEqual(len(f),2);self.assertEqual(f[1]["max_drawdown"],2);self.assertEqual(f[1]["total"],-1)
    def test_S25(self):
        r=self.run_id("S25")
        self.assertEqual(len(r["findings"]["instruments"]),24)
        self.assertEqual(len(INSTRUMENTS),45)
        self.assertEqual(len(set(r["source_ids"])),103)
        self.assertEqual(len(r["findings"]["frozen_1x2"]),5)
    def test_persistence_and_reversal(self):
        with tempfile.TemporaryDirectory() as tmp,connect(Path(tmp)/"test.sqlite3") as db:
            initialize(db)
            self.assertEqual(import_observations(db,[quote(),quote()])["added"],1)
            with self.assertRaises(ValueError):
                import_observations(db,[quote(book="B"),quote(prices=dict(home=5,draw=3,away=4))])
            self.assertEqual(db.execute("SELECT count(*) FROM strategy_inputs").fetchone()[0],1)
            r=run_strategy(db,"S03")
            stored=json.loads(db.execute("SELECT body FROM strategy_experiments WHERE id=?",(r["experiment"],)).fetchone()[0])
            self.assertEqual(stored,r)
            from dragonhydra.store import ASSETS
            db.executescript((ASSETS/"strategy-down.sql").read_text())
            self.assertEqual(db.execute("SELECT count(*) FROM reports").fetchone()[0],1)


