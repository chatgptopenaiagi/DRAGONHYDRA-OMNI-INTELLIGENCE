"""Write one acceptance receipt per strategy, tagged by software test and scientific evidence."""
import json
import sys
import time
import unittest
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
from test_strategy import Scientific
from dragonhydra import STRATEGIES

def main():
    out=ROOT/"verification/strategy"
    out.mkdir(parents=True,exist_ok=True)
    published=json.loads((ROOT/"docs/playground/published.js").read_text(encoding="utf-8")[17:-2])["reports"]
    for ident in STRATEGIES:
        suite=unittest.TestSuite([Scientific("test_"+ident)])
        start=time.perf_counter()
        result=unittest.TestResult()
        suite.run(result)
        if not result.wasSuccessful() or result.testsRun!=1:
            raise RuntimeError(str(result.errors+result.failures))
        r=published[ident]
        receipt=dict(instrument=ident,release="v0.5.0-beta.1",tested_at=datetime.now(timezone.utc).isoformat(),
            test="test_strategy.Scientific.test_"+ident,software_acceptance="PASS",seconds=round(time.perf_counter()-start,4),
            verification_scope="Synthetic numerical/input case or pinned archive assertion; see named executable test",
            experiment_basis=r["basis"],historical_classification=r["classification"],reported_sample=r["sample_size"],missing=r["missing"])
        (out/(ident+".json")).write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print("Verified 25 individual acceptance receipts")

if __name__=="__main__":
    main()

