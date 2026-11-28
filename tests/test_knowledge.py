"""Knowledge engine acceptance. Public observations and synthetic checks have separate tests."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from dragonhydra.knowledge import ASSETS,CARBON,FOUNDATION,RECOVERY,digest,install,propose
from dragonhydra.knowledge_io import knowledge_db,queue,tick
from dragonhydra.knowledge_memory import portable,restore
from dragonhydra.knowledge_methods import change_test,contradiction,formula_value
from dragonhydra.knowledge_service import command

class Knowledge(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"memory.sqlite3"
        self.context=knowledge_db(self.path)
        self.db=self.context.__enter__()
        self.addCleanup(self.context.__exit__,None,None,None)
    def run_action(self,action,**row):return command(self.db,[],action,row)
    def test_k01_version_search_original_source(self):
        seed=self.run_action("inspect",entry=CARBON)
        self.assertIn("noaa",seed["entry"]["source"])
        old=seed["entry"]
        new=self.run_action("save_entry",entry=old|{"title":"Zirconium notebook observation"},expected_version=old["version"])
        found=self.run_action("search",query="zirconium",domain="climate",source=old["source"])
        self.assertEqual([r["id"] for r in found],[CARBON])
        self.assertTrue(self.run_action("inspect",entry=CARBON)["experiments"])
        with self.assertRaises(ValueError):self.run_action("save_entry",entry=new,expected_version=old["version"])
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("DELETE FROM knowledge_versions")
    def test_k02_synthetic_shift_stable_and_power(self):
        self.assertEqual(change_test([0]*128+[1]*128)["classification"],"STRUCTURAL CHANGE DETECTED")
        self.assertEqual(change_test([0,1]*128)["classification"],"STABLE WITHIN TESTED PERIODS")
        self.assertEqual(change_test([1,0])["classification"],"INSUFFICIENT NEW EVIDENCE")
        r=self.db.execute("SELECT body FROM experiment_executions WHERE json_extract(body,'$.method')='evolution'").fetchone()
        res=json.loads(r[0])["result"];self.assertEqual(res["n"],1893)
        self.assertTrue(res["windows"] and res["distribution"]["calibration_by_period"])
        p=propose("S01 seasonal drift",params={"filters":{"h2h_min":8}})
        self.assertLess(p["parameters"]["end"],"2024-07-01")
    def test_k03_different_definitions_and_arithmetic(self):
        c=dict(text="Synthetic arithmetic",source="software test",definition="per unit",unit="fraction",population="example",dataset="test",period="2020",method="algebra",assumptions="fixed",formula="p*d-1",variables={"p":.6,"d":2})
        d=c|{"formula":"p*d+1"}
        r=self.run_action("contradict",left=c,right=d)
        self.assertEqual(r["classification"],"MATHEMATICAL INCONSISTENCY")
        self.assertEqual(r["witness"]["left"],"1/5")
        self.assertTrue(contradiction(c,d|{"unit":"percent"})["resolved"])
        self.assertEqual(contradiction(c|{"interval":[.1,.2]},c|{"interval":[.7,.8]})["classification"],"STATISTICAL DISAGREEMENT")
        self.assertEqual(self.run_action("contradictions")[-1]["classification"],"INSUFFICIENT EVIDENCE")
        with self.assertRaises(ValueError):formula_value("open('any')",{})
    def test_k04_cache_replication_failure_and_negative(self):
        p=self.run_action("plan",question="Compare Mauna Loa carbon dioxide concentrations",domain="climate")
        a=self.run_action("run",plan_id=p["plan_id"]);b=self.run_action("run",plan_id=p["plan_id"])
        self.assertFalse(a["cached"]);self.assertTrue(b["cached"])
        self.assertEqual(a["report"],b["report"])
        c=self.run_action("run",plan_id=p["plan_id"],replicate=True)["report"]
        self.assertNotEqual(a["report"]["id"],c["id"]);self.assertEqual(c["replication_of"],a["report"]["id"])
        p=self.run_action("plan",question="Compare Mauna Loa carbon dioxide",parameters={"dataset":"unknown-archive"})
        failed=self.run_action("run",plan_id=p["plan_id"])["report"]
        self.assertEqual(failed["state"],"FAILED");self.assertTrue(self.run_action("runs",state="FAILED"))
        self.assertIn("mission013-primary",[x["id"] for x in self.run_action("runs",classification="CONTRADICTED WITHIN TESTED SCOPE")])
    def test_k04_restore_checksum_rollback_and_migration(self):
        archive=portable(self.db)
        with closing(sqlite3.connect(":memory:")) as fresh:
            self.assertEqual(restore(fresh,archive)["completed"],30)
            receipt=command(fresh,[],"receipt",{"id":"mission013-primary"})
            self.assertEqual(receipt["sample_size"],17991)
            with self.assertRaises(ValueError):restore(fresh,archive|{"sha256":"0"*64})
            fresh.executescript((ASSETS/"knowledge-down.sql").read_text())
            install(fresh);self.assertEqual(fresh.execute("SELECT count(*) FROM knowledge_entries").fetchone()[0],0)
    def test_k05_real_climate_and_sports(self):
        plan=self.run_action("plan",question="Was Mauna Loa CO2 higher in 2000–2019 than in 1960–1979?",domain="climate")
        r=self.run_action("run",plan_id=plan["plan_id"])["report"]
        self.assertEqual(r["sample_size"],40);self.assertAlmostEqual(r["effect_size"],64.019,places=3)
        self.assertLess(r["uncertainty"][0],r["effect_size"])
        self.assertEqual(r["classification"],"SUPPORTED WITHIN TESTED SCOPE")
        original=self.run_action("receipt",id="mission013-primary")
        self.assertEqual(original["result"]["periods"]["test"]["qualifying"]["successes"],253)
        for fmt in ("json","md","html"):
            self.assertIn(r["fingerprint"],self.run_action("export",id=r["id"],format=fmt)["text"])
        p=self.run_action("plan",question="Does this unmeasured variable cause earthquakes?")
        self.assertEqual(self.run_action("run",plan_id=p["plan_id"])["report"]["classification"],"INSUFFICIENT EVIDENCE")
    def test_dataset_validation_identity_and_automatic_queue(self):
        row=dict(title="Synthetic climate",entity="Mauna Loa",domain="climate",url="test:annual-data",unit="ppm",rows=[[1962,312,.3],[2010,388,.5]])
        queue(self.db,"configure",{"enabled":True})
        r=self.run_action("import_dataset",dataset=row)
        self.assertTrue(r["queued"])
        self.assertEqual(self.run_action("import_dataset",dataset=row)["queued"],[])
        with self.assertRaises(ValueError):self.run_action("import_dataset",dataset=row|{"rows":row["rows"]*2})
        other=self.run_action("import_dataset",dataset=row|{"rows":[[1962,313,.3]]})
        self.assertNotEqual(r["sha256"],other["sha256"])
    def test_station_boundary_and_missing_estimand(self):
        queue(self.db,"configure",{"enabled":True})
        row=dict(title="Synthetic station B",entity="station B",domain="climate",url="test:station-b",unit="ppm",rows=[[1962,311,.2],[2010,388,.3]])
        imported=self.run_action("import_dataset",dataset=row)
        self.assertFalse(imported["queued"])
        p=self.run_action("plan",question="Was CO2 at Mauna Loa higher?",parameters={"dataset":imported["dataset_id"]})
        r=self.run_action("run",plan_id=p["plan_id"])["report"]
        self.assertEqual((r["classification"],r["sample_size"]),("INSUFFICIENT EVIDENCE",0))
        self.assertEqual(r["data_sources"],[imported["dataset_id"]])
        self.assertEqual(propose("Was carbon dioxide higher at another station?","climate")["decision"],"INSUFFICIENT EVIDENCE")
        self.assertEqual(propose("Do clubs with less recovery concede more goals?")["decision"],"INSUFFICIENT EVIDENCE")

    def test_native_queue_limits_and_control(self):
        pid=self.run_action("plan",question="Unknown hypothesis")["plan_id"]
        self.assertEqual(queue(self.db,"status",{})["background"],"disabled")
        with self.assertRaises(ValueError):queue(self.db,"add",{"plan_id":pid,"timeout_seconds":999})
        queue(self.db,"add",{"plan_id":pid})
        self.assertEqual(queue(self.db,"pause",{})["jobs"][0]["state"],"PAUSED")
        self.assertEqual(queue(self.db,"resume",{})["jobs"][0]["state"],"QUEUED")
        self.assertEqual(queue(self.db,"cancel",{})["jobs"][0]["state"],"CANCELLED")
    def test_all_contracts_and_stored_evidence(self):
        tools=self.run_action("tools");self.assertEqual(len(tools),50)
        self.assertEqual(len({t["id"] for t in tools}),50)
        self.assertTrue(all(t["evidence"] and t["inputs"] and t["outputs"] for t in tools))
        self.assertEqual(len(self.run_action("domains")),3)
        cs=self.run_action("inspect",entry=FOUNDATION)["corrections"];self.assertEqual(cs[0]["next"],"mission013-club-sensitivity")

