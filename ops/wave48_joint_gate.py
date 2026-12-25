from ops.wave44_prompt_ab import evaluate
from ops.wave46_prompt_versions import compare
from ops.wave47_review import review
from ops.wave38_ev import research_report

def assess(records,active,challenger,old,new,reviews,probabilities,odds):
    ab=evaluate(records)
    version=compare(active,challenger,old,new)
    oversight=review(reviews,version["challenger_sha256"])
    ev=research_report(probabilities,odds)
    return {"ab":ab,"version":version,"oversight":oversight,"ev":ev,
            "research_only":True,"production_gate":"HOLD","recommendation":"DISABLED",
            "auto_promote":False}
