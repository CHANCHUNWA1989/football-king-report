"""R13: offline cross-stage validation of R9 joins against R8 chronological scoring.
No bookmaker feeds, no production recommendation, no real-data claim.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for stage in ("r8","r9"):
    folder=str(ROOT/stage)
    if folder not in sys.path: sys.path.insert(0,folder)
from r9 import pair_archives
from r8 import evaluate, forward_splits

def replay(predictions, results, minimum=30, min_train=30, test_size=10):
    joined=pair_archives(predictions,results)
    rows=joined["rows"]
    report={"production_gate":"HOLD","production_recommendations":"DISABLED",
            "matched":len(rows),"quarantine":joined["quarantine"],
            "metrics":None,"forward_split_sizes":[],"split_status":"NOT_EVALUATED",
            "roi":None,"ev":None}
    if not rows:
        report["split_status"]="NO_MATCHED_ROWS"
        return report
    report["metrics"]=evaluate(rows,minimum=minimum)
    if len(rows)<=min_train:
        report["split_status"]="INSUFFICIENT_ROWS"
        return report
    try:
        report["forward_split_sizes"]=[(len(a),len(b)) for a,b in
            forward_splits(rows,min_train=min_train,test_size=test_size)]
        report["split_status"]="PASS"
    except ValueError:
        report["split_status"]="LEAKAGE_BLOCKED"
    return report
